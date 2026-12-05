"""Phase 4: outside-source famous-movement rule, via MusicBrainz.

Reads  data/processed/tracks.parquet (Barenboim's 32-sonata movement titles)
Writes analysis/outputs/famous_rule.csv, analysis/outputs/famous_rule.md
       data/raw/musicbrainz_cache/ (one JSON file per distinct query, plus
       _manifest.jsonl recording what each cached file is)

Method: Beethoven's sonata movements are modelled in MusicBrainz as
individual Work entities, titled "<parent sonata>: <ordinal>. <tempo
marking>" (verified by hand before writing this script). For each of
Barenboim's 102 movements:
  1. Search MusicBrainz works for "Beethoven Piano Sonata No. N Op. X"
     (one search per sonata, not per movement -> 32 requests, not 102).
  2. Within the results, find the work whose title contains the movement's
     roman-numeral marker ("II.", "III.", ...); best MusicBrainz search
     score wins. Below MATCH_SCORE_MIN, or no candidate at all, the
     movement is flagged for manual review rather than guessed.
  3. For a matched movement-work, fetch its recording-rels (the distinct
     recordings MusicBrainz editors have linked to *that movement alone*,
     not the whole sonata). The "fame score" is that count. Originally
     this counted compilation-album appearances instead (closer to SPEC.md's
     literal wording), via a recording search filtered by `wid:<mbid>`; that
     field turned out not to be a real indexed filter on the search
     endpoint, and silently returned an unfiltered, irrelevant result (pop/
     dance compilations, ~22,500 "recordings" for every movement regardless
     of sonata) instead of erroring. Caught by eyeballing the output before
     reporting it, not by anything in the code -- see AI_LOG.md 2026-12-05.
     Recording-rels count is the corrected proxy: still "has this movement
     been issued/performed independently of its sonata", just measured by
     recording activity rather than compilation curation, and fetched in
     the same single request used to find the movement in the first place
     (no extra per-recording lookups, unlike the ~392-recordings-per-
     famous-movement cost the original approach would have had).

This produces the ranked score + a hit/miss test against which Barenboim
steps actually rise -- it does NOT pick a final famous-movement list or
touch Phase 2's baseline. The cutoff is an open decision for Anirudh
(SPEC.md Sec. 11, "famous-movement rule if MusicBrainz is inconclusive");
rerun 02_describe_bootstrap.py by hand with the agreed FAMOUS set once
that decision is made.

Ethics (SPEC.md Sec. 0.2): public API only, generic non-personal
User-Agent, <=1 request/second, every response cached to disk so a rerun
costs no new network calls for anything already fetched.
"""
import hashlib
import json
import time
import urllib.parse
import urllib.request
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
PROCESSED = ROOT / "data" / "processed"
OUT = ROOT / "analysis" / "outputs"
CACHE = ROOT / "data" / "raw" / "musicbrainz_cache"

USER_AGENT = "mds-final-project-research/0.3 (UCLA Music and Data course final project; non-commercial)"
BASE = "https://musicbrainz.org/ws/2"
MIN_INTERVAL_S = 1.1
MATCH_SCORE_MIN = 70
MAX_RETRIES = 6

ROMAN = {1: "I", 2: "II", 3: "III", 4: "IV", 5: "V", 6: "VI"}

_last_call = [0.0]


def _cache_path(endpoint: str, params: dict) -> Path:
    key = json.dumps({"endpoint": endpoint, "params": params}, sort_keys=True)
    h = hashlib.sha256(key.encode()).hexdigest()[:24]
    return CACHE / f"{endpoint.replace('/', '_')}_{h}.json"


def mb_get(endpoint: str, params: dict) -> dict | None:
    """GET a MusicBrainz search endpoint, cached to disk. Returns None if it
    could not be fetched after MAX_RETRIES (caller must handle that case;
    this never silently substitutes a guessed value)."""
    path = _cache_path(endpoint, params)
    if path.exists():
        return json.loads(path.read_text())

    url = f"{BASE}/{endpoint}?{urllib.parse.urlencode(params)}"
    backoff = 2.0
    for attempt in range(1, MAX_RETRIES + 1):
        wait = MIN_INTERVAL_S - (time.monotonic() - _last_call[0])
        if wait > 0:
            time.sleep(wait)
        req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=20) as resp:
                body = resp.read()
            _last_call[0] = time.monotonic()
            data = json.loads(body)
            if "error" in data:
                raise RuntimeError(data["error"])
            CACHE.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps(data))
            with (CACHE / "_manifest.jsonl").open("a") as f:
                f.write(json.dumps({"endpoint": endpoint, "params": params, "cache_file": path.name,
                                     "fetched": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}) + "\n")
            return data
        except Exception as e:
            _last_call[0] = time.monotonic()
            print(f"    [retry {attempt}/{MAX_RETRIES}] {endpoint} {params.get('query','')[:60]!r}: {e}")
            if attempt == MAX_RETRIES:
                return None
            time.sleep(backoff)
            backoff = min(backoff * 2, 60)


