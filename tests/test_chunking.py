from hip.chunk.chunker import chunk_document, slugify
from hip.config import ROOT
from hip.ingest.loader import load_corpus


def test_slugify():
    assert slugify("When gel is not enough") == "when-gel-is-not-enough"


def test_heading_aware_chunks_have_stable_ids():
    docs = load_corpus(ROOT / "data" / "synthetic")
    meta, body = next(d for d in docs if d[0].document_id == "northmere-hand-hygiene")
    passages = chunk_document(meta, body, target_words=160, overlap_words=40)
    assert passages
    assert all(p.passage_id.startswith("northmere-hand-hygiene:1:") for p in passages)
    sections = {p.section for p in passages}
    assert "When gel is not enough" in sections
    assert "Handing over a ward laptop" in sections
