"""Sequence anti-unification and data-derived pattern mining.

A slot is created only where two observed sequences disagree.  It is not a
grammatical role and it does not encode an absolute sentence position.
"""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from functools import lru_cache
from itertools import combinations
from typing import Iterable, Optional, Union

from .types import Tokens


@dataclass(frozen=True, order=True)
class Slot:
    index: int


Part = Union[str, Slot]
Captures = tuple[Tokens, ...]


def _renumber(parts: Iterable[Part]) -> tuple[Part, ...]:
    result: list[Part] = []
    slot_count = 0
    for part in parts:
        if isinstance(part, Slot):
            # Slots are positional captures, not shared variables.  Alignment
            # uses Slot(0) as a temporary mark for every disagreement, so old
            # indices must never merge two distinct captures.
            result.append(Slot(slot_count))
            slot_count += 1
        else:
            result.append(part)
    return tuple(result)


@dataclass(frozen=True)
class Pattern:
    parts: tuple[Part, ...]

    def __post_init__(self) -> None:
        object.__setattr__(self, "parts", _renumber(self.parts))

    @property
    def slot_count(self) -> int:
        return sum(isinstance(part, Slot) for part in self.parts)

    @property
    def literal_count(self) -> int:
        return sum(isinstance(part, str) for part in self.parts)

    @property
    def literals(self) -> frozenset[str]:
        return frozenset(part for part in self.parts if isinstance(part, str))

    def match(self, sequence: Tokens) -> Optional[Captures]:
        """Match with backtracking; slots may span any number of atoms.

        The returned alternative minimizes total captured material, then uses
        lexical capture order only as a deterministic tie breaker.  Neither
        choice depends on a language or on a fixed sequence length.
        """

        parts = self.parts
        size = len(sequence)

        @lru_cache(maxsize=None)
        def visit(part_index: int, sequence_index: int) -> Optional[Captures]:
            if part_index == len(parts):
                return () if sequence_index == size else None
            part = parts[part_index]
            if isinstance(part, str):
                if sequence_index >= size or sequence[sequence_index] != part:
                    return None
                return visit(part_index + 1, sequence_index + 1)
            alternatives: list[Captures] = []
            # Empty captures make adjacent learned slots unidentifiable.  A
            # variable therefore needs observed material; list width remains
            # unrestricted above one atom.
            for end in range(sequence_index + 1, size + 1):
                tail = visit(part_index + 1, end)
                if tail is not None:
                    alternatives.append((sequence[sequence_index:end],) + tail)
            if not alternatives:
                return None
            return min(alternatives, key=lambda value: (sum(map(len, value)), value))

        return visit(0, 0)

    def unordered_matches(self, sequence: Tokens) -> tuple[Captures, ...]:
        """Match literal multisets, preserving only residual slot order.

        Every composition of the residual atoms across the learned slots is
        returned.  The caller must abstain if different captures yield different
        answers; no hidden position or preferred split is introduced here.
        """

        remaining = Counter(sequence)
        for part in self.parts:
            if isinstance(part, str):
                if remaining[part] == 0:
                    return ()
                remaining[part] -= 1
        slots = self.slot_count
        if slots == 0:
            return ((),) if not +remaining else ()
        to_remove = Counter()
        for part in self.parts:
            if isinstance(part, str):
                to_remove[part] += 1
        residual: list[str] = []
        for atom in sequence:
            if to_remove[atom]:
                to_remove[atom] -= 1
            else:
                residual.append(atom)
        if len(residual) < slots:
            return ()
        results: list[Captures] = []

        def allocate(slot: int, start: int, captures: Captures) -> None:
            if slot == slots - 1:
                if start < len(residual):
                    results.append(captures + (tuple(residual[start:]),))
                return
            left = slots - slot - 1
            for stop in range(start + 1, len(residual) - left + 1):
                allocate(slot + 1, stop, captures + (tuple(residual[start:stop]),))

        allocate(0, 0, ())
        return tuple(dict.fromkeys(results))

    def fill(self, captures: Captures) -> Tokens:
        if len(captures) != self.slot_count:
            raise ValueError("capture count does not match pattern")
        output: list[str] = []
        for part in self.parts:
            if isinstance(part, Slot):
                output.extend(captures[part.index])
            else:
                output.append(part)
        return tuple(output)

    def signature(self) -> str:
        return " ".join(
            "{%d}" % part.index if isinstance(part, Slot) else part
            for part in self.parts
        )