def opus_text(work_code: str) -> str:
    """op27no2 -> 'Op. 27 No. 2'; op13 -> 'Op. 13'; op81a -> 'Op. 81a'."""
    import re
    m = re.match(r"^op(\d+)(no(\d+))?([a-z])?$", work_code)
    n, no, letter = m.group(1), m.group(3), m.group(4)
    s = f"Op. {n}{letter or ''}"
    return s + (f" No. {no}" if no else "")


def match_movement_works(sonata_no: int, work_code: str, n_movements: int) -> dict:
    query = f"Beethoven Piano Sonata No. {sonata_no} {opus_text(work_code)}"
    data = mb_get("work", {"query": query, "fmt": "json", "limit": 25})
    if data is None:
        return {m: None for m in range(1, n_movements + 1)}
    best = {}
    for w in data.get("works", []):
        title, score = w.get("title", ""), w.get("score", 0)
        for m in range(1, n_movements + 1):
            marker = f": {ROMAN[m]}."
            if marker in title and (m not in best or score > best[m]["score"]):
                best[m] = {"id": w["id"], "title": title, "score": score}
    return {m: best.get(m) for m in range(1, n_movements + 1)}


def fame_score(work_id: str) -> dict:
    """Count of distinct recordings MusicBrainz links directly to this
    movement-work (not the whole sonata) -- see the module docstring for
    why this replaced a compilation-count approach that turned out broken."""
    data = mb_get(f"work/{work_id}", {"inc": "recording-rels", "fmt": "json"})
    if data is None:
        return dict(status="lookup_failed", fame_score=None, example_recordings=[])
    recs = {}
    for rel in data.get("relations", []) or []:
        rec = rel.get("recording")
        if rec:
            recs[rec["id"]] = rec.get("title", "")
    return dict(status="ok", fame_score=len(recs), example_recordings=sorted(set(recs.values()))[:8])


