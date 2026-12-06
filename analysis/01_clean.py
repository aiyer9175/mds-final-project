"""Phase 1: merge the two hand-collected CSVs into one tidy long table.

Reads  data/raw/barenboim_1984_all32.csv, data/raw/multi_recordings.csv
Writes data/processed/tracks.parquet, data/processed/tracks.csv

One row per (recording, movement). A recording is (work, pianist, album).
Raw files are never modified; every decision made here is listed in
data/DATA_DICTIONARY.md.
"""
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
OUT = ROOT / "data" / "processed"

CENSOR_TOKEN = "<1000"
CENSOR_UPPER = 999

# Sonata number -> opus code used as `work` (op{N} or op{N}no{M}).
OPUS = {
    1: "op2no1", 2: "op2no2", 3: "op2no3", 4: "op7", 5: "op10no1", 6: "op10no2",
    7: "op10no3", 8: "op13", 9: "op14no1", 10: "op14no2", 11: "op22", 12: "op26",
    13: "op27no1", 14: "op27no2", 15: "op28", 16: "op31no1", 17: "op31no2",
    18: "op31no3", 19: "op49no1", 20: "op49no2", 21: "op53", 22: "op54", 23: "op57",
    24: "op78", 25: "op79", 26: "op81a", 27: "op90", 28: "op101", 29: "op106",
    30: "op109", 31: "op110", 32: "op111",
}
SONATA_NO = {v: k for k, v in OPUS.items()}

BARENBOIM_ALBUM = "Beethoven: The Piano Sonatas"
HYPERION_NOTE = ("coded independent by the as-named (P)-line rule; "
                 "Universal acquired Hyperion in 2023 (not independently verified)")

COLUMNS = [
    "recording_id", "work", "sonata_no", "pianist", "album", "album_year",
    "label", "label_type", "label_source", "label_note",
    "disc", "track", "movement", "n_movements", "movement_title",
    "duration_s", "plays", "censored", "upper_bound",
    "excluded", "excluded_reason", "live",
    "is_album_opener", "is_disc_opener",
    "date_checked", "notes", "source_file",
]


def duration_to_seconds(s: str) -> int:
    parts = [int(p) for p in str(s).strip().split(":")]
    if len(parts) not in (2, 3) or any(p < 0 for p in parts) or parts[-1] >= 60:
        raise ValueError(f"bad duration: {s!r}")
    secs = 0
    for p in parts:
        secs = secs * 60 + p
    return secs


def parse_plays(s) -> tuple[float, bool]:
    s = str(s).strip().replace(",", "")
    if s == CENSOR_TOKEN:
        return np.nan, True
    if not s.isdigit():
        raise ValueError(f"bad plays value: {s!r}")
    n = int(s)
    # Spotify shows no number below 1,000, so any visible count must be >= 1000.
    if n < 1000:
        raise ValueError(f"visible play count below 1000: {s!r}")
    return float(n), False


def load_barenboim() -> pd.DataFrame:
    path = RAW / "barenboim_1984_all32.csv"
    raw = pd.read_csv(path, dtype=str, keep_default_na=False)
    df = pd.DataFrame({
        "work": raw["sonata"].astype(int).map(OPUS),
        "pianist": "Barenboim",
        "album": BARENBOIM_ALBUM,
        "album_year": 1984,
        "label": "Deutsche Grammophon",
        "label_type": "major",
        "label_source": "cover/user-confirmed (as in multi_recordings.csv)",
        "disc": raw["disc"],
        "track": raw["track"].astype(int),
        "movement": raw["movement"].astype(int),
        "movement_title": raw["movement_title"],
        "duration": raw["duration"],
        "plays_raw": raw["plays"],
        "date_checked": raw["date_checked"],
        "notes": "",
        "source_file": path.name,
        "step_ratio_sheet": pd.to_numeric(raw["step_ratio"].replace("", np.nan)),
    })
    return df


