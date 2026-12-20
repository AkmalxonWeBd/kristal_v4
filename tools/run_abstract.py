#!/usr/bin/env python3
"""Reproduce the abstract, non-Kelvani train/development/test report."""

from __future__ import annotations

import json
import sys
import time
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from kristal.audit import audit, grep_vocabulary
from kristal.io import vocabulary, write_json
from kristal.model import KristalModel, evaluate_events, fit_calibrator
from kristal.types import Example, Fact
from tests.abstract import make_data, make_development

OUTPUT = Path("artifacts")


def dump_jsonl(path: Path, facts: list[Fact], examples: list[Example]) -> None:
    events: list[tuple[int, dict[str, object]]] = []
    for fact in facts:
        events.append(
            (
                fact.ordinal,
                {
                    "type": "fact",
                    "text": list(fact.tokens),
                    "section": fact.section,
                    "id": fact.external_id,
                },
            )
        )
    for example in examples:
        events.append(
            (
                example.ordinal,
                {
                    "type": "qa",
                    "question": list(example.question),
                    "answer": list(example.answer) if example.answerable else None,
                    "section": example.section,
                    "id": example.external_id,
                },
            )
        )
    events.sort(key=lambda item: item[0])
    path.write_text(
        "".join(json.dumps(record, ensure_ascii=False) + "\n" for _, record in events),
        encoding="utf-8",
    )


def compact(report: dict[str, object]) -> dict[str, object]:
    keys = (
        "total",
        "correct",
        "wrong",
        "unknown",
        "correct_rejection",
        "hallucination",
        "answerable_total",
        "rejection_total",
        "accuracy_answered",
        "accuracy_answerable_all",
        "rejection_accuracy",
        "accuracy_all",
        "calibration_samples",
        "calibration",
        "errors",
        "unknowns",
        "rejections",
    )
    return {key: report[key] for key in keys}


def run_variant(alternate: bool) -> tuple[dict[str, object], set[str]]:
    suffix = "reverse" if alternate else "forward"
    facts, examples, test_facts, test_examples = make_data(alternate)
    development_facts, development_examples = make_development(alternate)
    dump_jsonl(OUTPUT / ("abstract_train_%s.jsonl" % suffix), facts, examples)
    dump_jsonl(
        OUTPUT / ("abstract_development_%s.jsonl" % suffix),
        development_facts,
        development_examples,
    )
    dump_jsonl(OUTPUT / ("abstract_test_%s.jsonl" % suffix), test_facts, test_examples)

    started = time.perf_counter()
    model = KristalModel.learn(facts, examples)
    learning_seconds = time.perf_counter() - started
    stream_sequences = [fact.tokens for fact in test_facts]
    stream_sequences += [example.question for example in test_examples]
    stream_sequences += [
        example.answer for example in test_examples if example.answerable
    ]
    stream_report = model.stream.evaluate(stream_sequences)
    development = fit_calibrator(model, development_facts, development_examples)
    final = evaluate_events(model, test_facts, test_examples)
    reasons = Counter((row["status"], row["reason"]) for row in final["rows"])  # type: ignore[index]
    result = {
        "dataset": "abstract_symbols_not_Kelvani",
        "order": suffix,
        "learning_seconds": learning_seconds,
        "train": {"facts": len(facts), "dialogues": len(examples)},
        "development": compact(development),
        "final_test": compact(final),
        "final_rows": final["rows"],
        "reason_counts": [
            {"status": status, "reason": reason, "count": count}
            for (status, reason), count in sorted(reasons.items())
        ],
        "stream_next_unit": stream_report,
        "statistics_after_test_facts": model.statistics(),
        "relations": [
            {
                "signature": relation.signature(),
                "support": relation.support,
                "leave_one_out": [relation.cv_correct, relation.cv_total],
                "constraints": relation.constraints,
            }
            for relation in model.dialogue.relations
        ],
    }
    atoms = vocabulary(facts + development_facts + test_facts, examples + development_examples + test_examples)
    return result, atoms


def main() -> None:
    OUTPUT.mkdir(exist_ok=True)
    forward, forward_atoms = run_variant(False)
    reverse, reverse_atoms = run_variant(True)
    atoms = forward_atoms | reverse_atoms
    package_audit = audit(atoms, "kristal")
    entry_audit = audit(atoms, "oqim.py")
    probe_tokens = set(
        Path("audit/kelvani_tokens.txt").read_text(encoding="utf-8").split()
    )
    probe_hits = sorted(
        set(
            grep_vocabulary(probe_tokens, "kristal")
            + grep_vocabulary(probe_tokens, "oqim.py")
        )
    )
    combined_audit = {
        "supplied_kelvani_probe_hits": probe_hits,
        "language_token_hits": sorted(
            set(package_audit["language_token_hits"] + entry_audit["language_token_hits"])
        ),
        "structural_findings": (
            package_audit["structural_findings"] + entry_audit["structural_findings"]
        ),
        "grep_command": package_audit["grep_command"],
    }
    report = {
        "warning": "These are abstract regression results, not the missing 14 Kelvani questions.",
        "variants": [forward, reverse],
        "audit": combined_audit,
    }
    write_json(OUTPUT / "abstract_report.json", report)
    for variant in (forward, reverse):
        final = variant["final_test"]
        print(variant["order"], {key: final[key] for key in (
            "total", "correct", "wrong", "unknown", "correct_rejection", "hallucination", "accuracy_all"
        )})
    print("supplied_kelvani_probe_hits", len(probe_hits))
    print("audit_language_hits", len(combined_audit["language_token_hits"]))
    print("audit_structural_findings", len(combined_audit["structural_findings"]))


if __name__ == "__main__":
    main()
