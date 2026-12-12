from hip.tracing.otel import _ALLOWED, assert_no_question_in_attributes, configure_tracing, span


def test_span_attributes_reject_question_leak():
    question = "When must ward staff use soap and water rather than gel?"
    attrs = {"request_id": "abc", "corpus": "healthcare_guidance", "passage_ids": "p1"}
    assert_no_question_in_attributes(attrs, question)
    try:
        assert_no_question_in_attributes({"note": question}, question)
        raised = False
    except AssertionError:
        raised = True
    assert raised


def test_span_drops_question_and_keeps_graph_path_count():
    question = "When must ward staff use soap and water rather than gel?"
    assert "question" not in _ALLOWED
    assert "graph_path_count" in _ALLOWED
    configure_tracing(enable_console=False)
    with span(
        "hip.test",
        {"question": question, "graph_path_count": 1, "corpus": "healthcare_guidance"},
    ) as current:
        attrs = dict(getattr(current, "attributes", None) or {})
    assert "question" not in attrs
    assert attrs.get("graph_path_count") == 1
    assert_no_question_in_attributes(attrs, question)
