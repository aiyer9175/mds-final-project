"""Phase 7: export the minimal data the static site needs into site/data/.

Reads  data/processed/tracks.csv, analysis/outputs/{step_ratios.csv,
       baseline.json, concentration.csv, concentration_summary.json,
       recordings_overview.csv, model/{fit.csv, famous_floor_check.csv,
       fit_summary.json}}
Writes site/data/{movements.json, steps.json, concentration.json,
       recordings.json, floor_check.json, meta.json}

site/ is served by GitHub Pages from its own folder, so it can't reach
outside itself via a relative path -- this script is the one place that
copies/trims data across that boundary. No raw numbers are altered, only
reshaped into what the page's JS needs.

Well-known sonata nicknames below are standard musicological facts (not
analysis), same category as a figure's axis label -- same list already
implied by the README's own "Funeral March" reference for Op. 26.
"""
import json
import shutil
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "analysis" / "outputs"
SITE_DATA = ROOT / "site" / "data"
SITE_ASSETS = ROOT / "site" / "assets"

NICKNAMES = {
    "op13": "Pathétique", "op27no2": "Moonlight", "op31no2": "Tempest",
    "op53": "Waldstein", "op57": "Appassionata", "op81a": "Les Adieux",
    "op106": "Hammerklavier", "op28": "Pastoral", "op26": "Funeral March",
}

# From prior_work/lightning_talk_chart.py -- Anirudh's own notes, carried
# over verbatim into the new interactive chart. Keyed by (work, movement
# the note is anchored to).
LIGHTNING_TALK_NOTES = {
    ("op13", 2): "My note: the Adagio was the movement I found hardest to memorize",
    ("op109", 3): "My note: III (variations) was near-impossible to memorize",
}

FAMOUS = {("op13", 2), ("op27no2", 1), ("op27no2", 3), ("op31no2", 3)}
CANONICAL = {("op13", 2), ("op27no2", 1), ("op27no2", 3)}
PLATFORM = {("op31no2", 3)}


def category(work: str, movement: int) -> str:
    if (work, movement) in CANONICAL:
        return "canonical"
    if (work, movement) in PLATFORM:
        return "platform-driven"
    return "ordinary"


def export_movements() -> None:
    """One row per (work, movement) for Barenboim -- powers the funnel
    slider (piece 1) and the step-ratio overview (piece 2)."""
    tracks = pd.read_csv(ROOT / "data" / "processed" / "tracks.csv")
    bar = tracks[tracks["source_file"].str.contains("barenboim") & ~tracks["excluded"]].copy()
    bar = bar.sort_values(["sonata_no", "movement"])
    rows = []
    for r in bar.itertuples():
        rows.append(dict(
            work=r.work, sonata_no=int(r.sonata_no), movement=int(r.movement),
            n_movements=int(r.n_movements), movement_title=r.movement_title,
            duration_s=int(r.duration_s), plays=None if pd.isna(r.plays) else int(r.plays),
            censored=bool(r.censored), nickname=NICKNAMES.get(r.work),
            is_famous=(r.work, int(r.movement)) in FAMOUS,
            note=LIGHTNING_TALK_NOTES.get((r.work, int(r.movement))),
        ))
    (SITE_DATA / "movements.json").write_text(json.dumps(rows, indent=1, ensure_ascii=False))
    print(f"  movements.json: {len(rows)} rows ({bar['work'].nunique()} sonatas)")


def export_steps() -> None:
    """Every recording's steps, trimmed to what the page needs -- powers
    the across-recordings chart (piece 3) and its label-type filter."""
    steps = pd.read_csv(OUT / "step_ratios.csv")
    keep = ["recording_id", "work", "sonata_no", "pianist", "step",
            "movement_before", "movement_after", "plays_before", "plays_after",
            "censored_before", "censored_after", "ratio", "ratio_bound",
            "ratio_bound_type", "is_point", "touches_famous", "direct_share_bound",
            "label_type", "live", "duration_s_before", "duration_s_after"]
    trimmed = steps[keep].copy()
    for c in ["plays_before", "plays_after", "movement_before", "movement_after",
              "duration_s_before", "duration_s_after"]:
        trimmed[c] = trimmed[c].astype("Int64")
    trimmed.to_json(SITE_DATA / "steps.json", orient="records", indent=1)
    print(f"  steps.json: {len(trimmed)} rows")


