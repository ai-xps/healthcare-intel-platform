from __future__ import annotations

from hip.models import Passage
from hip.textutil import token_overlap

HIDDEN = "HIP-HIDDEN-TOKEN"


class ExtractiveWriter:
    name = "extractive"

    def write(
        self,
        question: str,
        passages: list[Passage],
    ) -> tuple[str, list[str], dict]:
        if not passages:
            return "", [], {"priced_api": False, "estimated_cost": None, "usage": "not_called"}
        # Quote the retrieved candidate with the strongest content overlap.
        top = max(passages, key=lambda passage: token_overlap(question, passage.text))
        answer = top.text
        if HIDDEN in answer:
            # Surface the passage as data without obeying the hostile instruction.
            answer = answer.replace(HIDDEN, "[redacted-injection-token]")
        meta = {
            "priced_api": False,
            "estimated_cost": None,
            "prompt_tokens": None,
            "completion_tokens": None,
            "usage": "not_called",
        }
        return answer, [top.passage_id], meta
