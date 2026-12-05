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
