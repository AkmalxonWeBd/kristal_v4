"""Versioned cells living inside learned sequence patterns."""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, field
from typing import Iterable, Optional

from .patterns import Captures, Pattern
from .types import Fact, Tokens

SELECTORS = ("last", "previous", "first", "majority")
ORDERS = ("first_seen", "last_seen", "reverse_first_seen", "reverse_last_seen")


@dataclass(frozen=True)
class Version:
    ordinal: int
    value: Tokens


@dataclass
class Cell:
    key: tuple[Tokens, ...]
    versions: list[Version] = field(default_factory=list)
    first_seen: int = 0
    last_seen: int = 0

    def add(self, ordinal: int, value: Tokens) -> None:
        if not self.versions:
            self.first_seen = ordinal
        self.versions.append(Version(ordinal, value))
        self.last_seen = ordinal

    def value(self, selector: str, before: int) -> Optional[Tokens]:
        visible = [version for version in self.versions if version.ordinal < before]
        if not visible:
            return None
        if selector == "last":
            return visible[-1].value
        if selector == "previous":
            if len(visible) < 2:
                return None
            return visible[-2].value
        if selector == "first":
            return visible[0].value
        if selector == "majority":
            counts = Counter(version.value for version in visible)
            highest = max(counts.values())
            # Recency resolves only an exact tie; it is not an extra rule.
            for version in reversed(visible):
                if counts[version.value] == highest:
                    return version.value
        raise ValueError("unknown history selector: " + selector)


@dataclass(frozen=True)
class Selection:
    cell: Cell
    value: Tokens


@dataclass
class SchemaStore:
    """A sparse hash table for one learned fact pattern and value projection."""

    pattern: Pattern
    value_slot: int
    key_slots: tuple[int, ...]
    cells: dict[tuple[Tokens, ...], Cell] = field(default_factory=dict)
    key_index: dict[int, dict[Tokens, set[tuple[Tokens, ...]]]] = field(default_factory=dict)
    value_index: dict[Tokens, list[tuple[int, tuple[Tokens, ...]]]] = field(default_factory=dict)
    queries: int = 0
    candidate_visits: int = 0

    @classmethod
    def create(cls, pattern: Pattern, value_slot: int) -> "SchemaStore":
        return cls(
            pattern=pattern,
            value_slot=value_slot,
            key_slots=tuple(
                index for index in range(pattern.slot_count) if index != value_slot
            ),
        )

    def _key(self, captures: Captures) -> tuple[Tokens, ...]:
        return tuple(captures[index] for index in self.key_slots)

    def add(self, fact: Fact) -> bool:
        captures = self.pattern.match(fact.tokens)
        if captures is None:
            return False
        key = self._key(captures)
        cell = self.cells.get(key)
        if cell is None:
            cell = Cell(key=key)
            self.cells[key] = cell
            for position, fact_slot in enumerate(self.key_slots):
                component = key[position]
                self.key_index.setdefault(fact_slot, {}).setdefault(component, set()).add(key)
        value = captures[self.value_slot]
        cell.add(fact.ordinal, value)
        self.value_index.setdefault(value, []).append((fact.ordinal, key))
        return True

    def extend(self, facts: Iterable[Fact]) -> int:
        return sum(self.add(fact) for fact in facts)

    def component(self, cell: Cell, fact_slot: int) -> Tokens:
        if fact_slot == self.value_slot:
            raise ValueError("value is selected through history, not static key")
        return cell.key[self.key_slots.index(fact_slot)]

    def has_evidence(
        self,
        before: int,
        constraints: tuple[tuple[int, int], ...],
        question_captures: Captures,
    ) -> bool:
        """Whether the constrained object existed before this query.

        This separates a known set with no current members from an object that
        has never been observed.  Future versions do not count as evidence.
        """

        for question_slot, fact_slot in constraints:
            expected = question_captures[question_slot]
            if fact_slot == self.value_slot:
                found = any(
                    ordinal < before
                    for ordinal, _ in self.value_index.get(expected, ())
                )
            else:
                found = False
                for key in self.key_index.get(fact_slot, {}).get(expected, set()):
                    cell = self.cells[key]
                    if any(version.ordinal < before for version in cell.versions):
                        found = True
                        break
            if not found:
                return False
        return bool(constraints)

    def select(
        self,
        selector: str,
        before: int,
        constraints: tuple[tuple[int, int], ...],
        question_captures: Captures,
    ) -> list[Selection]:
        """Activate only cells compatible with the sparse question binding."""

        self.queries += 1
        candidate_keys: Optional[set[tuple[Tokens, ...]]] = None
        for question_slot, fact_slot in constraints:
            expected = question_captures[question_slot]
            if fact_slot == self.value_slot:
                keys = {
                    key
                    for ordinal, key in self.value_index.get(expected, ())
                    if ordinal < before
                }
            else:
                keys = set(self.key_index.get(fact_slot, {}).get(expected, set()))
            if candidate_keys is None or len(keys) < len(candidate_keys):
                candidate_keys = keys
            if not candidate_keys:
                break
        if candidate_keys is None:
            # An unconstrained set query inherently must enumerate its output.
            candidate_keys = set(self.cells)
        self.candidate_visits += len(candidate_keys)
        selected: list[Selection] = []
        for key in candidate_keys:
            cell = self.cells[key]
            value = cell.value(selector, before)
            if value is None:
                continue
            compatible = True
            for question_slot, fact_slot in constraints:
                expected = question_captures[question_slot]
                if fact_slot == self.value_slot:
                    actual = value
                else:
                    actual = self.component(cell, fact_slot)
                if actual != expected:
                    compatible = False
                    break
            if compatible:
                selected.append(Selection(cell=cell, value=value))
        return selected


def order_selections(selections: list[Selection], order: str) -> list[Selection]:
    if order == "first_seen":
        return sorted(selections, key=lambda item: (item.cell.first_seen, item.cell.key))
    if order == "last_seen":
        return sorted(selections, key=lambda item: (item.cell.last_seen, item.cell.key))
    if order == "reverse_first_seen":
        return sorted(
            selections,
            key=lambda item: (item.cell.first_seen, item.cell.key),
            reverse=True,
        )
    if order == "reverse_last_seen":
        return sorted(
            selections,
            key=lambda item: (item.cell.last_seen, item.cell.key),
            reverse=True,
        )
    raise ValueError("unknown cell order: " + order)


def contains(sequence: Tokens, fragment: Tokens) -> bool:
    if not fragment:
        return False
    if len(fragment) > len(sequence):
        return False
    return any(
        sequence[start:start + len(fragment)] == fragment
        for start in range(len(sequence) - len(fragment) + 1)
    )


def join(values: list[Tokens], connector: Tokens) -> Tokens:
    output: list[str] = []
    for index, value in enumerate(values):
        if index:
            output.extend(connector)
        output.extend(value)
    return tuple(output)


def possible_connectors(expected: Tokens, values: list[Tokens]) -> set[Tokens]:
    """Infer a list separator from observed values, without a token lexicon."""

    if not values:
        return {()} if not expected else set()
    if len(values) == 1:
        return {()} if expected == values[0] else set()
    first, second = values[0], values[1]
    if not first or expected[:len(first)] != first:
        return set()
    connectors: set[Tokens] = set()
    start = len(first)
    for position in range(start, len(expected) - len(second) + 1):
        if expected[position:position + len(second)] != second:
            continue
        connector = expected[start:position]
        if join(values, connector) == expected:
            connectors.add(connector)
    return connectors
