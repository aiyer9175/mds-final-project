# AI-use log

Source for the AI-use statement (first page of the submission): **which tools, for what, what I checked, what the model got wrong**, and where terms of service were uncertain.

**How to add an entry** (Claude Code appends one after every session; Anirudh reviews and edits):

```
### YYYY-MM-DD — <tool> — <short task name>
- Used for:
- What Anirudh checked (and how):
- What the model got wrong / had to be corrected:
- Uncertainty or ToS notes:
- Files touched:
```

---

## Entries so far (from the Claude chat, Nov 3 – Dec 4, 2026)

### 2026-11-03 to 11-09 — Claude (chat) — Planning, Week 6 field work, pitch support
- Used for: explaining assignment specs; brainstorming project ideas (Carnatic recommendation audit, piano sonata streaming); structuring (not writing) the Week 6 journal entry; formatting the Track A field spreadsheet; drafting interview questions.
- What I checked: assignment specs against the syllabus; wrote the journal entry and pitch myself.
- What the model got wrong: said Track A "needed" 25 entries (the syllabus says "aim for at least 25"); flagged a "Mr. Brightside is a top-10 song" claim as unsupported (it was my claim; I removed it).
- Notes: journal and pitch prose are my own; the model made deletion-level cuts to the Week 6 journal draft, disclosed at the time.

### 2026-11-28 — Claude (chat) — Lightning talk: data, chart, slides
- Used for: data-collection protocol; transcribing Spotify counts I collected; computing step ratios; making the step-ratio chart; drafting a 3-slide deck and speaker notes.
- What I checked: re-verified the Pathétique I count on the track page; added my own memorization annotations; reworded slide text.
- What the model got wrong: initially assumed Spotify album pages show a Plays column with no caveat (it was hidden at narrow window width; later confirmed it appears when maximized); a first Bayesian model sketch did not converge (385 then 4 divergences; wide intervals) and was not presented.
- Notes: Spotify data collected by hand from the desktop app; no scraping.

### 2026-12-04 — Claude (chat) — Final-project scoping and data collection
- Used for: scoping the project against the final-project spec; collection protocol (recording selection mix, label rule, censoring rule); transcribing screenshots of ~25 album pages into CSVs; computing ratios and concentration shares; writing this spec for Claude Code.
- What I checked: listened to the Jandó Pathétique tracks (found track 1 is the Adagio, mislabelled); confirmed labels from ℗ lines for Greco (OnClassical), Korevaar (Prospero), Lewis (harmonia mundi), Hewitt (Hyperion); confirmed Brendel album choice.
- What the model got wrong: inferred label types from album covers (corrected: ℗ line is the rule); suggested Brendel's 1975 album and recordings by Paul Lewis/Samuel Bach for the Pathétique that weren't findable or were on a different album; suggested Bavouzet's Pathétique, which isn't on Spotify; a script errors on mixed data types (fixed).
- Uncertainty / ToS: Spotify data collected manually (no automation, per Spotify's terms as we understand them). Hyperion's ownership (Universal, 2023) is from the model's knowledge, not verified. Transcriptions of screenshots need a 10% spot-check against `private/screenshots/` (TO DO).

### 2026-12-04 (evening) — Claude Code (Opus 5.5) — Phase 0–1: repo setup, cleaning, transcription spot-check
- Used for: repo scaffold, `.gitignore`, Python 3.12 venv; `analysis/01_clean.py` (merge both CSVs into one tidy table with censoring, exclusion and album/disc-opener flags, plus validation checks); `run_all.py`; `DATA_DICTIONARY.md`, `CORRECTIONS.md`, technical README; spot-checking the transcribed counts against the private screenshots.
- What Anirudh checked (and how): TO DO — review exclusion rule (whole Jandó recording), Barenboim de-duplication, and the spot-check record in `data/DATA_DICTIONARY.md`.
- What the model got wrong / had to be corrected:
  - Ran the setup command (git init, folders, `.gitignore`, venv) although the tool call was reported as rejected; Anirudh had interrupted to upload files first. The files were created anyway, and this was disclosed in the session.
  - The handoff zip's `.gitignore` overwrote the one Claude Code wrote, dropping `.venv/` and leaving the zip itself (which contains `private/screenshots`) unignored; fixed by adding `*.zip` and `.venv/`.
  - First version of the step-ratio transcription check had a pandas bug (`.assign` on an empty frame) that reported 102 false mismatches; fixed, and all 70 ratios then matched.
- Uncertainty or ToS notes: screenshots were read locally by Claude Code for the spot-check only; none were copied, cropped or published. 112 of 170 rows checked (all Barenboim + Korevaar, Gould Op. 2/3, Schiff Op. 31/2), 0 discrepancies. Found that Spotify shows No. 5's movement titles on Barenboim's No. 6 (counts unaffected). Hyperion/Universal ownership still not independently verified.
- Files touched: `.gitignore`, `requirements.txt`, `run_all.py`, `README.md`, `analysis/01_clean.py`, `data/raw/` (CSVs moved in, unedited), `data/raw/CORRECTIONS.md`, `data/DATA_DICTIONARY.md`, `data/processed/tracks.{parquet,csv}`, `AI_LOG.md`.

### 2026-12-04 (late) — Claude Code (Opus 5.5) — Planning decisions, README, repo prep
- Used for: explaining the spec's model, ρ, partial pooling and the baseline to Anirudh; proposing and recording decisions (provisional famous list; Option B baseline; `has_nickname` kept separate from famous movements; direct-share bound ≥ 1 − 1/ratio; model cap raised to 4 h with stages); rewriting README (glossary, file guide, decisions log); updating the local spec; `prior_work/README.md`; repo preparation.
- What Anirudh checked (and how): approved each decision in conversation (Option B, 4-hour staged cap, public repo, SPEC.md kept local, prior_work included). TO DO: review README and this log before the first push.
- What the model got wrong / had to be corrected:
  - Told Anirudh the session ran on his laptop; it runs on a remote server over SSH. Corrected after he asked.
  - First described the provisional baseline as excluding only steps *into* famous movements, without noting that steps *out of* them are also distorted; raised it before anything was run.
  - Flagged (not verified) that the earlier model's 14–89% interval for the Pathétique Adagio is hard to square with the simple bound (≥ 60% for Barenboim's 2.52× step).
