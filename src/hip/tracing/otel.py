from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager

from opentelemetry import trace
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import ConsoleSpanExporter, SimpleSpanProcessor

_ALLOWED = {
    "request_id",
    "corpus",
    "outcome",
    "passage_ids",
    "retrieve_ms",
    "generate_ms",
    "abstain_reason",
    "generator",
    "graph_path_count",
}

_configured = False


def configure_tracing(*, enable_console: bool = True) -> None:
    global _configured
    if _configured:
        return
    provider = TracerProvider(resource=Resource.create({"service.name": "hip"}))
    if enable_console:
        provider.add_span_processor(SimpleSpanProcessor(ConsoleSpanExporter()))
    trace.set_tracer_provider(provider)
    _configured = True


def get_tracer():
    return trace.get_tracer("hip")


@contextmanager
def span(name: str, attributes: dict | None = None) -> Iterator:
    tracer = get_tracer()
    with tracer.start_as_current_span(name) as current:
        for key, value in (attributes or {}).items():
            if key not in _ALLOWED:
                continue
            if isinstance(value, str | int | float | bool):
                current.set_attribute(key, value)
            elif isinstance(value, list):
                current.set_attribute(key, ",".join(map(str, value)))
        yield current


def set_span_attribute(current, key: str, value: str | int | float | bool) -> None:
    """Record one allow-listed attribute. Keys outside the list are dropped."""
    if current is None or key not in _ALLOWED:
        return
    if isinstance(value, str | int | float | bool):
        current.set_attribute(key, value)


def assert_no_question_in_attributes(attributes: dict, question: str) -> None:
    blob = " ".join(f"{k}={v}" for k, v in attributes.items())
    if question and question in blob:
        raise AssertionError("Question text leaked into span attributes")
