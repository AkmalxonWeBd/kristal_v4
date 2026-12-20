#!/usr/bin/env python3
"""Command line entry point for Kristal-oqim (standard library, CPU only)."""

from __future__ import annotations

import argparse
import json
import pickle
from pathlib import Path

from kristal.audit import audit
from kristal.io import read_jsonl, tokenize, vocabulary, write_json
from kristal.model import KristalModel, evaluate_events, fit_calibrator


def save(model: KristalModel, path: str) -> None:
    with Path(path).open("wb") as target:
        pickle.dump(model, target, protocol=pickle.HIGHEST_PROTOCOL)


def load(path: str) -> KristalModel:
    # Like other pickle tools, this loader is only for trusted local models.
    with Path(path).open("rb") as source:
        value = pickle.load(source)
    if not isinstance(value, KristalModel):
        raise TypeError("file does not contain a KristalModel")
    return value


def emit(value: object) -> None:
    print(json.dumps(value, ensure_ascii=False, indent=2, default=list))


def relation_report(model: KristalModel) -> list[dict[str, object]]:
    return [
        {
            "relation": relation.signature(),
            "support": relation.support,
            "leave_one_out_correct": relation.cv_correct,
            "leave_one_out_total": relation.cv_total,
            "uncalibrated_confidence": relation.confidence,
            "selector_ambiguous": relation.selector_ambiguous,
        }
        for relation in model.dialogue.relations
    ]


def main() -> None:
    parser = argparse.ArgumentParser(prog="oqim")
    commands = parser.add_subparsers(dest="command", required=True)

    learn = commands.add_parser("learn")
    learn.add_argument("--data", required=True)
    learn.add_argument("--model", required=True)
    learn.add_argument("--report", required=True)

    evaluate = commands.add_parser("evaluate")
    evaluate.add_argument("--model", required=True)
    evaluate.add_argument("--data", required=True)
    evaluate.add_argument("--report", required=True)

    calibrate = commands.add_parser("calibrate")
    calibrate.add_argument("--model", required=True)
    calibrate.add_argument("--data", required=True)
    calibrate.add_argument("--report", required=True)

    update = commands.add_parser("update")
    update.add_argument("--model", required=True)
    update.add_argument("--data", required=True)
    update.add_argument("--report", required=True)

    ask = commands.add_parser("ask")
    ask.add_argument("--model", required=True)
    ask.add_argument("--question", required=True)
    ask.add_argument("--ordinal", type=int)
    ask.add_argument("--unknown-label", default="∅")

    stream_eval = commands.add_parser("stream-eval")
    stream_eval.add_argument("--model", required=True)
    stream_eval.add_argument("--data", required=True)
    stream_eval.add_argument("--report", required=True)

    check = commands.add_parser("audit")
    check.add_argument("--data", required=True)
    check.add_argument("--root", default="kristal")
    check.add_argument("--report", required=True)

    arguments = parser.parse_args()

    if arguments.command == "learn":
        facts, examples = read_jsonl(arguments.data)
        model = KristalModel.learn(facts, examples)
        save(model, arguments.model)
        report = {
            "status": "induction_complete_not_test_evaluation",
            "input_facts": len(facts),
            "input_dialogues": len(examples),
            "statistics": model.statistics(),
            "relations": relation_report(model),
        }
        write_json(arguments.report, report)
        emit(report)
        return

    if arguments.command == "evaluate":
        model = load(arguments.model)
        facts, examples = read_jsonl(arguments.data)
        report = evaluate_events(model, facts, examples)
        report["evaluation_set"] = arguments.data
        write_json(arguments.report, report)
        emit(report)
        return

    if arguments.command == "calibrate":
        model = load(arguments.model)
        facts, examples = read_jsonl(arguments.data)
        before = fit_calibrator(model, facts, examples)
        save(model, arguments.model)
        report = {
            "development_set": arguments.data,
            "before": before["calibration"],
            "samples": before["total"],
        }
        write_json(arguments.report, report)
        emit(report)
        return

    if arguments.command == "update":
        model = load(arguments.model)
        facts, examples = read_jsonl(arguments.data)
        if examples:
            raise ValueError("update accepts new facts only; use evaluate for questions")
        base = model.dialogue.last_ordinal
        changed = 0
        for offset, fact in enumerate(facts, start=base + 1):
            changed += model.add_fact(
                type(fact)(
                    tokens=fact.tokens,
                    ordinal=offset,
                    section=fact.section,
                    external_id=fact.external_id,
                )
            )
        save(model, arguments.model)
        report = {"new_facts": len(facts), "active_cell_updates": changed, "statistics": model.statistics()}
        write_json(arguments.report, report)
        emit(report)
        return

    if arguments.command == "ask":
        model = load(arguments.model)
        prediction = model.answer(tokenize(arguments.question), arguments.ordinal)
        emit(
            {
                "answer": " ".join(prediction.tokens) if prediction.tokens is not None else arguments.unknown_label,
                "known": prediction.known,
                "confidence": prediction.confidence,
                "reason": prediction.reason,
                "relation": prediction.relation,
            }
        )
        return

    if arguments.command == "stream-eval":
        model = load(arguments.model)
        facts, examples = read_jsonl(arguments.data)
        sequences = [fact.tokens for fact in facts]
        sequences += [example.question for example in examples]
        sequences += [example.answer for example in examples]
        report = model.stream.evaluate(sequences)
        write_json(arguments.report, report)
        emit(report)
        return

    if arguments.command == "audit":
        facts, examples = read_jsonl(arguments.data)
        report = audit(vocabulary(facts, examples), arguments.root)
        write_json(arguments.report, report)
        emit(report)
        return


if __name__ == "__main__":
    main()
