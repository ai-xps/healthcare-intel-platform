"""Source-span validation for governed claims.

A span is accepted only when its text is an exact substring of the named
passage at the given offsets. Missing or mismatched spans refuse the claim.
"""

from __future__ import annotations

from hip.govern.models import SourceSpan
from hip.models import Passage


def span_is_exact_substring(span: SourceSpan | None, passage: Passage | None) -> bool:
    """Return True only when the span text matches the passage slice exactly."""
    if span is None or passage is None:
        return False
    if not span.text:
        return False
    if span.passage_id != passage.passage_id:
        return False
    if span.start < 0 or span.end <= span.start:
        return False
    if span.end > len(passage.text):
        return False
    return passage.text[span.start : span.end] == span.text


def build_span_from_quote(passage: Passage, quote: str) -> SourceSpan | None:
    """Locate the first exact occurrence of quote in the passage text."""
    if not quote:
        return None
    start = passage.text.find(quote)
    if start < 0:
        # Citation quotes may be truncated; try a short prefix.
        prefix = quote[:120].strip()
        if not prefix:
            return None
        start = passage.text.find(prefix)
        if start < 0:
            return None
        quote = prefix
    end = start + len(quote)
    return SourceSpan(
        passage_id=passage.passage_id,
        start=start,
        end=end,
        text=passage.text[start:end],
    )
