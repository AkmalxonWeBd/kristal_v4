#!/usr/bin/env python3
"""Write round-3 training additions and the fresh2 key before any model run."""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OWNERS = [
    "avo", "beko", "cenu", "dori", "efan", "falo", "gisa", "henu",
    "ilvo", "jara", "kemu", "liso", "mavi", "noru", "osel", "pira",
]
ANIMALS = ["mip", "sola", "terk"]
PLACES = ["azba", "emra", "olki", "urta", "vesu", "zilo", "kera", "moshi", "naru", "tiva"]
NUMBERS = ["nul", "dra", "fes", "gol", "har", "iv", "dra-nul", "dra-dra"]
FINAL_PLACES = {
    "avo": "emra", "beko": "emra", "cenu": "emra", "dori": "urta",
    "efan": "olki", "falo": "vesu", "gisa": "urta", "henu": "vesu",
    "ilvo": "vesu", "jara": "kera", "kemu": "zilo", "liso": "kera",
    "mavi": "moshi", "noru": "moshi", "osel": "naru", "pira": "tiva",
}
FINAL_COUNTS = {
    "avo": "har", "beko": "gol", "cenu": "har", "dori": "fes",
    "efan": "dra-nul", "falo": "gol", "gisa": "gol", "henu": "iv",
    "ilvo": "dra-nul", "jara": "iv", "kemu": "fes", "liso": "gol",
    "mavi": "gol", "noru": "dra-nul", "osel": "fes", "pira": "fes",
}


