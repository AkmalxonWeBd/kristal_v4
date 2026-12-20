"""JSONL record I/O.  Keys are file-format metadata, not linguistic rules."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Iterable

from .types import Example, Fact, Tokens

_TOKEN = re.compile(r"\w+|[^\w\s]", flags=re.UNICODE)


def tokenize(text: str) -> Tokens:
    """Unicode-aware boundaries only; no word, suffix, or grammar list."""

    return tuple(_TOKEN.findall(text))


def _tokens(record: dict[str, object], key: str) -> Tokens:
    value = record[key]
    if isinstance(value, str):
        return tokenize(value)
    if isinstance(value, list) and all(isinstance(item, str) for item in value):
        return tuple(value)
    raise ValueError("%s must be text or a list of atoms" % key)


def read_jsonl(path: str | Path) -> tuple[list[Fact], list[Example]]:
    facts: list[Fact] = []
    examples: list[Example] = []
    with Path(path).open("r", encoding="utf-8") as source:
        for ordinal, line in enumerate(source):
            if not line.strip():
                continue
            record = json.loads(line)
            kind = record.get("type")
            section = str(record.get("section", ""))
            external_id = str(record.get("id", ordinal))
            if kind == "fact":
                facts.append(
                    Fact(
                        tokens=_tokens(record, "text"),
                        ordinal=ordinal,
                        section=section,
                        external_id=external_id,
                    )
                )
            elif kind == "qa":
                answerable = record.get("answer") is not None
                examples.append(
                    Example(
                        question=_tokens(record, "question"),
                        answer=_tokens(record, "answer") if answerable else (),
                        ordinal=ordinal,
                        section=section,
                        external_id=external_id,
                        answerable=answerable,
                    )
                )
            else:
                raise ValueError("record type must be 'fact' or 'qa'")
    return facts, examples


def write_json(path: str | Path, value: object) -> None:
    def convert(item: object) -> object:
        if isinstance(item, tuple):
            return [convert(part) for part in item]
        if isinstance(item, dict):
            return {str(key): convert(part) for key, part in item.items()}
        if isinstance(item, list):
            return [convert(part) for part in item]
        return item

    Path(path).write_text(
        json.dumps(convert(value), ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


def vocabulary(facts: Iterable[Fact], examples: Iterable[Example]) -> set[str]:
    atoms = {atom for fact in facts for atom in fact.tokens}
    for example in examples:
        atoms.update(example.question)
        atoms.update(example.answer)
    return atoms
