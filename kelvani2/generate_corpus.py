#!/usr/bin/env python3
"""Generate the VZ corpus from GRAMMAR.md, independently of Kristal."""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OWNERS = [
    "avo", "beko", "cenu", "dori", "efan", "falo", "gisa", "henu",
    "ilvo", "jara", "kemu", "liso", "mavi", "noru", "osel", "pira",
]
PLACES = ["azba", "emra", "olki", "urta", "vesu", "zilo", "kera", "moshi", "naru", "tiva"]
ANIMALS = ["mip", "sola", "terk"]
NUMBERS = ["nul", "dra", "fes", "gol", "har", "iv", "dra-nul", "dra-dra"]
INITIAL_PLACES = [
    "azba", "azba", "azba", "emra", "emra", "olki", "olki", "urta",
    "urta", "vesu", "vesu", "zilo", "kera", "kera", "moshi", "moshi",
]
INITIAL_COUNTS = ["dra", "fes", "gol", "har", "iv", "dra", "fes", "gol", "har", "iv", "dra", "fes", "gol", "har", "iv", "dra"]
LOCATION_UPDATES = {
    1: [("avo", "emra"), ("dori", "olki"), ("falo", "urta"), ("jara", "zilo"), ("mavi", "naru"), ("osel", "tiva")],
    2: [("beko", "emra"), ("efan", "olki"), ("gisa", "urta"), ("kemu", "zilo"), ("noru", "naru"), ("pira", "tiva")],
    3: [("avo", "olki"), ("cenu", "emra"), ("henu", "vesu"), ("ilvo", "vesu"), ("liso", "kera"), ("mavi", "moshi")],
    4: [("avo", "emra"), ("dori", "urta"), ("falo", "vesu"), ("jara", "kera"), ("noru", "moshi"), ("osel", "naru"), ("mavi", "olki"), ("mavi", "moshi")],
}
COUNT_UPDATES = {
    1: [("avo", "fes"), ("dori", "iv"), ("falo", "fes"), ("jara", "dra-nul"), ("mavi", "har"), ("osel", "dra-nul")],
    2: [("beko", "gol"), ("efan", "dra-nul"), ("gisa", "gol"), ("kemu", "fes"), ("noru", "iv"), ("pira", "fes")],
    3: [("avo", "gol"), ("cenu", "har"), ("henu", "iv"), ("ilvo", "dra-nul"), ("liso", "gol"), ("mavi", "gol")],
    4: [("avo", "har"), ("dori", "fes"), ("falo", "gol"), ("jara", "iv"), ("noru", "dra-nul"), ("osel", "fes")],
}