def main() -> None:
    print("04_famous_rule_musicbrainz")
    df = pd.read_parquet(PROCESSED / "tracks.parquet")
    bar = df[df["pianist"] == "Barenboim"][["sonata_no", "work", "movement", "movement_title", "n_movements"]].drop_duplicates()
    sonatas = bar[["sonata_no", "work", "n_movements"]].drop_duplicates().sort_values("sonata_no")

    rows = []
    for _, s in sonatas.iterrows():
        sonata_no, work, n_mov = int(s["sonata_no"]), s["work"], int(s["n_movements"])
        print(f"  sonata {sonata_no:2d} ({work}): searching works...")
        matches = match_movement_works(sonata_no, work, n_mov)
        for m in range(1, n_mov + 1):
            title = bar[(bar.sonata_no == sonata_no) & (bar.movement == m)]["movement_title"].iloc[0]
            cand = matches.get(m)
            row = dict(sonata_no=sonata_no, work=work, movement=m, movement_title=title,
                       mb_search_score=None, mb_work_id=None, mb_work_title=None,
                       match_status="not_found", fame_score=None, example_recordings="")
            if cand is None:
                rows.append(row)
                continue
            row.update(mb_search_score=cand["score"], mb_work_id=cand["id"], mb_work_title=cand["title"])
            if cand["score"] < MATCH_SCORE_MIN:
                row["match_status"] = "low_confidence"
                rows.append(row)
                continue
            fs = fame_score(cand["id"])
            row["match_status"] = fs["status"]
            row["fame_score"] = fs["fame_score"]
            row["example_recordings"] = "; ".join(fs["example_recordings"])
            rows.append(row)

    result = pd.DataFrame(rows).sort_values(["sonata_no", "movement"])
    OUT.mkdir(parents=True, exist_ok=True)
    result.to_csv(OUT / "famous_rule.csv", index=False)

    flagged = result[(result["match_status"] != "ok")]
    scored = result[result["match_status"] == "ok"].sort_values("fame_score", ascending=False)

    # Hit/miss test against Barenboim's actual step ratios: naive predictor
    # "step rises if the destination movement's fame score exceeds the
    # origin movement's" (parameter-free; missing scores treated as 0).
    steps = pd.read_csv(OUT / "step_ratios.csv")
    bsteps = steps[steps["pianist"] == "Barenboim"].copy()
    fs_map = result.set_index(["work", "movement"])["fame_score"].to_dict()
    bsteps["fame_before"] = bsteps.apply(lambda r: fs_map.get((r["work"], r["movement_before"])) or 0, axis=1)
    bsteps["fame_after"] = bsteps.apply(lambda r: fs_map.get((r["work"], r["movement_after"])) or 0, axis=1)
    bsteps["predicted_rise"] = bsteps["fame_after"] > bsteps["fame_before"]
    bsteps["actual_rise"] = bsteps["ratio"] > 1
    tp = int((bsteps.predicted_rise & bsteps.actual_rise).sum())
    fp = int((bsteps.predicted_rise & ~bsteps.actual_rise).sum())
    fn = int((~bsteps.predicted_rise & bsteps.actual_rise).sum())
    tn = int((~bsteps.predicted_rise & ~bsteps.actual_rise).sum())

    lines = [
        "# Phase 4: MusicBrainz famous-movement rule",
        "",
        f"Generated by `analysis/04_famous_rule_musicbrainz.py` on {time.strftime('%Y-%m-%d')}.",
        f"Query: `Beethoven Piano Sonata No. <N> Op. <X>` per sonata (work search), "
        f"then recording-rels on the matched movement-work (how many distinct recordings MusicBrainz "
        f"links to that movement alone, not the whole sonata -- see the module docstring for why this "
        f"replaced an original compilation-count approach that turned out to be broken).",
        f"Match threshold: MusicBrainz search score >= {MATCH_SCORE_MIN}; everything below, or with no "
        "candidate at all, is flagged for manual review below, never guessed.",
        "",
        "**This script does not pick a final famous-movement list.** That cutoff is an open decision "
        "(SPEC.md Sec. 11, item 3) -- see the ranked table below and decide.",
        "",
        f"## Coverage: {len(scored)}/{len(result)} movements matched with score >= {MATCH_SCORE_MIN}",
        "",
        f"Flagged for manual review ({len(flagged)}):",
        "",
        "| Sonata | Movement | Title | Status | Best search score |",
        "|---|---|---|---|---|",
    ]
    for _, r in flagged.iterrows():
        lines.append(f"| {r.sonata_no} ({r.work}) | {r.movement} | {r.movement_title} | {r.match_status} | "
                     f"{r.mb_search_score if pd.notna(r.mb_search_score) else '-'} |")
    lines += [
        "",
        f"## Fame score, ranked (distinct recordings MusicBrainz links to this movement alone)",
        "",
        "| Rank | Sonata | Movement | Title | Fame score | Example recordings |",
        "|---|---|---|---|---|---|",
    ]
    for i, (_, r) in enumerate(scored.iterrows(), 1):
        examples = r.example_recordings[:150] + ("..." if len(r.example_recordings) > 150 else "")
        lines.append(f"| {i} | {r.sonata_no} ({r.work}) | {r.movement} | {r.movement_title} | {r.fame_score} | {examples} |")
    lines += [
        "",
        "## Hit/miss test against Barenboim's actual step ratios",
        "",
        "Naive, parameter-free predictor: a step is predicted to rise if the destination movement's fame "
        "score exceeds the origin movement's (missing scores treated as 0). Compared against the step "
        "ratios already computed in Phase 2.",
        "",
        f"| | Predicted rise | Predicted fall/flat |",
        f"|---|---|---|",
        f"| **Actually rose** | {tp} (hit) | {fn} (miss) |",
        f"| **Actually fell/flat** | {fp} (miss) | {tn} (hit) |",
        "",
        f"Accuracy: {(tp + tn) / len(bsteps):.1%} ({tp + tn}/{len(bsteps)} steps).",
    ]
    (OUT / "famous_rule.md").write_text("\n".join(lines) + "\n")

    print(f"  {len(scored)}/{len(result)} movements matched (score>={MATCH_SCORE_MIN}); "
          f"{len(flagged)} flagged for review")
    print(f"  hit/miss accuracy: {(tp + tn) / len(bsteps):.1%} ({tp + tn}/{len(bsteps)})  "
          f"[TP={tp} FP={fp} FN={fn} TN={tn}]")
    print(f"  wrote {OUT.relative_to(ROOT)}/famous_rule.csv and famous_rule.md")


if __name__ == "__main__":
    main()
