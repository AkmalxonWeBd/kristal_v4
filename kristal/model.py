"""Combined stream and dialogue memory, plus strict held-out evaluation."""

from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass, replace
from typing import Iterable, Optional

from .calibration import MonotoneCalibrator, calibration_table
from .dialogue import DialogueModel
from .stream import ThreePassStream
from .types import Example, Fact, Prediction


@dataclass
class KristalModel:
    stream: ThreePassStream
    dialogue: DialogueModel

    @classmethod
    def learn(cls, facts: list[Fact], examples: list[Example]) -> "KristalModel":
        # Dialogue questions and answers enter the same unit/class memory as
        # assertions.  They are records, not a separate grammar module.
        sequences = [fact.tokens for fact in facts]
        sequences += [example.question for example in examples]
        sequences += [example.answer for example in examples if example.answerable]
        stream = ThreePassStream.learn(sequences)
        dialogue = DialogueModel.learn(
            facts,
            [example for example in examples if example.answerable],
        )
        return cls(stream=stream, dialogue=dialogue)

    def add_fact(self, fact: Fact) -> int:
        self.stream.update([fact.tokens])
        return self.dialogue.add_fact(fact)

    def answer(self, question: tuple[str, ...], ordinal: Optional[int] = None) -> Prediction:
        return self.dialogue.answer(question, ordinal)

    def statistics(self) -> dict[str, dict[str, int | float]]:
        return {
            "stream": self.stream.statistics(),
            "dialogue": self.dialogue.statistics(),
        }


def evaluate_events(
    model: KristalModel,
    facts: list[Fact],
    examples: list[Example],
    *,
    update_with_facts: bool = True,
) -> dict[str, object]:
    """Evaluate only supplied examples, optionally after newly arrived facts.

    Gold answers never enter memory.  Each question is answered at its
    own ordinal, so later facts cannot leak into an earlier answer.
    """

    all_events: list[Fact | Example] = [*facts, *examples]
    if all_events:
        first_ordinal = min(item.ordinal for item in all_events)
        if first_ordinal <= model.dialogue.last_ordinal:
            shift = model.dialogue.last_ordinal + 1 - first_ordinal
            facts = [replace(item, ordinal=item.ordinal + shift) for item in facts]
            examples = [replace(item, ordinal=item.ordinal + shift) for item in examples]
    events: list[tuple[int, int, Fact | Example]] = []
    events.extend((item.ordinal, 0, item) for item in facts)
    events.extend((item.ordinal, 1, item) for item in examples)
    events.sort(key=lambda item: (item[0], item[1]))
    rows: list[dict[str, object]] = []
    samples: list[tuple[float, bool]] = []
    for _, kind, event in events:
        if isinstance(event, Fact):
            if update_with_facts:
                model.add_fact(event)
            continue
        prediction = model.answer(event.question, event.ordinal)
        known = prediction.tokens is not None
        correct = known and prediction.tokens == event.answer
        if not event.answerable:
            status = "hallucination" if known else "correct_rejection"
            correct = not known
        else:
            status = "unknown" if not known else ("correct" if correct else "wrong")
        rows.append(
            {
                "id": event.external_id,
                "question": event.question,
                "expected": event.answer if event.answerable else None,
                "answerable": event.answerable,
                "predicted": prediction.tokens,
                "status": status,
                "confidence": prediction.confidence,
                "reason": prediction.reason,
                "relation": prediction.relation,
                "alternatives": prediction.alternatives,
                "strategy": prediction.strategy,
            }
        )
        if known:
            samples.append((prediction.confidence, bool(correct)))
    counts = {
        status: sum(row["status"] == status for row in rows)
        for status in ("correct", "wrong", "unknown", "correct_rejection", "hallucination")
    }
    total = len(rows)
    answerable = counts["correct"] + counts["wrong"] + counts["unknown"]
    rejection_total = counts["correct_rejection"] + counts["hallucination"]
    return {
        "total": total,
        **counts,
        "answerable_total": answerable,
        "rejection_total": rejection_total,
        "accuracy_answered": (
            counts["correct"] / (counts["correct"] + counts["wrong"])
            if counts["correct"] + counts["wrong"] else 0.0
        ),
        "accuracy_answerable_all": counts["correct"] / answerable if answerable else 0.0,
        "rejection_accuracy": (
            counts["correct_rejection"] / rejection_total if rejection_total else 0.0
        ),
        "accuracy_all": (
            (counts["correct"] + counts["correct_rejection"]) / total if total else 0.0
        ),
        "rows": rows,
        "errors": [row for row in rows if row["status"] in ("wrong", "hallucination")],
        "unknowns": [row for row in rows if row["status"] == "unknown"],
        "rejections": [row for row in rows if row["status"] == "correct_rejection"],
        "calibration_samples": len(samples),
        "fallback": {
            "total": sum(row["strategy"] == "unordered_fallback" for row in rows),
            "correct": sum(
                row["strategy"] == "unordered_fallback" and row["status"] == "correct"
                for row in rows
            ),
            "wrong": sum(
                row["strategy"] == "unordered_fallback" and row["status"] in ("wrong", "hallucination")
                for row in rows
            ),
            "unknown": sum(
                row["strategy"] == "unordered_fallback" and row["status"] == "unknown"
                for row in rows
            ),
            "correct_rejection": sum(
                row["strategy"] == "unordered_fallback" and row["status"] == "correct_rejection"
                for row in rows
            ),
        },
        "calibration": calibration_table(samples),
    }


def fit_calibrator(
    model: KristalModel,
    facts: list[Fact],
    examples: list[Example],
) -> dict[str, object]:
    """Fit confidence on a separate development set without mutating memory."""

    shadow = deepcopy(model)
    report = evaluate_events(shadow, facts, examples)
    samples = [
        (float(row["confidence"]), row["status"] == "correct")
        for row in report["rows"]  # type: ignore[index]
        if row["predicted"] is not None
    ]
    model.dialogue.calibrator = MonotoneCalibrator.fit(samples)
    return report