def generalize(left: Tokens, right: Tokens) -> Pattern:
    """Least-commitment alignment of two sequences.

    Edit operations have their standard unit costs.  Equal diagonal moves are
    free; all disagreements become variable material.  Adjacent substitutions
    stay separate so that their later owner/value binding remains learnable.
    """

    rows, columns = len(left), len(right)
    costs = [[0] * (columns + 1) for _ in range(rows + 1)]
    for row in range(1, rows + 1):
        costs[row][0] = row
    for column in range(1, columns + 1):
        costs[0][column] = column
    for row in range(1, rows + 1):
        for column in range(1, columns + 1):
            diagonal = costs[row - 1][column - 1] + (left[row - 1] != right[column - 1])
            costs[row][column] = min(
                diagonal,
                costs[row - 1][column] + 1,
                costs[row][column - 1] + 1,
            )

    aligned: list[tuple[Optional[str], Optional[str]]] = []
    row, column = rows, columns
    while row or column:
        if row and column:
            equal = left[row - 1] == right[column - 1]
            if costs[row][column] == costs[row - 1][column - 1] + (not equal):
                aligned.append((left[row - 1], right[column - 1]))
                row -= 1
                column -= 1
                continue
        if row and costs[row][column] == costs[row - 1][column] + 1:
            aligned.append((left[row - 1], None))
            row -= 1
        else:
            aligned.append((None, right[column - 1]))
            column -= 1
    aligned.reverse()

    parts: list[Part] = []
    for left_atom, right_atom in aligned:
        if left_atom is not None and left_atom == right_atom:
            parts.append(left_atom)
        else:
            # Keep adjacent substitutions separate: their boundary may later
            # be learned as the boundary between an owner and a value.
            parts.append(Slot(0))
    return Pattern(tuple(parts))


def coarsenings(pattern: Pattern) -> tuple[Pattern, ...]:
    """Also consider a list-valued slot spanning aligned fragments.

    This is what lets an answer pattern learn an arbitrary-length list rather
    than assuming one slot per list member.  Every contiguous region containing
    a slot is considered; no list size or connector is supplied.
    """

    results = {pattern.parts: pattern}
    parts = pattern.parts
    for start in range(len(parts)):
        for stop in range(start + 1, len(parts) + 1):
            region = parts[start:stop]
            if len(region) < 2 or not any(isinstance(part, Slot) for part in region):
                continue
            replacement = parts[:start] + (Slot(0),) + parts[stop:]
            candidate = Pattern(replacement)
            results[candidate.parts] = candidate
    return tuple(results.values())


@dataclass(frozen=True)
class MinedPattern:
    pattern: Pattern
    members: tuple[int, ...]


def mine_patterns(
    sequences: Iterable[Tokens],
    *,
    allow_all_slot: bool = False,
    include_coarsenings: bool = False,
) -> list[MinedPattern]:
    """Mine generalizations whose support comes from at least two observations.

    Two is not a tuned threshold: it is the logical minimum for observing
    variation.  Single sequences are deliberately not turned into answer
    templates, which prevents memorizing a lone answer as a general rule.
    """

    items = list(sequences)
    candidates: dict[tuple[Part, ...], Pattern] = {}
    for left, right in combinations(range(len(items)), 2):
        base = generalize(items[left], items[right])
        variants = coarsenings(base) if include_coarsenings else (base,)
        for pattern in variants:
            if not pattern.slot_count:
                continue
            if not allow_all_slot and not pattern.literal_count:
                continue
            candidates[pattern.parts] = pattern

    mined: list[MinedPattern] = []
    for pattern in candidates.values():
        members = tuple(
            index for index, sequence in enumerate(items)
            if pattern.match(sequence) is not None
        )
        if len(members) >= 2:
            mined.append(MinedPattern(pattern, members))

    # For identical support, additional literals can subsume a coarser pattern.
    # Equal-literal patterns with different slot boundaries are all retained:
    # a list slot and separate owner/value slots are not interchangeable.
    kept: list[MinedPattern] = []
    for candidate in sorted(
        mined,
        key=lambda item: (
            -len(item.members),
            -item.pattern.literal_count,
            item.pattern.slot_count,
            item.pattern.signature(),
        ),
    ):
        dominated = False
        for other in kept:
            if candidate.members != other.members:
                continue
            if (
                other.pattern.literal_count > candidate.pattern.literal_count
                and other.pattern.slot_count <= candidate.pattern.slot_count
            ):
                dominated = True
                break
        if not dominated:
            kept.append(candidate)
    return kept
