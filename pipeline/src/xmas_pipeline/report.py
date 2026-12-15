"""Human-readable report. Pure text building."""

from collections.abc import Sequence
from typing import Any

from xmas_pipeline.decisions import YEAR_NOTE_FLAGS, song_key
from xmas_pipeline.store import Songs, State


def escape_cell(text: object) -> str:
    return str(text).replace("|", "\\|").replace("\n", " ")


def flagged_songs(songs: Songs, state: State) -> list[tuple[dict[str, Any], dict[str, Any]]]:
    pairs = []
    for song in songs:
        entry = state.get(song_key(song["artist"], song["title"]))
        if entry and entry.get("needs_check"):
            pairs.append((song, entry))
    return pairs


def year_note_songs(songs: Songs, state: State) -> list[tuple[dict[str, Any], dict[str, Any]]]:
    """Songs with a year note. Claude reconciles these in songs.json; they need no human check."""
    pairs = []
    for song in songs:
        entry = state.get(song_key(song["artist"], song["title"]))
        if entry and any(flag in YEAR_NOTE_FLAGS for flag in entry.get("flags", [])):
            pairs.append((song, entry))
    return pairs


def song_table(pairs: list[tuple[dict[str, Any], dict[str, Any]]]) -> list[str]:
    lines = [
        "| Artist | Title | Year in list | Year in MusicBrainz | Diff | Video | Flags |",
        "| --- | --- | --- | --- | --- | --- | --- |",
    ]
    for song, entry in pairs:
        cells = [
            song["artist"],
            song["title"],
            song["year"],
            entry.get("mb_year") or "-",
            f"{entry['year_diff']:+d}" if entry.get("year_diff") else "-",
            song.get("video_id") or "-",
            ", ".join(entry["flags"]),
        ]
        lines.append("| " + " | ".join(escape_cell(cell) for cell in cells) + " |")
    return lines


def year_gap(entry: dict[str, Any]) -> int:
    diff = entry.get("year_diff")
    return abs(diff) if isinstance(diff, int) else 0


def sort_by_year_gap(
    pairs: list[tuple[dict[str, Any], dict[str, Any]]],
) -> list[tuple[dict[str, Any], dict[str, Any]]]:
    """Year differences of 2 or more first (largest first). The rest keep their order."""
    return sorted(pairs, key=lambda pair: (year_gap(pair[1]) < 2, -year_gap(pair[1])))


def build_report(songs: Songs, state: State, warnings: Sequence[str]) -> str:
    flagged = sort_by_year_gap(flagged_songs(songs, state))
    lines = ["# Song pipeline report", ""]
    lines += ["## Warnings", ""]
    lines += [f"- {warning}" for warning in warnings] if warnings else ["None."]
    lines += ["", "## Summary", ""]
    lines += [f"- Songs: {len(songs)}", f"- Songs that need a check: {len(flagged)}", ""]
    lines += ["## Songs that need a check", ""]
    if not flagged:
        lines.append("No songs need a check.")
    else:
        lines += song_table(flagged)
    notes = sort_by_year_gap(year_note_songs(songs, state))
    lines += ["", "## Year notes (reconciled by Claude in songs.json)", ""]
    lines += song_table(notes) if notes else ["No year notes."]
    return "\n".join(lines) + "\n"
