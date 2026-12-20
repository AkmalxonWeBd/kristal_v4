#!/usr/bin/env python3
"""Create a new post-regression test and key; never trains or evaluates."""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def main() -> None:
    records: list[dict[str, object]] = []
    serial = 0

    def fact(text: list[str], correction: bool = False) -> None:
        nonlocal serial
        serial += 1
        records.append({"type": "fact", "id": "zf3%03d" % serial, "section": "ark tuzatish" if correction else "ark fresh3", "text": text})

    def qa(identifier: str, question: list[str], answer: list[str] | None, new_form: bool = False) -> None:
        records.append({"type": "qa", "id": identifier, "question": question, "answer": answer, "new_form": new_form})

    fact(["riga", "emra", "mora", "nai"])
    fact(["riga", "mip", "gol", "sana", "nai"])
    fact(["riga", "ol-mip", "sana", "nai"])
    fact(["riga", "naru", "moranne", "nai"])
    fact(["riga", "mip", "iv", "sananne", "nai"])
    fact(["riga", "azba", "mora", "khi", "nai"])
    fact(["meko", "olki", "mora", "nai"])
    fact(["meko", "sola", "fes", "sana", "nai"])
    fact(["meko", "ol-sola", "sana", "nai"])
    fact(["meko", "tiva", "moranne", "nai"])
    fact(["meko", "sola", "gol", "sananne", "nai"])
    fact(["pira", "kera", "mora", "nai"])
    fact(["osel", "vesu", "mora", "nai"])
    fact(["efan", "naru", "mora", "nai"])
    fact(["gisa", "zilo", "mora", "nai"])
    fact(["henu", "olki", "mora", "nai"])
    fact(["henu", "vesu", "mora", "nai"], True)
    fact(["jara", "mip", "fes", "sana", "nai"])
    fact(["jara", "mip", "dra-nul", "sana", "nai"], True)
    fact(["kemu", "sola", "dra", "sana", "nai"])

    qa("f01", ["emra", "sav", "moraqq"], ["sar", "avo", "ul", "beko", "ul", "cenu", "ul", "riga"])
    qa("f02", ["vesu", "sav", "moraqq"], ["sar", "falo", "ul", "henu", "ul", "ilvo", "ul", "osel"])
    qa("f03", ["kera", "sav", "moraqq"], ["sar", "jara", "ul", "liso", "ul", "pira"])
    qa("f04", ["zilo", "sav", "moraqq"], ["sar", "kemu", "ul", "gisa"])
    qa("f05", ["tiva", "sav", "moraqq"], ["sar", "nulra"])
    qa("f06", ["naru", "sav", "moraqq"], ["sar", "efan"])
    qa("f07", ["lexo", "sav", "moraqq"], None)
    qa("f08", ["efan", "lok", "moraqq"], ["efan", "naru", "mora"])
    qa("f09", ["efan", "lok", "dumoraqq"], ["efan", "olki", "dumora"])
    qa("f10", ["gisa", "lok", "moraqq"], ["gisa", "zilo", "mora"])
    qa("f11", ["gisa", "lok", "dumoraqq"], ["gisa", "urta", "dumora"])
    qa("f12", ["henu", "lok", "moraqq"], ["henu", "vesu", "mora"])
    qa("f13", ["henu", "lok", "dumoraqq"], ["henu", "olki", "dumora"])
    qa("f14", ["jara", "mip", "nab", "sanaqq"], ["jara", "mip", "dra-nul", "sana"])
    qa("f15", ["jara", "mip", "nab", "dusanaqq"], ["jara", "mip", "fes", "dusana"])
    qa("f16", ["kemu", "sola", "nab", "sanaqq"], ["kemu", "sola", "dra", "sana"])
    qa("f17", ["kemu", "sola", "nab", "dusanaqq"], ["kemu", "sola", "har", "dusana"])
    qa("f18", ["riga", "lok", "moranneqq"], ["riga", "naru", "moranne"])
    qa("f19", ["riga", "mip", "nab", "sananneqq"], ["riga", "mip", "iv", "sananne"])
    qa("f20", ["meko", "lok", "moranneqq"], ["meko", "tiva", "moranne"])
    qa("f21", ["meko", "sola", "nab", "sananneqq"], ["meko", "sola", "gol", "sananne"])
    qa("f22", ["riga", "azba", "moraqq"], ["khaza"])
    qa("f23", ["riga", "azba", "mora", "khi-qq"], ["zha"])
    qa("f24", ["riga", "emra", "mora", "khi-qq"], ["khaza"])
    qa("f25", ["riga", "ol-mip", "sanaqq"], ["zha"])
    qa("f26", ["riga", "ol-sola", "sanaqq"], ["khaza"])
    qa("f27", ["meko", "ol-sola", "sanaqq"], ["zha"])
    qa("f28", ["meko", "ol-terk", "sanaqq"], ["khaza"])
    qa("f29", ["efan", "naru", "moraqq"], ["zha"])
    qa("f30", ["efan", "olki", "moraqq"], ["khaza"])
    qa("f31", ["riga", "lok", "dumoraqq"], None)
    qa("f32", ["riga", "terk", "nab", "sanaqq"], None)

    qa("f33", ["moraqq", "lok", "efan"], ["efan", "naru", "mora"], True)
    qa("f34", ["dumoraqq", "lok", "efan"], ["efan", "olki", "dumora"], True)
    qa("f35", ["sanaqq", "nab", "jara", "mip"], ["jara", "mip", "dra-nul", "sana"], True)
    qa("f36", ["dusanaqq", "nab", "jara", "mip"], ["jara", "mip", "fes", "dusana"], True)
    qa("f37", ["moraqq", "sav", "emra"], ["sar", "avo", "ul", "beko", "ul", "cenu", "ul", "riga"], True)
    qa("f38", ["moraqq", "sav", "tiva"], ["sar", "nulra"], True)
    qa("f39", ["moranneqq", "lok", "riga"], ["riga", "naru", "moranne"], True)
    qa("f40", ["sananneqq", "nab", "riga", "mip"], ["riga", "mip", "iv", "sananne"], True)
    qa("f41", ["sanaqq", "riga", "ol-mip"], ["zha"], True)
    qa("f42", ["moraqq", "efan", "naru"], ["zha"], True)
    qa("f43", ["khi-qq", "mora", "riga", "azba"], ["zha"], True)
    qa("f44", ["sanaqq", "ol-sola", "meko"], ["zha"], True)

    (ROOT / "fresh3_test.jsonl").write_text(
        "".join(json.dumps(record, ensure_ascii=False) + "\n" for record in records),
        encoding="utf-8",
    )
    answers = [
        {
            "id": record["id"],
            "expected": record["answer"],
            "kind": "unknown" if record["answer"] is None else ("empty" if record["answer"] == ["sar", "nulra"] else "answer"),
            "new_form": bool(record.get("new_form", False)),
        }
        for record in records
        if record["type"] == "qa"
    ]
    key = {
        "created_before_model_execution": True,
        "unknown_token": "sho",
        "empty_result_tokens": ["sar", "nulra"],
        "training_file": "kelvani2/train_round3.jsonl",
        "answers": answers,
    }
    (ROOT / "fresh3_key.json").write_text(json.dumps(key, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"test_lines": len(records), "questions": len(answers), "new_forms": sum(item["new_form"] for item in answers)}, ensure_ascii=False))


if __name__ == "__main__":
    main()
