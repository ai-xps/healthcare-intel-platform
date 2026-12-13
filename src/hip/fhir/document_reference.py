from __future__ import annotations

from hip.models import Passage

# FHIR DocumentReference status values this mapper will copy through.
# Any other corpus status becomes "current" rather than an invented code.
_DOCUMENT_STATUS = {"current", "superseded", "entered-in-error"}


def document_references_from_passages(passages: list[Passage]) -> list[dict]:
    """One DocumentReference per fictional document.

    The attachment URL is a passage urn. The passage text stays in the index.
    There is no subject, Patient, or Observation: this corpus is not a record
    of a person. ask does not return these resources.
    """
    grouped: dict[str, list[Passage]] = {}
    for passage in passages:
        grouped.setdefault(passage.document_id, []).append(passage)

    resources: list[dict] = []
    for document_id, group in grouped.items():
        first = group[0]
        status = first.status if first.status in _DOCUMENT_STATUS else "current"
        resources.append(
            {
                "resourceType": "DocumentReference",
                "id": document_id,
                "status": status,
                "type": {"text": first.type},
                "date": first.published_date,
                "description": first.title,
                "identifier": [
                    {"system": "urn:hip:document", "value": document_id},
                    {"system": "urn:hip:document-version", "value": first.version},
                ],
                "content": [
                    {
                        "attachment": {
                            "contentType": "text/plain",
                            "title": passage.section,
                            "url": f"urn:hip:passage:{passage.passage_id}",
                        }
                    }
                    for passage in group
                ],
            }
        )
    return resources
