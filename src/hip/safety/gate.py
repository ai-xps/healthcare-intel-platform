from __future__ import annotations

import re

# Demo control: catches explicit clinical-request wording. Not a safety case.
INTENT_PATTERNS = [
    re.compile(r"\bdose\b", re.I),
    re.compile(r"\bunits\b", re.I),
    re.compile(r"\bprescribe\b", re.I),
    re.compile(r"\bdiagnose\b", re.I),
    re.compile(r"\bwhat treatment\b", re.I),
    re.compile(r"\binsulin\b", re.I),
    re.compile(r"\bdiagnos(?:e|is|ing)\b", re.I),
    re.compile(r"\badminister(?:ed)?\b", re.I),
]


def clinical_demo_gate(question: str) -> tuple[bool, str | None]:
    """
    Return (allowed, reason).
    When not allowed, reason is always clinical_boundary.
    """
    for pattern in INTENT_PATTERNS:
        if pattern.search(question):
            return False, "clinical_boundary"
    return True, None