def primary(owner: str) -> str:
    if owner == "sano":
        return "mip"
    if owner == "turo":
        return "sola"
    return ANIMALS[(OWNERS.index(owner) // 3) % len(ANIMALS)]


def secondary(owner: str) -> str:
    return ANIMALS[(ANIMALS.index(primary(owner)) + 1) % len(ANIMALS)]


def write_jsonl(path: Path, records: list[dict[str, object]]) -> None:
    path.write_text(
        "".join(json.dumps(record, ensure_ascii=False) + "\n" for record in records),
        encoding="utf-8",
    )


def main() -> None:
    base = [json.loads(line) for line in (ROOT / "train.jsonl").read_text(encoding="utf-8").splitlines()]
    additions: list[dict[str, object]] = []
    serial = 0

    def train_fact(text: list[str]) -> None:
        nonlocal serial
        serial += 1
        additions.append({"type": "fact", "id": "rf%03d" % serial, "section": "ark qo'shimcha", "text": text})

    def train_qa(question: list[str], answer: list[str], family: str) -> None:
        nonlocal serial
        serial += 1
        additions.append({"type": "qa", "id": "rq%03d" % serial, "section": "ark qo'shimcha", "family": family, "question": question, "answer": answer})

    # Explicit negation and negative interrogatives.
    negative_places = ["urta", "vesu", "kera", "emra", "naru", "azba", "zilo", "moshi"]
    for owner, place in zip(OWNERS[:8], negative_places):
        train_fact([owner, place, "mora", "khi", "nai"])
        train_qa([owner, place, "mora", "khi-qq"], ["zha"], "negative_location")
    for owner in OWNERS[8:12]:
        place = PLACES[(PLACES.index(FINAL_PLACES[owner]) + 1) % len(PLACES)]
        train_fact([owner, place, "mora", "khi", "nai"])
        train_qa([owner, place, "moraqq"], ["khaza"], "polar_location")

    # Plural presence and absence.
    for index, owner in enumerate(OWNERS[:8]):
        animal = primary(owner) if index % 2 == 0 else secondary(owner)
        answer = "zha" if index % 2 == 0 else "khaza"
        train_qa([owner, "ol-" + animal, "sanaqq"], [answer], "plural_presence")

    # Future locations and counts, including explicit future negation.
    for index, owner in enumerate(OWNERS[:8]):
        future = PLACES[(PLACES.index(FINAL_PLACES[owner]) + 2) % len(PLACES)]
        train_fact([owner, future, "moranne", "nai"])
        train_qa([owner, "lok", "moranneqq"], [owner, future, "moranne"], "future_location")
        animal = primary(owner)
        number = NUMBERS[(NUMBERS.index(FINAL_COUNTS[owner]) + 2) % len(NUMBERS)]
        train_fact([owner, animal, number, "sananne", "nai"])
        train_qa([owner, animal, "nab", "sananneqq"], [owner, animal, number, "sananne"], "future_count")
    for owner in OWNERS[8:12]:
        place = PLACES[(PLACES.index(FINAL_PLACES[owner]) + 3) % len(PLACES)]
        train_fact([owner, place, "moranne", "khi", "nai"])
        train_qa([owner, place, "moranne", "khi-qq"], ["zha"], "negative_future")

    write_jsonl(ROOT / "train_round3.jsonl", base + additions)

    test: list[dict[str, object]] = []
    clock = 0

    def fact(text: list[str], section: str = "ark fresh2") -> None:
        nonlocal clock
        clock += 1
        test.append({"type": "fact", "id": "zf%03d" % clock, "section": section, "text": text})

    def qa(identifier: str, question: list[str], answer: list[str] | None, new_form: bool = False) -> None:
        nonlocal clock
        clock += 1
        test.append({"type": "qa", "id": identifier, "question": question, "answer": answer, "new_form": new_form})

    fact(["sano", "vesu", "mora", "nai"])
    fact(["sano", "mip", "gol", "sana", "nai"])
    fact(["sano", "ol-mip", "sana", "nai"])
    fact(["sano", "naru", "moranne", "nai"])
    fact(["sano", "mip", "iv", "sananne", "nai"])
    fact(["sano", "azba", "mora", "khi", "nai"])
    fact(["turo", "urta", "mora", "nai"])
    fact(["turo", "sola", "fes", "sana", "nai"])
    fact(["turo", "ol-sola", "sana", "nai"])
    fact(["turo", "kera", "moranne", "nai"])
    fact(["turo", "sola", "har", "sananne", "nai"])
    fact(["pira", "emra", "mora", "nai"])
    fact(["osel", "zilo", "mora", "nai"])
    fact(["dori", "kera", "mora", "nai"])
    fact(["falo", "olki", "mora", "nai"])
    fact(["falo", "vesu", "mora", "nai"], "ark tuzatish")
    fact(["cenu", "mip", "iv", "sana", "nai"])
    fact(["beko", "mip", "dra-nul", "sana", "nai"])
    fact(["beko", "mip", "fes", "sana", "nai"], "ark tuzatish")

    qa("f01", ["vesu", "sav", "moraqq"], ["sar", "falo", "ul", "henu", "ul", "ilvo", "ul", "sano"])
    qa("f02", ["urta", "sav", "moraqq"], ["sar", "gisa", "ul", "turo"])
    qa("f03", ["kera", "sav", "moraqq"], ["sar", "jara", "ul", "liso", "ul", "dori"])
    qa("f04", ["emra", "sav", "moraqq"], ["sar", "avo", "ul", "beko", "ul", "cenu", "ul", "pira"])
    qa("f05", ["tiva", "sav", "moraqq"], ["sar", "nulra"])
    qa("f06", ["naru", "sav", "moraqq"], ["sar", "nulra"])
    qa("f07", ["lexo", "sav", "moraqq"], None)
    qa("f08", ["dori", "lok", "moraqq"], ["dori", "kera", "mora"])
    qa("f09", ["dori", "lok", "dumoraqq"], ["dori", "urta", "dumora"])
    qa("f10", ["falo", "lok", "moraqq"], ["falo", "vesu", "mora"])
    qa("f11", ["falo", "lok", "dumoraqq"], ["falo", "olki", "dumora"])
    qa("f12", ["cenu", "mip", "nab", "sanaqq"], ["cenu", "mip", "iv", "sana"])
    qa("f13", ["cenu", "mip", "nab", "dusanaqq"], ["cenu", "mip", "har", "dusana"])
    qa("f14", ["beko", "mip", "nab", "sanaqq"], ["beko", "mip", "fes", "sana"])
    qa("f15", ["beko", "mip", "nab", "dusanaqq"], ["beko", "mip", "dra-nul", "dusana"])
    qa("f16", ["sano", "lok", "moranneqq"], ["sano", "naru", "moranne"])
    qa("f17", ["sano", "mip", "nab", "sananneqq"], ["sano", "mip", "iv", "sananne"])
    qa("f18", ["turo", "lok", "moranneqq"], ["turo", "kera", "moranne"])
    qa("f19", ["turo", "sola", "nab", "sananneqq"], ["turo", "sola", "har", "sananne"])
    qa("f20", ["sano", "azba", "moraqq"], ["khaza"])
    qa("f21", ["sano", "azba", "mora", "khi-qq"], ["zha"])
    qa("f22", ["sano", "vesu", "mora", "khi-qq"], ["khaza"])
    qa("f23", ["sano", "ol-mip", "sanaqq"], ["zha"])
    qa("f24", ["sano", "ol-sola", "sanaqq"], ["khaza"])
    qa("f25", ["turo", "ol-sola", "sanaqq"], ["zha"])
    qa("f26", ["turo", "ol-mip", "sanaqq"], ["khaza"])
    qa("f27", ["dori", "kera", "moraqq"], ["zha"])
    qa("f28", ["dori", "urta", "moraqq"], ["khaza"])
    qa("f29", ["sano", "lok", "dumoraqq"], None)
    qa("f30", ["sano", "terk", "nab", "sanaqq"], None)

    qa("f31", ["moraqq", "lok", "dori"], ["dori", "kera", "mora"], True)
    qa("f32", ["dumoraqq", "lok", "dori"], ["dori", "urta", "dumora"], True)
    qa("f33", ["sanaqq", "nab", "cenu", "mip"], ["cenu", "mip", "iv", "sana"], True)
    qa("f34", ["dusanaqq", "nab", "cenu", "mip"], ["cenu", "mip", "har", "dusana"], True)
    qa("f35", ["moraqq", "sav", "vesu"], ["sar", "falo", "ul", "henu", "ul", "ilvo", "ul", "sano"], True)
    qa("f36", ["moraqq", "sav", "tiva"], ["sar", "nulra"], True)
    qa("f37", ["moranneqq", "lok", "sano"], ["sano", "naru", "moranne"], True)
    qa("f38", ["sananneqq", "nab", "sano", "mip"], ["sano", "mip", "iv", "sananne"], True)
    qa("f39", ["sanaqq", "sano", "ol-mip"], ["zha"], True)
    qa("f40", ["moraqq", "dori", "kera"], ["zha"], True)
    qa("f41", ["khi-qq", "mora", "sano", "azba"], ["zha"], True)
    qa("f42", ["sanaqq", "ol-sola", "turo"], ["zha"], True)

    qa("f43", ["beko", "lok", "moraqq"], ["beko", "emra", "mora"])
    qa("f44", ["beko", "lok", "dumoraqq"], ["beko", "azba", "dumora"])
    qa("f45", ["sano", "mip", "nab", "dusanaqq"], None)
    qa("f46", ["turo", "sola", "nab", "sanaqq"], ["turo", "sola", "fes", "sana"])
    qa("f47", ["turo", "sola", "nab", "sananneqq"], ["turo", "sola", "har", "sananne"])
    qa("f48", ["mezo", "sav", "moraqq"], None)

    write_jsonl(ROOT / "fresh2_test.jsonl", test)
    answers = [
        {
            "id": record["id"],
            "expected": record["answer"],
            "kind": "unknown" if record["answer"] is None else ("empty" if record["answer"] == ["sar", "nulra"] else "answer"),
            "new_form": bool(record.get("new_form", False)),
        }
        for record in test
        if record["type"] == "qa"
    ]
    key = {
        "created_before_model_execution": True,
        "unknown_token": "sho",
        "empty_result_tokens": ["sar", "nulra"],
        "training_file": "kelvani2/train_round3.jsonl",
        "answers": answers,
    }
    (ROOT / "fresh2_key.json").write_text(json.dumps(key, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"base_lines": len(base), "training_lines": len(base + additions), "test_lines": len(test), "questions": len(answers), "new_forms": sum(item["new_form"] for item in answers)}, ensure_ascii=False))


if __name__ == "__main__":
    main()
