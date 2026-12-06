# Data dictionary

## Sources

| File | What | Collected |
|---|---|---|
| `raw/barenboim_1984_all32.csv` | All 32 sonatas, every movement, Daniel Barenboim, *Beethoven: The Piano Sonatas* (DG, 1984). 102 tracks, 9 discs. | 2026-12-04, Spotify desktop app, album page Plays column, by hand |
| `raw/multi_recordings.csv` | Every movement of several recordings of Op. 13, Op. 2 No. 3, Op. 31 No. 2, plus Greco's Op. 27 No. 2 | 2026-12-04, same method |
| `collection_log.md` | Search terms, inclusion/exclusion decisions per work | — |

Raw files are never edited. Corrections, if any, are listed in `raw/CORRECTIONS.md`.

No Spotify data was collected by automation. Screenshots of every page used are kept privately (not published) as evidence.

## `processed/tracks.parquet` / `tracks.csv`

Built by `analysis/01_clean.py`. One row per movement of one recording. 182 rows, 57 recordings (Levit's, Schiff's, Brendel's and Lewis's Moonlight added 2026-12-05 to fix Phase 3's n=2 problem for Op. 27 No. 2; now n=6: Barenboim, Brendel, Greco, Levit, Lewis, Schiff. Korevaar not on Spotify; Lewis substituted).

| Column | Type | Meaning |
|---|---|---|
| `recording_id` | str | `{work}_{pianist}`, e.g. `op13_levit`. Unique per recording (each pianist has at most one recording per work in this sample). |
| `work` | str | Opus code: `op{N}` or `op{N}no{M}` (e.g. `op13`, `op31no2`, `op81a`) |
| `sonata_no` | int | Sonata number 1–32 |
| `pianist` | str | Surname |
| `album` | str | Album title as shown on Spotify (Barenboim standardized to `Beethoven: The Piano Sonatas`) |
| `album_year` | int | Year shown on the album page |
| `label` | str | Label as named on the ℗ line (or cover; see `label_source`) |
| `label_type` | str | `major` if a Universal/Sony/Warner imprint (DG, Decca, Philips, Sony Classical, Columbia, RCA, EMI, Erato, Warner), else `independent` |
| `label_source` | str | Where the label was read from |
| `label_note` | str | Caveats. Hyperion: coded `independent` by the as-named rule; acquired by Universal in 2023 (our understanding, not independently verified) |
| `disc` | Int64 | Disc number; missing for the Brendel 2010 box (not visible on the page) |
| `track` | int | Track number within the disc |
| `movement` | int | Movement number, 1..`n_movements` |
| `n_movements` | int | Number of tracks for this sonata in this recording |
| `movement_title` | str | From the Barenboim file; reused for other recordings of the same work |
| `duration_s` | int | Track length in seconds (from `m:ss`) |
| `plays` | float | Spotify lifetime play count; **NaN if censored** |
| `censored` | bool | True when the Plays cell was blank. Spotify shows no count under 1,000, so the true value is 0–999. Never treat as 0, never drop. |
| `upper_bound` | float | 999 if censored, else `plays` |
| `excluded` | bool | Do not use in analysis (rows kept for documentation) |
| `excluded_reason` | str | Why |
| `live` | bool | Live recording (Schiff ECM volumes) |
| `is_album_opener` | boolean | Disc 1 track 1. Missing where disc is unknown |
| `is_disc_opener` | bool | Track 1 of any disc |
| `date_checked` | str | ISO date the count was read |
| `notes` | str | Collection notes from the raw file |
| `source_file` | str | Raw file the row came from |

## Processing decisions (01_clean.py)

1. **Barenboim duplicates.** Barenboim's Op. 13, Op. 2 No. 3 and Op. 31 No. 2 appear in both raw files (10 rows). The script asserts they agree on disc, track, duration and plays, then keeps the 32-sonata rows.
2. **Exclusion is per recording.** Jandó (Naxos 1988) Op. 13 tracks 1–2 are flagged `EXCLUDED` in the raw notes (track 1 is labelled "I. Grave" but plays the Adagio; both show 7,180,117 plays). Track 3 is not flagged in the raw file, but the whole recording is excluded because its step ratios are meaningless.
3. **Censoring.** `<1000` becomes `plays = NaN`, `censored = True`, `upper_bound = 999`. Any visible count below 1,000 raises an error (Spotify never displays one).
4. **Opener flags.** The album-start effect (e.g. Barenboim No. 1 I = 3.06M as track 1 of the box) is captured by `is_album_opener` / `is_disc_opener`.

## Checks run on every build

- Every recording has movements 1..n, in order, on consecutive tracks of one disc.
- No duplicate (recording, movement); no album position used twice.
- Durations parse; plays are non-negative integers ≥ 1,000 when visible.
- `label_type` ∈ {major, independent}; one label/album/year per recording.
- Barenboim step ratios recomputed from plays match the raw file's `step_ratio` column (all 70, to 3 d.p.).

## Transcription spot-check (2026-12-04)

Compared against the private screenshots by Claude Code (8 album-page screenshots drawn at random with a fixed seed, plus the two remaining Barenboim pages because they hold the Op. 13 and Op. 31 No. 2 rows):

- **All 102 Barenboim rows**, plus Korevaar Op. 13 (3), Gould Op. 2 No. 3 (4), Schiff Op. 31 No. 2 (3): **112 of 170 rows**, plays and durations.
- **0 discrepancies.**
- Not yet checked against screenshots: Levit, Brendel, Greco, Hewitt, Lewis, Jumppanen, Papadopoulos, Jandó, Schiff Op. 13, Gould Op. 13 / Op. 31 No. 2, Greco Op. 27 No. 2.

**Platform metadata finding:** Spotify's titles for Barenboim's **No. 6 (Op. 10 No. 2)** repeat No. 5's tempo markings ("I. Allegro molto e con brio / II. Adagio molto / III. Finale. Prestissimo"). The raw CSV uses the correct Op. 10 No. 2 titles (Allegro / Allegretto / Presto); plays and durations match the screenshot. This is a second metadata error alongside Jandó, but one that doesn't affect counts.
