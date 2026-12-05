"""Phase 2: step ratios, baseline, cluster bootstrap, tail check, sensitivity.

Reads  data/processed/tracks.parquet
Writes analysis/outputs/step_ratios.csv, analysis/outputs/baseline.json

Baseline (the "ordinary step" yardstick) is computed from Barenboim's
32-sonata recording only, per the decisions log in README.md: "Baseline
excludes any step touching a famous movement (into or out of it),
Option B: 65 of Barenboim's 70 steps." Option A (67 steps, excludes
only steps *into* a famous movement) is reported as the sensitivity
check the decisions log calls for. step_ratios.csv reports a ratio (or
a bound, if censored) for every step of every non-excluded recording,
not just Barenboim's; `used_in_baseline` marks the 65 Barenboim steps
actually used to compute the headline median.

The famous-movement list used here is the **provisional** one from the
decisions log (Pathétique II, Moonlight I & III, Tempest III), chosen
after the counts had been seen. Phase 4 derives an outside-source list
from MusicBrainz; when that exists, rerun this script with the updated
FAMOUS set and treat its output as the final baseline, keeping this
run labelled as the provisional/draft one (decision made 2026-12-04,
see conversation log / README decisions log).
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

ROOT = Path(__file__).resolve().parents[1]
PROCESSED = ROOT / "data" / "processed"
OUT = ROOT / "analysis" / "outputs"

SEED = 20261204
N_BOOT = 10_000

# Provisional famous-movement list (decisions log, 2026-12-04): (work, movement).
FAMOUS = {
    ("op13", 2),      # Pathétique, Adagio cantabile
    ("op27no2", 1),   # Moonlight, Adagio sostenuto
    ("op27no2", 3),   # Moonlight, Presto agitato
    ("op31no2", 3),   # Tempest, Allegretto finale
}

CENSOR_UPPER = 999


def build_steps(df: pd.DataFrame) -> pd.DataFrame:
    """One row per movement-to-movement step, every non-excluded recording."""
    df = df[~df["excluded"]].sort_values(["recording_id", "movement"]).copy()
    rows = []
    for rid, g in df.groupby("recording_id", sort=False):
        g = g.sort_values("movement").reset_index(drop=True)
        for i in range(1, len(g)):
            a, b = g.loc[i - 1], g.loc[i]
            rows.append(_step_row(rid, a, b))
    return pd.DataFrame(rows)


def _step_row(rid: str, a: pd.Series, b: pd.Series) -> dict:
    """a = movement before, b = movement after."""
    ratio = np.nan
    bound = np.nan
    bound_type = ""
    if not a["censored"] and not b["censored"]:
        ratio = b["plays"] / a["plays"]
        bound_type = "point"
    elif a["censored"] and not b["censored"]:
        # a is somewhere in (0, 999]; true ratio = plays_b / plays_a >= plays_b / 999.
        bound = b["plays"] / CENSOR_UPPER
        bound_type = "lower"
    elif not a["censored"] and b["censored"]:
        # b is somewhere in (0, 999]; true ratio = plays_b / plays_a <= 999 / plays_a.
        bound = CENSOR_UPPER / a["plays"]
        bound_type = "upper"
    else:
        bound_type = "both_censored"

    is_point = bound_type == "point"
    famous_before = (a["work"], int(a["movement"])) in FAMOUS
    famous_after = (b["work"], int(b["movement"])) in FAMOUS
    touches_famous = famous_before or famous_after

    # Direct-entry share bound (glossary: direct share >= 1 - 1/ratio), valid
    # whenever we have a value that is itself a valid lower bound on the true
    # ratio (point ratio, or the "a censored" lower-bound case) and that value
    # is > 1. The "b censored" case only gives an *upper* bound on the ratio,
    # which cannot certify a rise, so it is left unbounded (NaN).
    direct_share_bound = np.nan
    usable_lower = ratio if is_point else (bound if bound_type == "lower" else np.nan)
    if pd.notna(usable_lower) and usable_lower > 1:
        direct_share_bound = 1 - 1 / usable_lower

    return dict(
        recording_id=rid, work=a["work"], sonata_no=a["sonata_no"], pianist=a["pianist"],
        step=f"{a['movement']}→{b['movement']}",
        movement_before=a["movement"], movement_after=b["movement"],
        movement_title_before=a["movement_title"], movement_title_after=b["movement_title"],
        plays_before=a["plays"], plays_after=b["plays"],
        censored_before=a["censored"], censored_after=b["censored"],
        ratio=ratio, ratio_bound=bound, ratio_bound_type=bound_type, is_point=is_point,
        is_famous_before=famous_before, is_famous_after=famous_after, touches_famous=touches_famous,
        in_baseline_optionA=(not famous_after), in_baseline_optionB=(not touches_famous),
        direct_share_bound=direct_share_bound,
        label_type=a["label_type"], live=bool(a["live"]) or bool(b["live"]),
        is_disc_opener_before=bool(a["is_disc_opener"]), is_album_opener_before=a["is_album_opener"],
        duration_s_before=a["duration_s"], duration_s_after=b["duration_s"],
    )


def cluster_bootstrap_median(values_by_sonata: dict, rng: np.random.Generator, n: int) -> np.ndarray:
    """Resample whole sonatas (that have >=1 in-baseline step) with replacement;
    median of the pooled steps each time."""
    meds = np.empty(n)
    uniq = np.array(sorted(values_by_sonata))
    for i in range(n):
        drawn = rng.choice(uniq, size=len(uniq), replace=True)
        pooled = np.concatenate([values_by_sonata[s] for s in drawn])
        meds[i] = np.median(pooled)
    return meds


def leave_one_sonata_out(values_by_sonata: dict) -> dict:
    medians = {}
    for s in values_by_sonata:
        pooled = np.concatenate([v for k, v in values_by_sonata.items() if k != s])
        medians[s] = float(np.median(pooled))
    return medians


def main() -> None:
    print("02_describe_bootstrap")
    df = pd.read_parquet(PROCESSED / "tracks.parquet")
    steps = build_steps(df)

    bar = steps[steps["pianist"] == "Barenboim"].copy()
    assert len(bar) == 70, f"expected 70 Barenboim steps, got {len(bar)}"
    assert bar["is_point"].all(), "Barenboim step is censored; baseline assumption (no censoring) broke"

    for col, n_expect in [("in_baseline_optionA", 67), ("in_baseline_optionB", 65)]:
        n = int(bar[col].sum())
        assert n == n_expect, f"{col}: expected {n_expect} steps, got {n} (famous list or step logic changed)"

    steps["used_in_baseline"] = False
    steps.loc[bar.index[bar["in_baseline_optionB"]], "used_in_baseline"] = True

    by_sonata_B = {s: g["ratio"].to_numpy() for s, g in bar[bar["in_baseline_optionB"]].groupby("sonata_no")}
    by_sonata_A = {s: g["ratio"].to_numpy() for s, g in bar[bar["in_baseline_optionA"]].groupby("sonata_no")}

    median_B = float(np.median(np.concatenate(list(by_sonata_B.values()))))
    median_A = float(np.median(np.concatenate(list(by_sonata_A.values()))))

    rng = np.random.default_rng(SEED)
    boot_B = cluster_bootstrap_median(by_sonata_B, rng, N_BOOT)
    boot_A = cluster_bootstrap_median(by_sonata_A, rng, N_BOOT)
    ci_B = (float(np.percentile(boot_B, 2.5)), float(np.percentile(boot_B, 97.5)))
    ci_A = (float(np.percentile(boot_A, 2.5)), float(np.percentile(boot_A, 97.5)))

    loo_B = leave_one_sonata_out(by_sonata_B)
    loo_range_B = (min(loo_B.values()), max(loo_B.values()))

    n_rising_all70 = int((bar["ratio"] > 1).sum())
    n_rising_ordinary_B = int((bar.loc[bar["in_baseline_optionB"], "ratio"] > 1).sum())

    # Tail check: fit normal and Student-t to log(ratio) of ordinary (Option B) steps.
    log_ordinary = np.log(np.concatenate(list(by_sonata_B.values())))
    norm_mu, norm_sigma = float(np.mean(log_ordinary)), float(np.std(log_ordinary, ddof=1))
    t_df, t_loc, t_scale = stats.t.fit(log_ordinary)

    def sds_from_baseline(log_ratio: float) -> dict:
        return dict(
            normal_sds=(log_ratio - norm_mu) / norm_sigma,
            student_t_sds=(log_ratio - t_loc) / t_scale,
        )

    famous_steps = steps[steps["touches_famous"] & steps["is_point"]].copy()
    famous_report = []
    for _, r in famous_steps.iterrows():
        d = sds_from_baseline(float(np.log(r["ratio"])))
        famous_report.append(dict(
            recording_id=r["recording_id"], work=r["work"], pianist=r["pianist"], step=r["step"],
            ratio=float(r["ratio"]), **{k: round(v, 2) for k, v in d.items()},
        ))

    outputs_dict = dict(
        generated_by="analysis/02_describe_bootstrap.py",
        famous_movement_list="provisional (decisions log 2026-12-04); superseded by Phase 4 when run",
        baseline_scope="Barenboim 1984, 32 sonatas (the only recording covering all sonata-to-sonata steps)",
        seed=SEED, n_bootstrap=N_BOOT,
        option_B=dict(n_steps=65, median=median_B, ci95=ci_B, leave_one_sonata_out_range=loo_range_B),
        option_A=dict(n_steps=67, median=median_A, ci95=ci_A),
        n_rising_of_70=n_rising_all70,
        n_rising_of_65_ordinary=n_rising_ordinary_B,
        tail_fit_log_ratio=dict(
            normal=dict(mu=norm_mu, sigma=norm_sigma),
            student_t=dict(df=float(t_df), loc=float(t_loc), scale=float(t_scale)),
            note="Reported as SDs from the baseline fit, not as a p-value (decisions log).",
        ),
        famous_steps=famous_report,
    )

    OUT.mkdir(parents=True, exist_ok=True)
    steps.to_csv(OUT / "step_ratios.csv", index=False)
    (OUT / "baseline.json").write_text(json.dumps(outputs_dict, indent=2))

    print(f"  {len(steps)} steps across {steps['recording_id'].nunique()} recordings")
    print(f"  Option B baseline: median={median_B:.3f}, 95% CI={ci_B}, n=65")
    print(f"  Option A baseline: median={median_A:.3f}, 95% CI={ci_A}, n=67")
    print(f"  rising steps: {n_rising_all70}/70 (all Barenboim), {n_rising_ordinary_B}/65 (ordinary only)")
    print(f"  leave-one-sonata-out median range: {loo_range_B}")
    print(f"  wrote {OUT.relative_to(ROOT)}/step_ratios.csv and baseline.json")


if __name__ == "__main__":
    main()
