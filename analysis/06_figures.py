"""Phase 6: static figures (PNG + SVG + JSON + CSV table view) for each.

Reads  analysis/outputs/{step_ratios.csv, baseline.json, concentration.csv,
       concentration_summary.json, model/famous_floor_check.csv}
Writes analysis/outputs/figures/fig{1,3,4,6}_*.{png,svg,json,csv}

Fig. 6 depends on Phase 5 (analysis/05_model.py) having been run already --
it plots that model's own floor-check gate results, not raw data.

Colors follow the dataviz skill's validated default palette (categorical
slots 1/2/3: blue #2a78d6, orange #eb6834, aqua #1baf7a; both pairs used
here were run through scripts/validate_palette.js before being chosen).
Color encodes the same thing everywhere it appears: blue = Pathetique /
canonical fame, orange = Tempest / platform-driven fame, aqua = "the
famous movement" generically (Fig. 4, a different comparison). Ordinary,
non-highlighted data stays in muted ink, not a third competing hue.
Every figure ships a CSV table view alongside the image, since the
palette's own contrast check flags one color (aqua) below the 3:1
relief threshold on this light surface.
"""
import json
import re
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "analysis" / "outputs"
FIGDIR = OUT / "figures"

BLUE, ORANGE, AQUA = "#2a78d6", "#eb6834", "#1baf7a"
INK, MUTED, GRID, BASELINE_INK = "#0b0b0b", "#898781", "#e1e0d9", "#c3c2b7"
SURFACE = "#fcfcfb"
GOOD, SERIOUS = "#0ca30c", "#ec835a"  # dataviz skill's fixed status palette (never themed)

CANONICAL = {("op13", 2), ("op27no2", 1), ("op27no2", 3)}  # Pathetique II, Moonlight I & III
PLATFORM = {("op31no2", 3)}  # Tempest III

plt.rcParams.update({
    "font.family": "sans-serif", "font.size": 10, "text.color": INK,
    "axes.edgecolor": BASELINE_INK, "axes.labelcolor": INK, "xtick.color": MUTED,
    "ytick.color": MUTED, "figure.facecolor": SURFACE, "axes.facecolor": SURFACE,
    "savefig.facecolor": SURFACE, "grid.color": GRID, "grid.linewidth": 0.6,
})


def save(fig, name: str) -> None:
    FIGDIR.mkdir(parents=True, exist_ok=True)
    fig.savefig(FIGDIR / f"{name}.png", dpi=200, bbox_inches="tight")
    fig.savefig(FIGDIR / f"{name}.svg", bbox_inches="tight")
    plt.close(fig)


def category(work: str, movement: int) -> str:
    if (work, movement) in CANONICAL:
        return "canonical"
    if (work, movement) in PLATFORM:
        return "platform-driven"
    return "ordinary"


def fig1_step_ratios() -> None:
    steps = pd.read_csv(OUT / "step_ratios.csv")
    baseline = json.loads((OUT / "baseline.json").read_text())
    bar = steps[steps["pianist"] == "Barenboim"].copy()
    # A step counts as touching fame (Option B logic) if either its destination
    # or its origin movement is famous; destination checked first, origin wins
    # if destination is ordinary but origin isn't (can't both be non-ordinary
    # here, since no movement is on both the canonical and platform-driven set).
    bar["cat"] = [category(w, m) for w, m in zip(bar["work"], bar["movement_after"])]
    for i, r in bar.iterrows():
        if bar.loc[i, "cat"] == "ordinary":
            bar.loc[i, "cat"] = category(r["work"], r["movement_before"])
    bar = bar.sort_values(["sonata_no", "movement_before"]).reset_index(drop=True)

    color_map = {"ordinary": MUTED, "canonical": BLUE, "platform-driven": ORANGE}
    fig, ax = plt.subplots(figsize=(10, 5))
    med_B, lo_B, hi_B = baseline["option_B"]["median"], *baseline["option_B"]["ci95"]
    ax.axhspan(lo_B, hi_B, color=BASELINE_INK, alpha=0.18, zorder=1)
    ax.axhline(med_B, color=MUTED, linewidth=1, linestyle="--", zorder=2)
    ax.text(32.3, med_B, f"ordinary-step baseline\nmedian {med_B:.2f}", fontsize=8, color=MUTED, va="center")

    for cat, sub in bar.groupby("cat"):
        ax.scatter(sub["sonata_no"], sub["ratio"], s=34, color=color_map[cat],
                   edgecolor=SURFACE, linewidth=0.5, zorder=3, label={
                       "ordinary": "ordinary step", "canonical": "famous (canonical) step",
                       "platform-driven": "famous (platform-driven) step"}[cat])

    for _, r in bar[bar["cat"] != "ordinary"].iterrows():
        label = f"{r['pianist'] if False else ''}{r['work']} {r['step']}"
        ax.annotate(f"{r['work']}\n{r['ratio']:.1f}x", (r["sonata_no"], r["ratio"]),
                   textcoords="offset points", xytext=(6, 0), fontsize=7, color=INK, va="center")

    ax.set_yscale("log")
    ax.set_xlabel("Sonata number (Barenboim, 1984)")
    ax.set_ylabel("Step ratio (log scale)")
    ax.set_title("Movement-to-movement step ratios, all 32 sonatas (Barenboim)")
    ax.grid(axis="y", which="major")
    ax.set_axisbelow(True)
    for spine in ("top", "right"):
        ax.spines[spine].set_visible(False)
    ax.legend(frameon=False, loc="upper left", fontsize=8)
    save(fig, "fig1_step_ratios")

    bar[["sonata_no", "work", "pianist", "step", "movement_title_before", "movement_title_after",
         "plays_before", "plays_after", "ratio", "cat"]].to_csv(FIGDIR / "fig1_step_ratios.csv", index=False)
    (FIGDIR / "fig1_step_ratios.json").write_text(json.dumps(dict(
        baseline_median=med_B, baseline_ci95=[lo_B, hi_B],
        points=bar[["sonata_no", "work", "step", "ratio", "cat"]].to_dict("records"),
    ), indent=2))
    print(f"  fig1: {len(bar)} Barenboim steps plotted")


