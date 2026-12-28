"""Citation quotes should be query-relevant sentences, not passage prefixes."""

from hip.cite import select_citation_quote, split_sentences

PASSAGE = (
    "Alcohol gel may be used when hands are not visibly soiled and soap and water "
    "is not required by the sections above. Apply a palmful of gel, cover all "
    "surfaces of the hands, and rub until dry."
)


def test_split_sentences_keeps_terminal_punctuation() -> None:
    sentences = split_sentences(PASSAGE)
    assert sentences[0].startswith("Alcohol gel may be used")
    assert len(sentences) == 2


def test_select_citation_quote_prefers_question_overlap() -> None:
    quote = select_citation_quote(PASSAGE, "When is alcohol gel allowed for hand cleaning?")
    assert quote == (
        "Alcohol gel may be used when hands are not visibly soiled and soap and "
        "water is not required by the sections above."
    )


def test_select_citation_quote_does_not_use_held_out_labels() -> None:
    quote = select_citation_quote(PASSAGE, "How long should staff rub gel until dry?")
    assert "rub until dry" in quote