def load_multi() -> pd.DataFrame:
    path = RAW / "multi_recordings.csv"
    raw = pd.read_csv(path, dtype=str, keep_default_na=False)
    df = raw.rename(columns={"duration": "duration", "plays": "plays_raw"}).copy()
    # "?" (Brendel 2010 disc, Schiff Vol. IV year) -> missing.
    df["album_year"] = pd.to_numeric(df["album_year"].replace("?", np.nan)).astype("Int64")
    df["track"] = df["track"].astype(int)
    df["movement"] = df["movement"].astype(int)
    df["movement_title"] = ""
    df["source_file"] = path.name
    df["step_ratio_sheet"] = np.nan
    return df


def merge_sources(bar: pd.DataFrame, multi: pd.DataFrame) -> pd.DataFrame:
    """Barenboim appears in both files for op13, op2no3, op31no2. Keep the
    32-sonata rows; assert the duplicates agree on position, duration and plays."""
    key = ["work", "pianist", "movement"]
    dup = multi.merge(bar, on=key, suffixes=("_m", "_b"))
    for col in ["disc", "track", "duration", "plays_raw"]:
        bad = dup[dup[f"{col}_m"].astype(str) != dup[f"{col}_b"].astype(str)]
        assert bad.empty, f"Barenboim duplicate rows disagree on {col}:\n{bad[key]}"
    multi = multi[~multi.set_index(key).index.isin(dup.set_index(key).index)]
    print(f"  dropped {len(dup)} duplicate Barenboim rows from multi_recordings.csv "
          f"(identical to 32-sonata file)")
    return pd.concat([bar, multi], ignore_index=True)


