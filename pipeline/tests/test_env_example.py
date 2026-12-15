"""A5: pipeline/.env.example lists every variable that the pipeline reads (T103)."""

from __future__ import annotations

import re
from pathlib import Path

PIPELINE = Path(__file__).resolve().parents[1]
EXAMPLE = PIPELINE / ".env.example"
CONFIG = PIPELINE / "src" / "xmas_pipeline" / "config.py"


def test_the_example_lists_every_variable_the_config_reads() -> None:
    read = set(re.findall(r'env\.get\("([A-Z_]+)"', CONFIG.read_text(encoding="utf-8")))
    assert read == {"YOUTUBE_API_KEY", "REGION"}
    lines = EXAMPLE.read_text(encoding="utf-8").splitlines()
    listed = {line.split("=")[0] for line in lines if re.match(r"^[A-Z][A-Z0-9_]*=", line)}
    assert listed == read


def test_every_variable_has_a_comment_and_no_real_key() -> None:
    lines = EXAMPLE.read_text(encoding="utf-8").splitlines()
    for index, line in enumerate(lines):
        if re.match(r"^[A-Z][A-Z0-9_]*=", line):
            assert lines[index - 1].startswith("#"), line
    assert not re.search(r"AIza[0-9A-Za-z_-]{20,}", "\n".join(lines))
    assert next(line for line in lines if line.startswith("YOUTUBE_API_KEY=")) == "YOUTUBE_API_KEY="