def fig3_direct_share() -> None:
    steps = pd.read_csv(OUT / "step_ratios.csv")
    rows = steps[(steps["step"].isin(["1→2"]) & (steps["work"] == "op13")) |
                 (steps["step"].isin(["2→3"]) & (steps["work"] == "op31no2"))].copy()
    rows = rows.dropna(subset=["direct_share_bound"])
    rows["work_label"] = rows["work"].map({"op13": "Pathetique, I -> II", "op31no2": "Tempest, II -> III"})
    rows["color"] = rows["work"].map({"op13": BLUE, "op31no2": ORANGE})
    rows = rows.sort_values(["work", "direct_share_bound"], ascending=[True, False])

    fig, ax = plt.subplots(figsize=(8, 5))
    labels = [f"{r.pianist} ({r.work_label})" for r in rows.itertuples()]
    y = np.arange(len(rows))
    ax.barh(y, rows["direct_share_bound"] * 100, color=rows["color"], height=0.6)
    ax.set_yticks(y, labels, fontsize=8)
    ax.invert_yaxis()
    ax.set_xlabel("Direct-entry share, lower bound (%)")
    ax.set_title("At least this share of plays did not carry over from the previous movement")
    ax.grid(axis="x", which="major")
    ax.set_axisbelow(True)
    for spine in ("top", "right"):
        ax.spines[spine].set_visible(False)
    from matplotlib.patches import Patch
    ax.legend(handles=[Patch(color=BLUE, label="Pathetique, I -> II"),
                        Patch(color=ORANGE, label="Tempest, II -> III")], frameon=False, fontsize=8)
    save(fig, "fig3_direct_share_bound")

    rows[["work", "pianist", "plays_before", "plays_after", "ratio", "direct_share_bound"]].to_csv(
        FIGDIR / "fig3_direct_share_bound.csv", index=False)
    (FIGDIR / "fig3_direct_share_bound.json").write_text(
        rows[["work", "pianist", "ratio", "direct_share_bound"]].to_json(orient="records", indent=2))
    print(f"  fig3: {len(rows)} recordings plotted")


def fig4_concentration() -> None:
    summary = json.loads((OUT / "concentration_summary.json").read_text())["by_work_and_focus"]
    df = pd.DataFrame(summary)
    work_labels = {"op13": "Pathetique", "op31no2": "Tempest", "op2no3": "Op. 2 No. 3", "op27no2": "Moonlight"}
    df["work_label"] = df["work"].map(work_labels)
    df["is_comparison"] = df["focus_label"].str.contains("comparison")
    # Roman-numeral tag only (e.g. "I", "III") -- short enough never to collide.
    # Comparison movement isn't always I (Moonlight's is II, since I is itself
    # famous there -- see 03_concentration.py's COMPARISON_MOVEMENT), so read
    # the actual movement number out of the label instead of assuming 1.
    ROMAN = {"1": "I", "2": "II", "3": "III", "4": "IV"}
    comparison_num = df["focus_label"].str.extract(r"movement (\d+)")[0]
    df["tag"] = np.where(df["is_comparison"], comparison_num.map(ROMAN),
                         df["focus_label"].str.extract(r"\b([IVX]+)\s*\(famous\)")[0])

    works_order = ["op13", "op31no2", "op27no2", "op2no3"]
    fig, ax = plt.subplots(figsize=(9, 5.5))
    width = 0.22
    x_base = {w: i for i, w in enumerate(works_order)}
    for w in works_order:
        sub = df[df.work == w].reset_index(drop=True)
        n = len(sub)
        offsets = np.linspace(-(n - 1) / 2, (n - 1) / 2, n) * width
        for j, (off, (_, r)) in enumerate(zip(offsets, sub.iterrows())):
            color = BLUE if r["is_comparison"] else AQUA
            ax.bar(x_base[w] + off, r["hhi"], width=width * 0.9, color=color)
            lift = 0.10 if j % 2 else 0.045  # stagger so adjacent labels never collide
            ax.text(x_base[w] + off, r["hhi"] + lift, f"mvt {r['tag']}\nn={r['n_recordings']}", ha="center",
                    fontsize=6.5, color=MUTED, linespacing=1.4)

    ax.set_xticks(list(x_base.values()), [work_labels[w] for w in works_order])
    ax.set_ylabel("HHI (sum of squared shares, within the collected sample)")
    ax.set_title("Concentration across recordings: famous movement vs. that work's own baseline\n"
                 "Moonlight's baseline is movement II, not I (I is itself famous there); n=6, not directly comparable to the n=8 groups", fontsize=12)
    ax.set_ylim(0, 1.2)
    ax.grid(axis="y", which="major")
    ax.set_axisbelow(True)
    for spine in ("top", "right"):
        ax.spines[spine].set_visible(False)
    from matplotlib.patches import Patch
    ax.legend(handles=[Patch(color=BLUE, label="comparison (ordinary movement)"),
                        Patch(color=AQUA, label="famous movement")], frameon=False, fontsize=8, loc="upper left")
    save(fig, "fig4_concentration")

    df[["work_label", "focus_label", "n_recordings", "gini", "hhi", "top1_share", "top2_share", "top_recording"]].to_csv(
        FIGDIR / "fig4_concentration.csv", index=False)
    (FIGDIR / "fig4_concentration.json").write_text(json.dumps(summary, indent=2))
    print(f"  fig4: {len(df)} (work, focus) groups plotted")


