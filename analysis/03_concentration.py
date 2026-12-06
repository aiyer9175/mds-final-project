"""Phase 3: concentration across recordings, and the lesser-known cutoff.

Reads  data/processed/tracks.parquet
Writes analysis/outputs/concentration.csv, concentration_summary.json,
       analysis/outputs/recordings_overview.csv

Concentration (share of plays, Gini, HHI) is computed *within the
collected sample* for a work, never claimed as platform-wide (README
"Ethics, terms of service, privacy"). Two comparisons, both within the
same work where possible:
  - the famous movement (Pathétique II, Tempest III, Moonlight I & III)
    vs. that work's own non-famous movement (movement 1, except Moonlight
    where movement 1 is itself famous -> movement 2 instead), to see
    whether concentration is a property of the famous movement specifically;
  - Op. 2 No. 3 movement 1 (no famous movement in the work) as a
    cross-work baseline for "how concentrated is an ordinary movement".

"Lesser-known recording" cutoff: first-movement plays < 50,000
(decided 2026-12-04; see README decisions log). Uses `upper_bound`
(999 for censored rows) per the existing data-dictionary convention,
never a dropped or zeroed value.
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
PROCESSED = ROOT / "data" / "processed"
OUT = ROOT / "analysis" / "outputs"

LESSER_KNOWN_CUTOFF = 50_000

# (work, movement) -> label, for the famous-movement side of each comparison.
FAMOUS_FOCUS = {
    "op13": [(2, "Pathétique II (famous)")],
    "op31no2": [(3, "Tempest III (famous)")],
    "op27no2": [(1, "Moonlight I (famous)"), (3, "Moonlight III (famous)")],
}
COMPARISON_WORKS = ["op13", "op31no2", "op27no2", "op2no3"]
# Non-famous movement to use as each work's within-work baseline. Normally
# movement 1, but Moonlight's famous movements are I *and* III, so movement 1
# would be identical to the "Moonlight I (famous)" row (no real comparison) --
# movement II is Moonlight's only non-famous movement, so it stands in instead.
COMPARISON_MOVEMENT = {"op27no2": 2}


def gini(x: np.ndarray) -> float:
    """Standard Gini coefficient on non-negative values."""
    x = np.sort(np.asarray(x, dtype=float))
    n = len(x)
    if n < 2 or x.sum() == 0:
        return float("nan")
    i = np.arange(1, n + 1)
    return float((2 * np.sum(i * x)) / (n * np.sum(x)) - (n + 1) / n)


def hhi(shares: np.ndarray) -> float:
    """Herfindahl-Hirschman index on shares in [0, 1] (so HHI is also in [0, 1];
    multiply by 10,000 for the conventional 0-10,000 scale)."""
    return float(np.sum(np.asarray(shares, dtype=float) ** 2))


def focus_rows(df: pd.DataFrame, work: str, movement: int, label: str) -> pd.DataFrame:
    g = df[(df["work"] == work) & (df["movement"] == movement) & ~df["excluded"]].copy()
    g["work"] = work
    g["focus_label"] = label
    g["value"] = g["upper_bound"]  # 999 if censored, else plays (data dictionary convention)
    total = g["value"].sum()
    g["share"] = g["value"] / total
    g = g.sort_values("share", ascending=False).reset_index(drop=True)
    g["rank"] = g.index + 1
    return g[["work", "focus_label", "recording_id", "pianist", "value", "censored", "share", "rank"]]


def summarize(g: pd.DataFrame) -> dict:
    shares = g["share"].to_numpy()
    return dict(
        work=g["work"].iloc[0], focus_label=g["focus_label"].iloc[0], n_recordings=len(g),
        n_censored=int(g["censored"].sum()),
        gini=gini(g["value"].to_numpy()), hhi=hhi(shares),
        top1_share=float(shares[0]), top2_share=float(shares[:2].sum()),
        top_recording=g["recording_id"].iloc[0],
    )


def main() -> None:
    print("03_concentration")
    df = pd.read_parquet(PROCESSED / "tracks.parquet")

    rows, summaries = [], []
    for work in COMPARISON_WORKS:
        cmp_mvt = COMPARISON_MOVEMENT.get(work, 1)
        g1 = focus_rows(df, work, cmp_mvt, f"movement {cmp_mvt} (comparison)")
        rows.append(g1)
        summaries.append(summarize(g1))
        for movement, label in FAMOUS_FOCUS.get(work, []):
            gf = focus_rows(df, work, movement, label)
            rows.append(gf)
            summaries.append(summarize(gf))

    concentration = pd.concat(rows, ignore_index=True)
    OUT.mkdir(parents=True, exist_ok=True)
    concentration.to_csv(OUT / "concentration.csv", index=False)
    (OUT / "concentration_summary.json").write_text(json.dumps(dict(
        lesser_known_cutoff=LESSER_KNOWN_CUTOFF,
        note="Shares/Gini/HHI computed within the collected sample for each work, not platform-wide.",
        by_work_and_focus=summaries,
    ), indent=2))

    # Recordings overview: lesser-known flag (all non-excluded recordings,
    # not just the 4 comparison works) and the royalty-threshold flag.
    m1 = df[(df["movement"] == 1) & ~df["excluded"]][
        ["recording_id", "work", "pianist", "label_type", "n_movements", "upper_bound", "censored"]
    ].rename(columns={"upper_bound": "movement1_upper_bound", "censored": "movement1_censored"})
    any_censored = df[~df["excluded"]].groupby("recording_id")["censored"].any().rename("any_movement_censored")
    overview = m1.merge(any_censored, on="recording_id")
    overview["lesser_known"] = overview["movement1_upper_bound"] < LESSER_KNOWN_CUTOFF
    overview = overview.sort_values(["work", "pianist"]).reset_index(drop=True)
    overview.to_csv(OUT / "recordings_overview.csv", index=False)

    print(f"  {len(summaries)} (work, focus movement) groups across {len(COMPARISON_WORKS)} works")
    print(f"  lesser-known cutoff: < {LESSER_KNOWN_CUTOFF:,} movement-1 plays -> "
          f"{int(overview['lesser_known'].sum())}/{len(overview)} recordings")
    for s in summaries:
        print(f"    {s['work']:8s} {s['focus_label']:28s} gini={s['gini']:.3f} "
              f"hhi={s['hhi']:.3f} top1={s['top1_share']:.1%} (n={s['n_recordings']})")
    print(f"  wrote {OUT.relative_to(ROOT)}/concentration.csv, concentration_summary.json, recordings_overview.csv")


if __name__ == "__main__":
    main()