def primary(owner: str) -> str:
    return ANIMALS[(OWNERS.index(owner) // 3) % len(ANIMALS)]


def secondary(owner: str) -> str:
    return ANIMALS[(ANIMALS.index(primary(owner)) + 1) % len(ANIMALS)]


def main() -> None:
    records: list[dict[str, object]] = []
    counters = Counter()
    locations = {owner: [] for owner in OWNERS}
    counts: dict[tuple[str, str], list[str]] = {}
    known_places = set(INITIAL_PLACES)

    def add(record: dict[str, object], prefix: str) -> None:
        counters[prefix] += 1
        record["id"] = "%s%03d" % (prefix, counters[prefix])
        records.append(record)

    def location_fact(owner: str, place: str, stage: int) -> None:
        add({"type": "fact", "section": "ark %d" % stage, "text": [owner, place, "mora", "nai"]}, "f")
        locations[owner].append(place)
        known_places.add(place)

    def count_fact(owner: str, animal: str, number: str, stage: int) -> None:
        add({"type": "fact", "section": "ark %d" % stage, "text": [owner, animal, number, "sana", "nai"]}, "f")
        counts.setdefault((owner, animal), []).append(number)

    def qa(question: list[str], answer: list[str], stage: int, family: str) -> None:
        add({"type": "qa", "section": "ark %d" % stage, "family": family, "question": question, "answer": answer}, "q")

    for index, owner in enumerate(OWNERS):
        location_fact(owner, INITIAL_PLACES[index], 0)
        first_animal = primary(owner)
        second_animal = secondary(owner)
        count_fact(owner, first_animal, INITIAL_COUNTS[index], 0)
        count_fact(owner, second_animal, NUMBERS[(index % 4) + 2], 0)
    for owner in OWNERS:
        # Plural-marker exposure; no count is asserted by this separate form.
        add({"type": "fact", "section": "ark 0", "text": [owner, "ol-" + primary(owner), "sana", "nai"]}, "f")

    for stage in range(5):
        if stage:
            for owner, place in LOCATION_UPDATES[stage]:
                location_fact(owner, place, stage)
            for owner, number in COUNT_UPDATES[stage]:
                count_fact(owner, primary(owner), number, stage)

        for index in range(8):
            owner = OWNERS[(stage * 3 + index * 2) % len(OWNERS)]
            place = locations[owner][-1]
            qa([owner, "lok", "moraqq"], [owner, place, "mora"], stage, "current_location")

        if stage:
            candidates = [owner for owner in OWNERS if len(locations[owner]) > 1]
            for index in range(4):
                owner = candidates[(stage + index) % len(candidates)]
                qa([owner, "lok", "dumoraqq"], [owner, locations[owner][-2], "dumora"], stage, "previous_location")

        if stage < 4:
            empty = [place for place in PLACES if place in known_places and not any(values[-1] == place for values in locations.values())]
            selected = empty[:2]
            remaining = [place for place in PLACES if place in known_places and place not in selected]
            if remaining:
                rotated = remaining[stage * 2 % len(remaining):] + remaining[:stage * 2 % len(remaining)]
                selected += rotated[:8 - len(selected)]
        else:
            # Final-state queries used in the held-out list tests are excluded.
            selected = ["olki", "zilo", "kera", "moshi", "naru", "tiva"]
        for place in selected:
            residents = [owner for owner in OWNERS if locations[owner][-1] == place]
            if residents:
                answer = ["sar"]
                for index, owner in enumerate(residents):
                    if index:
                        answer.append("ul")
                    answer.append(owner)
            else:
                answer = ["sar", "nulra"]
            qa([place, "sav", "moraqq"], answer, stage, "inverse_location")

        for index in range(6):
            owner = OWNERS[(stage * 3 + index) % len(OWNERS)]
            actual = locations[owner][-1]
            place = actual if index % 2 == 0 else PLACES[(PLACES.index(actual) + 1 + stage) % len(PLACES)]
            qa([owner, place, "moraqq"], ["zha"] if place == actual else ["khaza"], stage, "polar_location")

        for index in range(8):
            owner = OWNERS[(stage + index * 2) % len(OWNERS)]
            animal = primary(owner) if (index + stage) % 2 == 0 else secondary(owner)
            number = counts[(owner, animal)][-1]
            qa([owner, animal, "nab", "sanaqq"], [owner, animal, number, "sana"], stage, "current_count")

        if stage:
            candidates = [owner for owner in OWNERS if len(counts[(owner, primary(owner))]) > 1]
            for index in range(4):
                owner = candidates[(stage + index) % len(candidates)]
                animal = primary(owner)
                number = counts[(owner, animal)][-2]
                qa([owner, animal, "nab", "dusanaqq"], [owner, animal, number, "dusana"], stage, "previous_count")

    if not 200 <= len(records) <= 400:
        raise RuntimeError("corpus size outside requested range: %d" % len(records))
    (ROOT / "train.jsonl").write_text(
        "".join(json.dumps(record, ensure_ascii=False) + "\n" for record in records),
        encoding="utf-8",
    )
    manifest = {
        "lines": len(records),
        "facts": sum(record["type"] == "fact" for record in records),
        "dialogues": sum(record["type"] == "qa" for record in records),
        "families": dict(Counter(str(record.get("family", "assertion")) for record in records)),
        "final_locations": {owner: values[-1] for owner, values in locations.items()},
        "location_history_lengths": {owner: len(values) for owner, values in locations.items()},
        "final_primary_counts": {owner: counts[(owner, primary(owner))][-1] for owner in OWNERS},
    }
    (ROOT / "corpus_manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(manifest, ensure_ascii=False))


if __name__ == "__main__":
    main()
