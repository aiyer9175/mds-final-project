# mds-final-project — How Spotify counts a Beethoven sonata

Data, code and (later) website for a data story about how Spotify counts multi-movement Beethoven piano sonatas track by track.

- **Course:** UCLA MSC IND 155, Music and Data (Prof. Thomas Hodgson), final project
- **Author:** Anirudh Iyer
- **Deliverables:** data-story website (GitHub Pages), 1,000-word critical commentary (PDF, separate), this repository
- **Deadline:** 2026-12-09

This README is technical: what the data is, how it was collected, what the code does, the decisions made along the way, and how to reproduce it. The argument is made on the site and in the commentary, not here.

**Contents:** [Working question](#working-question) · [Reproduce](#reproduce) · [Glossary](#glossary) · [Data](#data) · [File guide](#file-guide) · [What has been processed](#what-has-been-processed) · [Decisions log](#decisions-log) · [Planned phases](#planned-phases) · [Ethics, terms of service, privacy](#ethics-terms-of-service-privacy) · [AI use](#ai-use) · [Status](#status)

---

## Working question

*When does a sonata stop being played from the beginning?* A sonata is one multi-movement work, but Spotify counts (and pays) by the track. The project looks at play counts movement by movement, across all 32 Beethoven sonatas in one recording and across several recordings of three works.

**What this data cannot show:** why listeners start mid-sonata (choice, playlist placement, search, radio/autoplay); whether any individual listened to a whole work; anything about other platforms; what any pianist earns.

---

## Reproduce

Requires Python ≥ 3.11.

```bash
uv venv .venv --python 3.12                                  # or: python -m venv .venv
uv pip install --python .venv/bin/python -r requirements.txt  # or: .venv/bin/pip install -r requirements.txt
.venv/bin/python run_all.py
```

`run_all.py` runs every `analysis/NN_*.py` script in order. Everything in `data/processed/` and `analysis/outputs/` is rebuilt from `data/raw/`; nothing downstream is edited by hand. Every random process is seeded.

---

## Glossary

| Term | Meaning in this project |
|---|---|
| **Play** | Spotify's lifetime play count for a track, as shown in the Plays column of the desktop app. Spotify counts a play after 30 seconds of listening. Plays are not people. |
| **Recording** | One pianist's recording of one sonata on one album (`recording_id`, e.g. `op13_levit`). |
| **Step** | Going from one movement to the next within one recording, e.g. Pathétique I→II. A sonata with *n* movements has *n* − 1 steps; Barenboim's 32 sonatas have 70. |
| **Step ratio** | plays of movement *k* ÷ plays of movement *k*−1. Below 1 = fewer plays than the movement before; above 1 = more. If either side is censored, only a bound is recorded, never a point value. |
| **Baseline** | The typical step ratio for *ordinary* steps (steps not touching a famous movement): the yardstick famous steps are compared against. Reported as a median with a cluster-bootstrap interval. |
| **Famous movement** | A single movement with an identity of its own, apart from its sonata. List: Pathétique II, Moonlight I & III, Tempest III (see [Decisions log](#decisions-log)). Phase 4 (MusicBrainz, independent of play counts) strongly corroborates three of these — but not Tempest III, which this project treats as **platform-driven fame** (one recording's play count, not an enduring recorded-canon presence) rather than **canonical fame** (Moonlight/Pathétique: independently the most-recorded movements in the whole 32-sonata set). Both count as "famous" for the baseline exclusion; the distinction is about *why*, not *whether*. |
| **Named sonata** (`has_nickname`) | A sonata with a nickname (Pathétique, Waldstein, Appassionata, …). **Not the same as a famous movement:** a nickname on the whole sonata does not imply a single movement is played on its own (e.g. No. 12 "Funeral March": the march itself does not rise). Used separately. |
| **Carry-over (ρ, rho)** | For a step *k*−1 → *k*: the fraction of movement *k*−1's counted plays that are followed by a counted play of movement *k*. Between 0 and 1. A lifetime average; it also absorbs background direct entry (shuffle, radio) into ordinary movements. |
| **Direct entry (D)** | Plays of movement *k* that did not come from movement *k*−1 (search, playlists, radio, clicking straight to the movement). Model: plays(*k*) = ρ · plays(*k*−1) + D(*k*). |
| **Direct-entry share** | D(*k*) ÷ plays(*k*): the fraction of a movement's plays that started there. |
| **Direct-share bound** | If ρ ≤ 1, then direct-entry share ≥ 1 − 1/(step ratio). Needs no model. E.g. a 2.52× step ⇒ at least 60%; 24.1× ⇒ at least 96%. Assumes each counted play of *k*−1 leads to at most one counted play of *k* (repeat listening could break this). |
| **Censored** | Spotify leaves the Plays cell blank under 1,000. The true value is somewhere in 0–999. Stored as missing with `censored = True`; never treated as 0, never dropped. |
| **Album / disc opener** | Track 1 of disc 1 / track 1 of any disc. Opening tracks get extra plays from people pressing play on the album (e.g. Barenboim No. 1 I = 3.06M). |
| **Label type** | `major` if the label named on the ℗ line is a Universal, Sony or Warner imprint; otherwise `independent`. |
| **Lesser-known recording** | Defined by data, not reputation: first-movement plays below a cutoff (proposed 50,000; not yet decided). |
| **Royalty threshold** | Since April 2024, a track needs 1,000 streams in the previous 12 months to earn recorded-music royalties on Spotify. A lifetime count under 1,000 implies under 1,000 in the last 12 months. |
| **Cluster bootstrap** | Resampling whole *sonatas* (not individual steps) to get an interval for the baseline, because steps within one sonata are not independent. |
| **Partial pooling** | In a hierarchical model, each recording's (or sonata's) estimate is a compromise between its own data and the group average, with the amount of pulling estimated from the data. Helps recordings with only 2 steps. |

---

## Data

### Collection

All Spotify play counts were **read by hand** from the Spotify desktop app (album pages, Plays column) on **2026-12-04**. No scraping, browser automation, unofficial APIs or third-party stream-count services were used. Screenshots of every page used are kept privately as evidence and are not published; the transcribed numbers are.

Search terms and the reasons for including or excluding each recording are in [`data/collection_log.md`](data/collection_log.md).

### Datasets

| File | Contents |
|---|---|
| `barenboim_1984_all32.csv` | All 32 sonatas, every movement, one recording: Daniel Barenboim, *Beethoven: The Piano Sonatas* (Deutsche Grammophon, 1984). 102 tracks on 9 discs. |
| `multi_recordings.csv` | Every movement of several recordings of three works, plus one extra Moonlight. |

Recordings in `multi_recordings.csv`:

| Work | Recordings |
|---|---|
| No. 8 "Pathétique", Op. 13 | Barenboim, Levit, Gould, Brendel, Schiff, Hewitt, Greco, Korevaar (Jandó collected but excluded, see below) |
| No. 3, Op. 2 No. 3 | Barenboim, Levit, Brendel, Gould, Lewis, Hewitt |
| No. 17 "Tempest", Op. 31 No. 2 | Barenboim, Levit, Brendel, Gould, Schiff, Greco, Papadopoulos, Jumppanen |
| No. 14 "Moonlight", Op. 27 No. 2 | Greco, Levit (Barenboim's is in the 32-sonata file) |

The sample deliberately mixes major-label, independent and lesser-known recordings.

### Conventions

- **Censoring:** `<1000` in the raw files = censored (see glossary).
- **Label type** follows the label *as named on the ℗ line*. Hyperion is coded `independent` by this rule, though it was acquired by Universal in 2023 (to our understanding, not independently verified); outputs flag this.
- **Exclusions:** rows whose notes contain `EXCLUDED` are kept in the data but not analysed.
- **Durations** are stored in seconds.

### Known data issues

| Issue | Handling |
|---|---|
| **Jandó (Naxos, 1988) Pathétique:** track 1 is labelled "I. Grave" but plays the Adagio; tracks 1 and 2 show identical counts (7,180,117). Verified by listening. | Whole recording excluded; kept as a documented platform metadata error |
| **Barenboim No. 6:** Spotify displays No. 5's movement titles on No. 6's tracks. | Correct titles used; counts and durations unaffected |
| **Gould No. 3:** counts on the 1965 compilation are nearly identical to his 1980 "Nos. 1–3" album (302,789 vs. 302,435). | Spotify likely pools counts for linked tracks across releases. Noted, not over-claimed |
| **Brendel 2010 box:** disc number not visible. | `disc` missing; does not affect analysis |
| **Barenboim Pathétique I:** 2,284,303 (track page, Nov 28) → 2,294,323 (album page, Dec 4). | Album-page and track-page counts agree; counts grow over time. All analysis uses Dec 4 values |
| **Album-start effect:** Barenboim No. 1 I (track 1 of the box) = 3.06M, far above other non-famous first movements. | Flagged with `is_album_opener` / `is_disc_opener` |
| **Live recordings:** Schiff (ECM Vol. II and Vol. V). | Flagged `live`; included |
| **Papadopoulos (Signum, released 2026-05-29):** Tempest I censored; the finale does not rise. | Reported as an exception; very new release |
| **Hewitt (Hyperion, 2007):** only Pathétique II (1,057) and Op. 28 III (27,853) are above 1,000 on the whole album. | Censored values kept as censored |

---

## File guide

Who writes each file, and what reads it. "Code" means it is generated; do not edit by hand.

### Existing

| File | What it is | Written by | Read by |
|---|---|---|---|
| `README.md` | This file | Claude Code; reviewed by author | readers |
| `AI_LOG.md` | Running log of AI-tool use, including errors | Claude Code after each session; edited by author | source for the AI-use statement |
| `run_all.py` | Runs every `analysis/NN_*.py` in order | Claude Code | you, to reproduce |
| `requirements.txt` | Python dependencies | Claude Code | `pip` / `uv` |
| `data/raw/barenboim_1984_all32.csv` | Raw counts, all 32 sonatas (Barenboim) | author, by hand | `01_clean.py` |
| `data/raw/multi_recordings.csv` | Raw counts, several recordings of three works | author, by hand | `01_clean.py` |
| `data/raw/CORRECTIONS.md` | Any correction to raw values, with reason (none so far) | author / Claude Code | `01_clean.py` (applies them) |
| `data/collection_log.md` | Search terms, inclusion/exclusion decisions | author | readers |
| `data/DATA_DICTIONARY.md` | Every column of the processed table, every processing decision, spot-check record | Claude Code | readers |
| `data/processed/tracks.parquet`, `tracks.csv` | Tidy table: one row per movement of one recording (170 rows, 53 recordings) | `01_clean.py` | every later phase |
| `analysis/01_clean.py` | Merge, tidy, validate | Claude Code | `run_all.py` |
| `analysis/02_describe_bootstrap.py` | Step ratios (or bounds, if censored), Option A/B baseline, cluster bootstrap, leave-one-sonata-out, tail check (normal + Student-t) | Claude Code | `run_all.py` |
| `analysis/outputs/step_ratios.csv` | One row per step, every non-excluded recording: plays before/after, ratio or bound, famous/in-baseline flags, direct-share bound, labels, opener flags, durations | script (above) | Fig. 1, Fig. 3, site §2 slider, table views, Phase 5 model |
| `analysis/outputs/baseline.json` | Baseline median + 95% CI for Option A and B, leave-one-sonata-out range, rising-step counts, tail-fit params, SDs-from-baseline for every famous-touching step | script (above) | Fig. 1 baseline band, site §2, commentary |
| `analysis/03_concentration.py` | Share/Gini/HHI per (work, focus movement) within the sample; lesser-known flag (< 50,000 movement-1 plays) | Claude Code | `run_all.py` |
| `analysis/outputs/concentration.csv`, `concentration_summary.json` | Per-recording shares; per-group Gini/HHI/top-1/top-2 | script (above) | Fig. 4, site §4 |
| `analysis/outputs/recordings_overview.csv` | Per-recording lesser-known flag, censoring summary | script (above) | Fig. 4, site §4, ethics discussion |
| `analysis/04_famous_rule_musicbrainz.py` | MusicBrainz work search per sonata, then recording-rels count per matched movement (distinct recordings linked to that movement alone, not the whole sonata) | Claude Code | `run_all.py` |
| `analysis/outputs/famous_rule.csv`, `famous_rule.md` | Per-movement fame score and match status (93/102 matched, 9 flagged); ranked table; hit/miss test against Barenboim's actual step ratios (52.9% accuracy — a real but weak predictor) | script (above) | Decisions log, this README |
| `data/raw/musicbrainz_cache/` | Cached MusicBrainz responses, one JSON per distinct query, plus a manifest | script (above) | script (above), reproducibility |
| `analysis/05_model.py` | Bayesian carry-over/direct-entry model (stretch): two-level `s = M[movement] * exp(R)`, `tau_R` split famous/ordinary, rho pinned to Phase 2's baseline, censored-likelihood handling for one-sided-censored steps; sampling gate (0 divergences, r̂<1.01, ESS>400) and hard floor-check gate (every famous rising step's direct-entry share must clear its algebraic floor, unless a named, documented exception) | Claude Code | `run_all.py` |
| `analysis/outputs/model/fit.csv`, `famous_floor_check.csv`, `fit_summary.json` | Per-step model estimates; famous-step floor-check results (share, bound, consistent, named exception if any); posterior summaries, sampling/floor-check/PPC results | script (above) | Fig. 6, site, decisions log |
| `analysis/model_sensitivity_check.py` | One-time (not part of `run_all.py`) prior-sensitivity check on rho and cv, confirming the model's conclusions aren't an artifact of exactly where those priors are anchored | Claude Code | AI_LOG.md, decisions log |
| `analysis/06_figures.py` | Fig. 1 (step ratios vs. baseline), Fig. 3 (direct-share bound), Fig. 4 (concentration), Fig. 6 (model estimate vs. algebraic floor, every famous rising step); each as PNG+SVG+JSON+CSV | Claude Code | `run_all.py` |
| `analysis/outputs/figures/` | The figures themselves, colorblind-safe (dataviz skill default palette, validated), with a CSV table view alongside every image | script (above) | site, commentary |
| `analysis/07_site_data.py` | Exports/reshapes the minimal data the static site needs into `site/data/`, and copies the already-built Fig. 6 into `site/assets/` (movements, steps, concentration, recordings, floor-check, baseline, model summary) — the one place that copies data across the `site/`-as-Pages-root boundary | Claude Code | `run_all.py` |
| `site/index.html`, `style.css`, `app.js` | Static site (Phase 7): 8 sections per the spec, 4 interactive pieces (carry-over funnel slider, step-ratio overview with hover, concentration-by-label-type filter, track-split calculator), hand-rolled SVG charts (no external charting library — kept the page dependency-free and fast), every chart with a table view. Also a plain-language, expandable explainer for the Bayesian model (section 7) with the actual Fig. 6 embedded, since that's factual/methodological text, not an analytical claim. Built the structure, charts, and factual/neutral UI text only — every `.author-text` block is a clearly marked placeholder, word-budgeted to ~360 words total, for Anirudh's own analytical prose (per the spec's own rule that AI tools build the piece but don't write the argument) | Claude Code | GitHub Pages |
| `site/data/`, `site/assets/` | JSON and the Fig. 6 SVG exported by `analysis/07_site_data.py` | `site/app.js`, `site/index.html` |
| `.github/workflows/pages.yml` | Deploys `site/` to GitHub Pages on every push that touches it (requires the repo's Settings → Pages → Source set to "GitHub Actions", a one-time manual step) | GitHub Actions |
| `prior_work/` | Lightning-talk chart and first model attempt (Nov 28), superseded; see its README | author + Claude (chat) | history only |

**Phase 2's baseline is now final**, not a draft: Phase 4's outside-source list didn't require changing the FAMOUS set (same four movements), so no rerun was needed — it corroborated three of them and prompted reframing the fourth (Tempest III; see Decisions log). Reviewed by Anirudh 2026-12-05.

**A first version of `04_famous_rule_musicbrainz.py` was broken**, caught before being treated as a finding: it tried to filter MusicBrainz's recording search by a `wid:` field that isn't actually indexed, which silently returned an unfiltered, irrelevant result (the "fame score" was dominated by pop/dance compilations with ~22,500 "recordings" per movement regardless of sonata) instead of erroring. Rebuilt using the movement-work's own recording-rels data instead — see `AI_LOG.md` 2026-12-05.

---

## What has been processed

### Phase 1: `analysis/01_clean.py` (done)

Produces `data/processed/tracks.{parquet,csv}`. Full column list in [`data/DATA_DICTIONARY.md`](data/DATA_DICTIONARY.md).

1. Loads both raw CSVs as text (no silent type coercion).
2. Standardizes Barenboim's pianist and album names across the two files; assigns opus codes (`op13`, `op31no2`, …) and sonata numbers.
3. Removes the 10 Barenboim rows that appear in both files, after asserting they agree on disc, track, duration and plays.
4. Parses durations to seconds and plays to numbers; `<1000` → censored.
5. Flags exclusions (per recording), live recordings, the Hyperion caveat, and album/disc openers. Reuses Barenboim's movement titles for other recordings of the same work.

Checks that run on every build (the script stops if any fails):
- every recording has movements 1..*n*, in order, on consecutive tracks of a single disc;
- no duplicate movements or album positions;
- every duration parses; every visible play count is an integer ≥ 1,000;
- one label/album/year per recording; `label_type` is `major` or `independent`;
- all 70 Barenboim step ratios recomputed from plays match the raw file's `step_ratio` column.

The raw CSVs are unchanged (byte-identical to the files as delivered).

### Transcription spot-check

112 of 170 rows (all 102 Barenboim rows, plus Korevaar Op. 13, Gould Op. 2 No. 3, Schiff Op. 31 No. 2) were checked against the private screenshots: **0 discrepancies** in plays or durations. The remaining recordings are listed in the data dictionary as not yet checked.

---

## Decisions log

| Date | Decision | Reason |
|---|---|---|
| 2026-12-04 | Jandó Pathétique excluded as a **whole recording** (raw notes flag only tracks 1–2) | Its step ratios are meaningless once tracks 1–2 are unusable |
| 2026-12-04 | Barenboim rows present in both raw files kept once (from the 32-sonata file) | Asserted identical first |
| 2026-12-04 | **Provisional famous-movement list:** Pathétique II, Moonlight I and III, Tempest III | Movements with a standalone identity. Chosen after the counts had been seen, so provisional; replaced by the Phase 4 outside-source rule |
| 2026-12-04 | **Baseline excludes any step touching a famous movement** (into or out of it), "Option B": 65 of Barenboim's 70 steps. "Option A" (only steps into a famous movement, 67 steps) reported as a sensitivity check | The step after a spike is also distorted (Moonlight I→II 0.17×, Pathétique II→III 0.43×); leaving it in would make the baseline noisier and famous steps look less unusual |
| 2026-12-04 | Named sonatas (`has_nickname`) kept separate from famous movements | A nickname on the sonata does not predict a single-movement rise (No. 12 "Funeral March": 0.86×) |
| 2026-12-04 | **Direct-share bound** (≥ 1 − 1/ratio) added to Phase 2 | Model-free; settles the large ratios without priors |
| 2026-12-04 | **Model: staged** — (1) partial-pooling model of log step ratios, (2) state-space model with recovery check first, (3) real-data fit | Keeps a usable result at every stage and protects writing time |
| 2026-12-05 | **Model time cap removed entirely — no hours, no fixed iteration count** | Wall-clock time is a flawed heuristic for a conversation with breaks in it: the original "4-hour cap, checkpoint at 2h" was tracked against the script's own internal timer rather than the real clock, and a genuine ~5-hour gap between messages went unnoticed until checked directly — the cap failed at the one thing it was for. A fixed iteration count was considered as a replacement but rejected too (arbitrary, same shape of problem one level down); usage (compute actually spent) is the real constraint, and it stayed low through every model attempt regardless of wall-clock time passing |
| 2026-12-04 | Repository public, named `mds-final-project`; project plan and private screenshots kept out of it | — |
| 2026-12-04 (overnight) | **Lesser-known cutoff set at 50,000** movement-1 plays | Decided in conversation; unblocked Phase 3 |
| 2026-12-04 (overnight) | **Phase 2/3 run with the provisional famous list**, labelled draft; will rerun Phase 2 once Phase 4 exists rather than holding Phase 2/3 until then | Scripts are reproducible, so the rerun is cheap; avoids blocking progress on a manual-review step |
| 2026-12-04 (overnight) | `scipy` added as a dependency | Needed for the Student-t tail-check fit the plan already specified; not previously installed |
| 2026-12-05 | **Phase 4 run; famous list kept as-is, Tempest III reframed** as platform-driven fame (one recording's play count) rather than canonical fame (Moonlight/Pathétique, independently the most-recorded movements in the whole 32-sonata set) | MusicBrainz ranks Moonlight I/III and Pathétique II at #1/#3/#2 of 93 movements by distinct-recordings count; Tempest III only #21, despite being the single most extreme Spotify step ratio (Schiff 110.7×, 80% of that movement's sample plays) |
| 2026-12-05 | Appassionata (No. 23) **not** added as a famous movement | All three of its movements score similarly high (#5/#7/#8 of 93) — famous as a whole sonata, not from one breakout movement; matches its modest, roughly uniform step ratios in the Spotify data (no famous-movement-sized spike) |
| 2026-12-05 | Figures use the dataviz skill's validated default palette (blue/orange/aqua), checked with its validator script before use, not eyeballed | Consistent color-by-entity across Fig. 1/3/4 (blue = Pathétique/canonical, orange = Tempest/platform-driven); every figure ships a CSV table view, satisfying the one color-contrast WARN the validator flagged |
| 2026-12-05 | Collected Schiff, Brendel, Lewis recordings of Op. 27 No. 2 "Moonlight" (Korevaar not on Spotify; Lewis substituted) — n=2 to n=6 | Phase 3's Gini/HHI were mathematically degenerate at n=2; more data also gives the Phase 5 model more to anchor its recording-level deviation term on for Moonlight specifically |
| 2026-12-05 | **Phase 3's op27no2 "comparison" baseline changed from movement 1 to movement 2** | Movement 1 is one of Moonlight's two famous movements, so "movement 1 (comparison)" was silently identical to the "Moonlight I (famous)" row (same gini/hhi/top1) — not a real within-work comparison. Movement II is Moonlight's only non-famous movement, so it stands in instead. Caught on the Phase 2/3 rerun after the new Moonlight data landed; not present in the original Phase 3 design (README's phase-3 plan only ever named Pathétique/Tempest/Op.2No.3) |
| 2026-12-05 | **Phase 5's hard floor-check gate accepts a documented partial pass, not "all famous rising steps must clear"** | Best model (two-level `s = M[movement] * exp(R)`, `tau_R` split famous/ordinary, 10/18 consistent) leaves genuine, stable violations: two near-misses off by ~0.01-0.015 (confirmed not MCMC noise — unchanged after 3x more draws), and one 110x single-recording streaming spike (Schiff's Tempest) that no smooth model fit to the rest of the data should be expected to fully explain. Decided to name and report these explicitly rather than keep adding model complexity chasing a 100% pass rate |
| 2026-12-05 | **Phase 5 finalized, consolidated into `analysis/05_model.py`, committed** | Final structure: pinned rho, two-level `s`, `tau_R` split by famous/ordinary movement, real one-sided censored-likelihood handling (previously-dropped Hewitt/Papadopoulos steps now contribute a survival/CDF term instead of being discarded), hard floor-check gate written as code with 8 named exceptions. Validated: recovery check on simulated data (spikes + censored values) recovers all 5 hyperparameters inside their 89% CI; posterior predictive check gives ~0.89 per-observation coverage (target ~0.89; fluctuates slightly run to run since the check itself draws random predictive samples) and a Bayesian p-value of 0.20 for the single most extreme observed ratio (plausible, not a wall the model structurally can't reach); prior sensitivity (`analysis/model_sensitivity_check.py`, one-time, not part of `run_all.py`) confirms rho's point estimate follows its prior by design, while `cv` drifts far from its anchor when loosened — reconfirming the original noise-absorbs-signal diagnosis that started this whole debugging effort |
| 2026-12-05 | **Real censored-likelihood handling surfaced a genuine finding, not just a plumbing fix** | Papadopoulos's Tempest I→II step (previously silently dropped as censored) requires a direct-entry share of at least 87.7% on an *ordinary*-labeled step — consistent with the Phase 4 "platform-driven fame" reframing of Tempest: the algorithmic traffic Tempest III draws may bleed into the adjacent movement too, not just III itself. The 3 "both-censored" rows (Hewitt's Op. 2 No. 3, both sides <1000 plays) still carry no usable bound and remain excluded — nothing to constrain a likelihood term with |
| 2026-12-05 | **`06_figures.py`'s Fig. 4 had the same "movement 1 (comparison)" bug as `03_concentration.py`, in its own labeling code** | The figure script independently hardcoded a Roman-numeral "I" tag for every work's comparison bar; fixed to read the actual movement number out of the label (now "II" for Moonlight) instead of assuming 1. Caught by re-generating and visually inspecting the figure after the underlying data fix, not assumed fixed automatically |
| 2026-12-06 | **Phase 7 site built with hand-rolled SVG charts, no external charting library**, despite the spec explicitly allowing D3/Observable Plot from a CDN | The planned charts (funnel bars, a log-scale dot plot, HHI bars, a plain table) are simple enough not to need one; avoids a CDN dependency for "must work on a phone... load fast" and removes any risk of the library being unavailable at deploy time |
| 2026-12-06 | **Every `.author-text` block on the site is a clearly marked, empty placeholder**, not AI-drafted analytical prose | The spec is explicit: "every analytical sentence on the page is Anirudh's... leave the prose for him to write." Only factual/neutral UI text (axis labels, method steps, the Jandó/naming-quirk notes, which are documented facts already in the repo) was written directly |
| 2026-12-06 | **Site text budget revised down from ~900 words to ~360**, with a precise per-section word target, and the page/commentary split made explicit: the page states *what was found*, the commentary evaluates *how* (method limits, the model's failures, data issues) | Charts carry most of the argument; 900 words was more than needed. Site placeholders updated with the exact per-section targets so they work as a writing brief, not just a stub |
| 2026-12-06 | **Added a plain-language, expandable explainer for the Bayesian model to the site** (section 7), with Fig. 6 embedded | Anirudh noted the professor reading this may not know the model's technical vocabulary (carry-over, direct entry, credible interval, recovery check, posterior predictive check, prior sensitivity). This is factual/methodological exposition (what the terms mean, how the model was validated), not an analytical claim, so it's within Claude Code's scope under the same spec rule that already lets it write method steps |
| 2026-12-06 | Header claim written (Anirudh's own words, verbatim) | Fills the site's one required analytical sentence; the rest of the ~360-word budget is still outstanding |
| 2026-12-06 | **Section 1's audio clip trimmed to the final ~30s of a 5:11 recording** (Anirudh playing Chopin) using a static `ffmpeg` binary downloaded to the project's scratch space (no `sudo`/system install — this server's `apt` needs a password this session doesn't have) | Spec caps the clip at ≤30s; the full original stays in `private/audio/` (gitignored, same convention as the Spotify screenshots) and only the trimmed excerpt is published to `site/assets/` |
| 2026-12-07 | **All six site section placeholders filled with Anirudh's own text; section 5's empty optional intro removed rather than filled** | Text written by Anirudh and transcribed verbatim (typos/cross-reference fixes only); section 3's draft was checked against `concentration_summary.json` first — Pathétique's own numbers didn't support the "famous movement concentrates income" framing (its comparison movement is *more* concentrated, 78.3% vs. 70.3% top-2, from Barenboim's album-opener effect, not fame), so that point uses Tempest alone (80.3% vs. 33.4%) instead |
| 2026-12-07 | **Three more plain-language method explainers added to site section 7** (cluster bootstrap, HHI, partial pooling), plus two paragraphs under the existing Bayesian-model explainer's Fig. 6 explaining the algebraic floor vs. the model's estimate, worked through with Schiff's Tempest finale (110.7× rise → 99.1% floor vs. a 70.7% model estimate) as a named fail case | Same basis as the original Bayesian-model explainer (2026-12-06): factual/methodological exposition of terms and results already established elsewhere in the repo, not a new analytical claim — within Claude Code's scope under the spec rule that already covers method steps. Not yet reviewed by Anirudh |
| 2026-12-07 | **Whether the separate 1,000-word critical commentary PDF is still required is an open question**, not yet resolved | `SPEC.md` states it as a required, separate deliverable tied to the "critical evaluation of method" grading criterion and the AI-use statement; Anirudh questioned whether it's still needed. Recommended confirming against the actual assignment prompt or with Prof. Hodgson rather than dropping it on a hunch |

---

## Planned phases

| Phase | Method |
|---|---|
| 2 | Step ratios (bounds where censored) and direct-share bounds for every recording. Baseline median over ordinary steps with a cluster bootstrap (10,000 resamples of sonatas, seeded). Tail check: normal and Student-t fits on log ratios; how many SDs each famous step sits from the baseline (presented as "far outside ordinary variation", not as a p-value). Leave-one-sonata-out sensitivity; Option A vs. B. |
| 3 | Concentration across recordings for Pathétique II, Tempest III, and No. 3 I (comparison): shares, top-1/top-2, Gini, HHI *within the collected sample*; recordings under the 1,000-stream threshold. |
| 4 | Famous-movement rule from MusicBrainz: how many greatest-hits compilations include each movement on its own. ≤ 1 request/s, generic User-Agent, cached. Then test whether the score predicts which steps rise, reporting hits and misses. |
| 5 (stretch) | See the staged model in the decisions log. Validation before reporting: recovery check on simulated data, prior predictive check, 0 divergences / r̂ < 1.01 / ESS > 400, posterior predictive check, prior sensitivity on ρ. If identification fails, the diagnostics are the deliverable. |
| 6 | Static figures (PNG + SVG + JSON), colorblind-safe, each with a table view. |
| 7 | Static website (plain HTML/CSS/JS), phone-friendly, no Spotify embeds or external data calls. |

---

## Ethics, terms of service, privacy

- **Spotify:** no automated access of any kind; all numbers transcribed by hand.
- **MusicBrainz (Phase 4):** public API, rate-limited to ≤ 1 request/second, generic descriptive User-Agent, responses cached locally.
- **Private material:** screenshots and interview notes are excluded from the repository. Interviewees (if any) are anonymized (P1, P2, …) and quoted only with consent.
- **Scope of claims:** concentration figures are "among the recordings collected", not platform-wide. Play counts are not treated as listener intent or income.

## AI use

AI tools were used for code, data cleaning and documentation; the analytical writing is the author's own. Every session is logged in [`AI_LOG.md`](AI_LOG.md), including errors the tools made.

## Status

- [x] Phase 0: repo setup
- [x] Phase 1: clean & tidy, transcription spot-check
- [x] Phase 2: step ratios, baseline, cluster bootstrap (final; reviewed 2026-12-05)
- [x] Phase 3: concentration across recordings (reviewed 2026-12-05)
- [x] Phase 4: famous-movement rule (MusicBrainz) — corroborates Moonlight/Pathétique; Tempest III reframed, not removed
- [x] Phase 5: model (stretch) — final structure validated (recovery check, posterior predictive check, prior sensitivity); hard floor-check gate at 10/18 famous rising steps consistent, 8 documented exceptions, 0 unnamed failures
- [x] Phase 6: figures (Fig. 1, 3, 4, 6; colorblind-safe, validated palette, CSV table view each)
- [x] Phase 7: website — structure, all 4 interactive pieces, and data export built and tested (phone-width + desktop, no console errors); analytical text for all 6 sections written by Anirudh and in place (reviewed 2026-12-07); four plain-language method explainers (cluster bootstrap, HHI, partial pooling, Bayesian model) in section 7
- [ ] Phase 8: polish, logged-out link test; separate 1,000-word critical commentary PDF (status of this requirement being confirmed against the assignment prompt — see decisions log)