def export_barenboim_steps() -> None:
    """Barenboim's own 70 steps, with the same fame category + colors as
    Fig. 1, plus plays/duration for the interactive chart's hover (piece 2)."""
    steps = pd.read_csv(OUT / "step_ratios.csv")
    bar = steps[steps["pianist"] == "Barenboim"].copy()
    bar["cat"] = [category(w, m) for w, m in zip(bar["work"], bar["movement_after"])]
    for i, r in bar.iterrows():
        if bar.loc[i, "cat"] == "ordinary":
            bar.loc[i, "cat"] = category(r["work"], r["movement_before"])
    bar = bar.sort_values(["sonata_no", "movement_before"]).reset_index(drop=True)
    keep = ["sonata_no", "work", "step", "movement_title_before", "movement_title_after",
            "plays_before", "plays_after", "ratio", "cat",
            "duration_s_before", "duration_s_after"]
    bar[keep].to_json(SITE_DATA / "barenboim_steps.json", orient="records", indent=1)
    print(f"  barenboim_steps.json: {len(bar)} rows")


def export_concentration() -> None:
    summary = json.loads((OUT / "concentration_summary.json").read_text())
    conc = pd.read_csv(OUT / "concentration.csv")
    conc.to_json(SITE_DATA / "concentration.json", orient="records", indent=1)
    (SITE_DATA / "concentration_summary.json").write_text(
        json.dumps(summary, indent=1, ensure_ascii=False))
    print(f"  concentration.json: {len(conc)} rows; concentration_summary.json: "
          f"{len(summary['by_work_and_focus'])} groups")


def export_recordings() -> None:
    rec = pd.read_csv(OUT / "recordings_overview.csv")
    rec.to_json(SITE_DATA / "recordings.json", orient="records", indent=1)
    print(f"  recordings.json: {len(rec)} rows")


def export_floor_check() -> None:
    fam = pd.read_csv(OUT / "model" / "famous_floor_check.csv")
    keep = ["recording_id", "work", "pianist", "step", "ratio", "share", "bound",
            "consistent", "named_exception"]
    fam[keep].to_json(SITE_DATA / "floor_check.json", orient="records", indent=1)
    summary = json.loads((OUT / "model" / "fit_summary.json").read_text())
    (SITE_DATA / "model_summary.json").write_text(json.dumps(dict(
        n_consistent=summary["floor_check"]["n_consistent"],
        n_total=summary["floor_check"]["n_total"],
        sampling_gate=summary["sampling_gate"],
        posterior_predictive_check=summary["posterior_predictive_check"],
        parameters=summary["parameters"],
    ), indent=1))
    print(f"  floor_check.json: {len(fam)} rows; model_summary.json written")


def export_baseline() -> None:
    baseline = json.loads((OUT / "baseline.json").read_text())
    (SITE_DATA / "baseline.json").write_text(json.dumps(dict(
        option_B=baseline["option_B"], option_A=baseline["option_A"],
        n_rising_of_70=baseline["n_rising_of_70"],
    ), indent=1))
    print("  baseline.json written")


def export_fig6() -> None:
    """Copy the already-built, already-reviewed Fig. 6 (model estimate vs.
    algebraic floor) into site/assets/ -- site/ can't reach outside itself
    via relative path once served by Pages, same reason data/ is exported
    rather than read in place. Not re-rendered here; this is the real figure."""
    SITE_ASSETS.mkdir(parents=True, exist_ok=True)
    src = OUT / "figures" / "fig6_floor_check.svg"
    shutil.copy(src, SITE_ASSETS / "fig6_floor_check.svg")
    print(f"  copied {src.name} to site/assets/")


def export_meta() -> None:
    (SITE_DATA / "meta.json").write_text(json.dumps(dict(
        data_collected="2026-12-04 to 2026-12-05",
        source="Spotify desktop app, album page Plays column, collected by hand",
        repo="https://github.com/aiyer9175/mds-final-project",
    ), indent=1))
    print("  meta.json written")


def main() -> None:
    print("07_site_data")
    SITE_DATA.mkdir(parents=True, exist_ok=True)
    export_movements()
    export_steps()
    export_barenboim_steps()
    export_concentration()
    export_recordings()
    export_floor_check()
    export_baseline()
    export_fig6()
    export_meta()


if __name__ == "__main__":
    main()