- Uncertainty or ToS notes: none new.
- Files touched: `README.md`, `SPEC.md` (local only), `.gitignore` (adds `SPEC.md`), `prior_work/README.md`, `AI_LOG.md`.

### 2026-12-04 (overnight) — Claude Code (Sonnet 5) — Phase 2 (draft) and Phase 3

- Used for: `analysis/02_describe_bootstrap.py` (step ratios/bounds, Option A/B baseline, 10,000-resample cluster bootstrap over Barenboim's 32 sonatas, leave-one-sonata-out, normal/Student-t tail fit, SDs-from-baseline for every famous-touching step); `analysis/03_concentration.py` (share/Gini/HHI per work and focus movement, lesser-known flag at the 50,000-play cutoff Anirudh set in conversation); README file guide, decisions log and status updates.
- What Anirudh checked (and how): TO DO — this ran while he was asleep, nothing reviewed yet. He approved in advance: the 50,000 cutoff, running Phase 2 as a draft on the provisional famous list (to be rerun once Phase 4 exists), and holding all git commits until he looks at the output.
- What the model got wrong / had to be corrected (caught before this was reported done, no user correction needed):
  - First cut of the cluster bootstrap crashed (`KeyError`) because two of Barenboim's 32 sonatas (Op. 13 and Op. 14 No. 2 "Moonlight") have *every* step touching the provisional famous list, so they contribute zero steps to the Option B baseline pool; the resample universe was wrongly built from all 32 sonatas instead of only the ~30 with at least one ordinary step. Fixed before any output was written.
  - Added `scipy` (not previously in `requirements.txt` or the venv) to do the Student-t fit the plan already called for; this is a new dependency and worth a look in review, even though nothing else changed about how it's used.
- Sanity checks performed: every number in `SPEC.md` §3 (median step ratio ≈0.89, 17/70 Barenboim steps rising, all Pathétique/Tempest per-recording ratios) reproduced exactly from the code; full `run_all.py` pipeline (01→02→03) runs clean end to end.
- Things worth a close look in review, not just a skim:
  - `op27no2` (Moonlight) concentration numbers are degenerate (n=2 recordings, Gini/HHI/top-1 collapse to the same trivial values for any 2-recording group) — flagged in the summary JSON via `n_recordings`, but easy to over-read if quoted without that context.
  - Levit's Pathétique ranks 3rd by movement-1 plays but 2nd by the Adagio alone (the viral-clip effect reordering recordings, not just inflating one) — in `concentration.csv`, not yet called out in prose anywhere.
- Uncertainty or ToS notes: none new; no network access, no new data collected.
- Files touched: `analysis/02_describe_bootstrap.py` (new), `analysis/03_concentration.py` (new), `analysis/outputs/step_ratios.csv`, `baseline.json`, `concentration.csv`, `concentration_summary.json`, `recordings_overview.csv` (new, generated), `requirements.txt`, `README.md`, `AI_LOG.md`. Nothing committed to git.

### 2026-12-05 — Claude Code (Sonnet 5) — Moonlight n=2 fix, Phase 2/3 walkthrough

- Used for: walking Anirudh through the Phase 2/3 numbers (baseline, bootstrap CI, tail-check SDs, Gini/HHI, lesser-known cutoff); computing a sonata-by-sonata listen ranking and the Appassionata movement breakdown on request (used only to inform his own famous-list judgment call, not to pre-seed the list myself, per his explicit instruction); adding Levit's Moonlight recording (hand-collected by Anirudh: disc 4, tracks 9-11, 5:13/2:05/6:51, 20,728,567/643,180/892,589 plays) to `data/raw/multi_recordings.csv` and rerunning the pipeline, specifically to fix the n=2 problem in Op. 27 No. 2's concentration metrics (Gini/HHI are mathematically pinned at their n=2 extremes and weren't comparable to the other works' n=8 groups).
- What Anirudh checked (and how): approved not pre-seeding Appassionata onto the famous list; provided the new Levit data by hand from Spotify (same method as every other row).
- What the model got wrong / had to be corrected: none this session; held off guessing Levit's Moonlight disc/track/durations and asked rather than inventing them, after the Phase 1 record of suggesting unfindable recordings.
- Uncertainty or ToS notes: none new; Moonlight now n=3, still small — flagged as a real improvement over n=2 (no longer mathematically pinned), not as "fixed" in any larger statistical sense.
- Files touched: `data/raw/multi_recordings.csv` (+3 rows), `data/collection_log.md`, `data/DATA_DICTIONARY.md`, `README.md`, `data/processed/tracks.{parquet,csv}`, `analysis/outputs/*` (regenerated), `AI_LOG.md`. Nothing committed to git.

### 2026-12-05 — Claude Code (Sonnet 5) — Phase 4 (MusicBrainz famous-movement rule)

- Used for: `analysis/04_famous_rule_musicbrainz.py` — matches each of Barenboim's 102 movements to a MusicBrainz Work entity (one search per sonata, not per movement), then scores each matched movement by how many distinct recordings MusicBrainz links to it alone (not the whole sonata); tests that score against which Barenboim steps actually rise.
- What Anirudh checked (and how): reviewed the reframing proposal for Tempest III and the decision not to add Appassionata, approved both; approved committing.
- What the model got wrong / had to be corrected — this is the important one: **the first version of this script was broken and I nearly reported its output as a real finding.** It filtered MusicBrainz's recording search with a `wid:<work-id>` field, assuming (from general knowledge, not a confirmed test) that this was a valid indexed filter. It silently was not: every query returned an unfiltered, irrelevant result set (~22,500 "recordings" for every movement regardless of sonata, dominated by jungle/rave/pop compilations like "Best of Jungle" and "25 Years of Billy Daniel Bunter"). The script ran to completion with no errors and produced a plausible-looking "47.1% hit/miss accuracy" number. I caught it by actually reading the example compilation titles in the output before reporting it, not from any code-level check — nothing in the script itself would have caught this. Rebuilt using the movement-work's own `recording-rels` data (verified correct by a live manual test — 392 linked recordings for Moonlight III, all real) before rerunning the full script. The corrected run gives 52.9% hit/miss accuracy, a different and legitimate number.
- MusicBrainz's public API (`musicbrainz.org`) returned HTTP 503 "server busy" intermittently all day (confirmed not caused by our request rate — well under 1/sec, and a simple repeated query failed too); the script's retry-with-backoff handled it, costing time but no data loss, thanks to per-request disk caching.
- Uncertainty or ToS notes: public API only, generic non-personal User-Agent, ≤1 request/second (enforced in code), every response cached under `data/raw/musicbrainz_cache/`. 9/102 movements (Sonatas 1, 2, one in 4 — none load-bearing for any claim) didn't match confidently and are flagged, not guessed, in `famous_rule.md`.
- Files touched: `analysis/04_famous_rule_musicbrainz.py` (new, rewritten once), `analysis/outputs/famous_rule.csv`, `famous_rule.md` (new), `data/raw/musicbrainz_cache/*` (new), `README.md`, `AI_LOG.md`.

### 2026-12-05 (later) — Claude Code (Sonnet 5) — Phase 6 (figures)

- Used for: `analysis/06_figures.py` — Fig. 1 (Barenboim's 70 step ratios vs. the Option B baseline band, famous-touching steps colored and labelled), Fig. 3 (direct-share bound, Pathétique and Tempest recordings), Fig. 4 (concentration/HHI, famous movement vs. movement 1 per work). Each as PNG+SVG+JSON+CSV. Loaded the dataviz skill first; picked two categorical color pairs (blue/orange, blue/aqua) and ran `validate_palette.js` on both before using them, rather than eyeballing.
- What Anirudh checked (and how): approved proceeding with Phase 6 in conversation; has not yet reviewed the rendered figures.
- What the model got wrong / had to be corrected — caught by actually looking at the rendered PNGs (the skill's own step 7), not assumed correct because the script ran without errors:
  - First version of Fig. 4 had per-bar rotated text labels sitting at the x-axis that collided with the main group tick labels ("Pathetique" overlapping "movement 1"). Fixed by moving labels above each bar instead of below.
  - Second version still had two adjacent Moonlight bars' labels overlapping each other (both said "famous", similar length strings, bars too close together). Fixed by using a short roman-numeral tag ("mvt I" / "mvt III") instead of verbose text, plus staggering label height within each group — a one-line fix would not have been enough on its own.
  - Fig. 3's row labels had a double-parenthesis typo ("Levit (Pathetique (I -> II))") from wrapping an already-parenthesized string; fixed before it was treated as reviewed.
- Uncertainty or ToS notes: none; purely local computation on already-collected data, no new network or data-collection ethics questions.
- Files touched: `analysis/06_figures.py` (new), `analysis/outputs/figures/*` (new: fig1/fig3/fig4 each as .png/.svg/.json/.csv), `README.md`, `AI_LOG.md`.
