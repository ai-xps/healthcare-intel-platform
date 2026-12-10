from hip.tracing.otel import assert_no_question_in_attributes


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
