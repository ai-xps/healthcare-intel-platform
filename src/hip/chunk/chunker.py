from __future__ import annotations

import re

from hip.models import DocumentMeta, Passage

HEADING = re.compile(r"^##\s+(.+)$", re.MULTILINE)


def slugify(text: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return slug or "section"


def split_sections(body: str) -> list[tuple[str, str]]:
    matches = list(HEADING.finditer(body))
    if not matches:
        return [("body", body.strip())]
    sections: list[tuple[str, str]] = []
    preamble = body[: matches[0].start()].strip()
    # Drop a leading H1 line from the preamble; keep document codes and notices.
    preamble = re.sub(r"^#\s+.*$", "", preamble, count=1, flags=re.MULTILINE).strip()
    if preamble:
        sections.append(("Overview", preamble))
    for index, match in enumerate(matches):
        title = match.group(1).strip()
        start = match.end()
        end = matches[index + 1].start() if index + 1 < len(matches) else len(body)
        text = body[start:end].strip()
        if text:
            sections.append((title, text))
    return sections


def pack_words(text: str, target: int, overlap: int) -> list[str]:
    words = text.split()
    if not words:
        return []
    if len(words) <= target:
        return [" ".join(words)]
    chunks: list[str] = []
    step = max(target - overlap, 1)
    start = 0
    while start < len(words):
        end = min(start + target, len(words))
        chunks.append(" ".join(words[start:end]))
        if end >= len(words):
            break
        start += step
    return chunks


def chunk_document(
    meta: DocumentMeta,
    body: str,
    *,
    target_words: int = 160,
    overlap_words: int = 40,
) -> list[Passage]:
    passages: list[Passage] = []
    for section_title, section_text in split_sections(body):
        section_slug = slugify(section_title)
        packed = pack_words(section_text, target_words, overlap_words)
        for ordinal, text in enumerate(packed):
            passage_id = f"{meta.document_id}:{meta.version}:{section_slug}:{ordinal}"
            passages.append(
                Passage(
                    passage_id=passage_id,
                    document_id=meta.document_id,
                    version=meta.version,
                    corpus=meta.corpus,
                    section=section_title,
                    section_slug=section_slug,
                    ordinal=ordinal,
                    text=text,
                    title=meta.title,
                    published_date=meta.published_date,
                    licence=meta.licence,
                    status=meta.status,
                    type=meta.type,
                )
            )
    return passages


def chunk_corpus(
    documents: list[tuple[DocumentMeta, str]],
    *,
    target_words: int = 160,
    overlap_words: int = 40,
) -> list[Passage]:
    passages: list[Passage] = []
    for meta, body in documents:
        passages.extend(
            chunk_document(
                meta,
                body,
                target_words=target_words,
                overlap_words=overlap_words,
            )
        )
    return passages