def fig6_floor_check() -> None:
    path = OUT / "model" / "famous_floor_check.csv"
    if not path.exists():
        print("  fig6: skipped -- analysis/outputs/model/famous_floor_check.csv not found "
              "(run analysis/05_model.py first)")
        return
    fam = pd.read_csv(path).sort_values("ratio").reset_index(drop=True)
    work_labels = {"op13": "Pathetique", "op31no2": "Tempest", "op27no2": "Moonlight", "op2no3": "Op. 2 No. 3"}
    fam["label"] = fam.apply(lambda r: f"{r.pianist} ({work_labels[r.work]}, {r.step}, {r.ratio:.2g}x)", axis=1)
    fam["color"] = np.where(fam["consistent"], GOOD, SERIOUS)

    fig, ax = plt.subplots(figsize=(8.5, 7.3))
    y = np.arange(len(fam))
    ax.barh(y, fam["bound"] * 100, color=GRID, height=0.5, zorder=1)
    ax.scatter(fam["share"] * 100, y, color=fam["color"], s=70, zorder=3,
               edgecolor=INK, linewidth=0.6)
    ax.set_yticks(y, fam["label"], fontsize=8)
    ax.invert_yaxis()
    ax.set_xlabel("Direct-entry share (%)")
    n_consistent, n_total = int(fam["consistent"].sum()), len(fam)
    ax.set_title(f"Model estimate vs. the algebraic floor, every famous rising step\n"
                 f"{n_consistent}/{n_total} consistent -- remaining are documented exceptions, "
                 f"not silent failures (see AI_LOG.md)", fontsize=11)
    ax.grid(axis="x", which="major")
    ax.set_axisbelow(True)
    for spine in ("top", "right"):
        ax.spines[spine].set_visible(False)
    from matplotlib.patches import Patch
    from matplotlib.lines import Line2D
    ax.legend(handles=[
        Patch(color=GRID, label="algebraic floor (1 - 1/ratio) -- model-free, must hold if rho <= 1"),
        Line2D([0], [0], marker="o", color="none", markerfacecolor=GOOD, markeredgecolor=INK,
               markersize=8, label="estimate clears the floor"),
        Line2D([0], [0], marker="o", color="none", markerfacecolor=SERIOUS, markeredgecolor=INK,
               markersize=8, label="documented exception (see AI_LOG.md / README decisions log)"),
    ], frameon=False, fontsize=7.5, loc="upper center", bbox_to_anchor=(0.5, -0.09), ncol=1)
    save(fig, "fig6_floor_check")

    fam[["work", "pianist", "step", "ratio", "share", "bound", "consistent", "named_exception"]].to_csv(
        FIGDIR / "fig6_floor_check.csv", index=False)
    (FIGDIR / "fig6_floor_check.json").write_text(
        fam[["work", "pianist", "step", "ratio", "share", "bound", "consistent", "named_exception"]]
        .to_json(orient="records", indent=2))
    print(f"  fig6: {n_consistent}/{n_total} consistent, plotted")


def main() -> None:
    print("06_figures")
    fig1_step_ratios()
    fig3_direct_share()
    fig4_concentration()
    fig6_floor_check()
    print(f"  wrote PNG+SVG+JSON+CSV for each figure to {FIGDIR.relative_to(ROOT)}/")


if __name__ == "__main__":
    main()