def tidy(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["sonata_no"] = df["work"].map(SONATA_NO)
    assert df["sonata_no"].notna().all(), f"unknown work codes: {df.loc[df.sonata_no.isna(), 'work'].unique()}"
    df["recording_id"] = df["work"] + "_" + df["pianist"].str.lower()

    df["duration_s"] = df["duration"].map(duration_to_seconds)
    parsed = df["plays_raw"].map(parse_plays)
    df["plays"] = parsed.str[0]
    df["censored"] = parsed.str[1]
    df["upper_bound"] = np.where(df["censored"], CENSOR_UPPER, df["plays"])

    # Disc: "?" (Brendel 2010 box) -> missing.
    df["disc"] = pd.to_numeric(df["disc"].replace("?", np.nan)).astype("Int64")
    df["is_disc_opener"] = df["track"] == 1
    df["is_album_opener"] = (df["is_disc_opener"] & (df["disc"] == 1)).astype("boolean")
    df.loc[df["disc"].isna(), "is_album_opener"] = pd.NA

    # Exclusion is per recording: if any track of a recording is EXCLUDED,
    # the whole recording is excluded (Jando op13: track 3 is not flagged in
    # the raw notes, but step ratios for the recording are meaningless).
    flagged = df["notes"].str.contains("EXCLUDED", na=False)
    bad_recs = set(df.loc[flagged, "recording_id"])
    df["excluded"] = df["recording_id"].isin(bad_recs)
    df["excluded_reason"] = ""
    df.loc[flagged, "excluded_reason"] = "flagged EXCLUDED in raw notes"
    df.loc[df["excluded"] & ~flagged, "excluded_reason"] = "other track of this recording flagged EXCLUDED"

    df["live"] = df["notes"].str.contains(r"\blive\b", case=False) | df["album"].str.contains("(Live)", regex=False)
    df["label_note"] = np.where(df["label"].str.contains("Hyperion"), HYPERION_NOTE, "")

    df["n_movements"] = df.groupby("recording_id")["movement"].transform("count")

    # Movement titles exist only in the Barenboim file; reuse them for other
    # recordings of the same work (same movement numbering).
    titles = df.loc[df["pianist"] == "Barenboim"].set_index(["work", "movement"])["movement_title"]
    missing = df["movement_title"] == ""
    df.loc[missing, "movement_title"] = [titles.get((w, m), "") for w, m in df.loc[missing, ["work", "movement"]].itertuples(index=False)]

    return df.sort_values(["sonata_no", "pianist", "movement"]).reset_index(drop=True)


def validate(df: pd.DataFrame) -> None:
    # No duplicate tracks (same album position used twice), no duplicate movements.
    assert not df.duplicated(["recording_id", "movement"]).any(), "duplicate (recording, movement)"
    pos = df.dropna(subset=["disc"])
    assert not pos.duplicated(["album", "pianist", "disc", "track"]).any(), "duplicate album track"

    for rid, g in df.groupby("recording_id"):
        g = g.sort_values("movement")
        n = len(g)
        assert list(g["movement"]) == list(range(1, n + 1)), f"{rid}: movements not 1..{n}"
        assert n >= 2, f"{rid}: fewer than 2 movements"
        # Consecutive tracks on one disc, in movement order.
        assert g["disc"].nunique(dropna=False) == 1, f"{rid}: spans discs"
        t = list(g["track"])
        assert t == list(range(t[0], t[0] + n)), f"{rid}: tracks not consecutive: {t}"
        assert g[["pianist", "album", "label", "label_type", "album_year"]].nunique().max() == 1, f"{rid}: inconsistent metadata"

    assert (df["duration_s"] > 0).all()
    ok = df["plays"].dropna()
    assert (ok >= 0).all() and (ok == ok.round()).all(), "plays must be non-negative integers"
    assert df["censored"].eq(df["plays"].isna()).all()
    assert set(df["label_type"]) <= {"major", "independent"}

    # Transcription check: recomputed Barenboim step ratios vs. the sheet's column.
    b = df[df["source_file"] == "barenboim_1984_all32.csv"].sort_values(["sonata_no", "movement"])
    ratio = b["plays"] / b.groupby("sonata_no")["plays"].shift()
    diff = (ratio - b["step_ratio_sheet"]).abs()
    mask = diff > 0.0015
    assert not mask.any(), ("step_ratio column disagrees with plays:\n"
                            f"{b.loc[mask, ['work', 'movement', 'step_ratio_sheet']].assign(recomputed=ratio[mask])}")
    assert ratio.notna().sum() == b["step_ratio_sheet"].notna().sum()


def report(df: pd.DataFrame) -> None:
    rec = df.groupby("recording_id").agg(
        work=("work", "first"), pianist=("pianist", "first"), n=("movement", "count"),
        censored=("censored", "sum"), excluded=("excluded", "first"),
        disc_opener=("is_disc_opener", "first"), album_opener=("is_album_opener", "first"),
    )
    print(f"  {len(df)} rows, {len(rec)} recordings "
          f"({(df.pianist == 'Barenboim').sum()} Barenboim rows across {df.loc[df.pianist == 'Barenboim', 'work'].nunique()} sonatas)")
    bar_steps = (df.pianist == "Barenboim").sum() - df.loc[df.pianist == "Barenboim", "work"].nunique()
    print(f"  Barenboim movement-to-movement steps: {bar_steps}")
    print(f"  censored rows: {int(df.censored.sum())}; excluded recordings: "
          f"{sorted(rec.index[rec.excluded])}")
    multi = rec[rec.work.isin(["op13", "op2no3", "op31no2", "op27no2"])]
    print("  multi-recording works:")
    for w, g in multi.groupby("work"):
        print(f"    {w:8s} {', '.join(g.pianist)}")
    if df["label_note"].ne("").any():
        print(f"  label flag: {sorted(df.loc[df.label_note.ne(''), 'label'].unique())} -> {HYPERION_NOTE}")


def main() -> None:
    print("01_clean")
    df = tidy(merge_sources(load_barenboim(), load_multi()))
    validate(df)
    df = df[COLUMNS]
    OUT.mkdir(parents=True, exist_ok=True)
    df.to_parquet(OUT / "tracks.parquet", index=False)
    df.to_csv(OUT / "tracks.csv", index=False)
    report(df)
    print(f"  wrote {OUT.relative_to(ROOT)}/tracks.parquet and tracks.csv")


if __name__ == "__main__":
    main()
