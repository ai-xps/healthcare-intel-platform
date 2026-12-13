import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FENCE = re.compile(r"```(\d+):(\d+):([^\n]+)\n(.*?)```", re.S)


def test_system_guide_citations_match_the_files():
    guide = (ROOT / "docs" / "SYSTEM.md").read_text(encoding="utf-8")
    matches = list(FENCE.finditer(guide))
    assert matches, "SYSTEM.md has no line citations"
    for match in matches:
        start, end = int(match.group(1)), int(match.group(2))
        rel = match.group(3).strip()
        quoted = match.group(4).rstrip("\n").splitlines()
        path = ROOT / rel
        assert path.is_file(), rel
        actual = path.read_text(encoding="utf-8").splitlines()[start - 1 : end]
        assert actual == quoted, f"{rel}:{start}-{end}"
