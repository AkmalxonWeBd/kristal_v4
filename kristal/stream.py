"""Sparse CPU stream memory: crystallization, classes, and three passes."""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, field
from math import log
from typing import Iterable, Optional

AtomSequence = tuple[str, ...]
Encoded = list[int]


def _replace_pair(
    sequence: list[int],
    left: int,
    right: int,
    replacement: int,
) -> list[int]:
    output: list[int] = []
    index = 0
    while index < len(sequence):
        if (
            index + 1 < len(sequence)
            and sequence[index] == left
            and sequence[index + 1] == right
        ):
            output.append(replacement)
            index += 2
        else:
            output.append(sequence[index])
            index += 1
    return output


@dataclass
class Crystallizer:
    """Repeated-pair merging with no language-specific alphabet."""

    definitions: list[object] = field(default_factory=list)
    base: dict[str, int] = field(default_factory=dict)
    rules: list[tuple[int, int, int]] = field(default_factory=list)

    @classmethod
    def learn(cls, sequences: Iterable[AtomSequence]) -> "Crystallizer":
        model = cls()
        material = [tuple(sequence) for sequence in sequences]
        atoms = sorted({atom for sequence in material for atom in sequence})
        for atom in atoms:
            model._atomic(atom)
        encoded = [[model.base[atom] for atom in sequence] for sequence in material]
        while True:
            pairs: Counter[tuple[int, int]] = Counter()
            for sequence in encoded:
                pairs.update(zip(sequence, sequence[1:]))
            if not pairs:
                break
            pair, count = max(pairs.items(), key=lambda item: (item[1], item[0]))
            # One occurrence provides no evidence of a reusable unit.  Two is
            # the logical repetition minimum, not a tuned frequency cutoff.
            if count < 2:
                break
            replacement = len(model.definitions)
            model.definitions.append(pair)
            model.rules.append((pair[0], pair[1], replacement))
            encoded = [
                _replace_pair(sequence, pair[0], pair[1], replacement)
                for sequence in encoded
            ]
        return model

    def _atomic(self, atom: str) -> int:
        if atom not in self.base:
            self.base[atom] = len(self.definitions)
            self.definitions.append(atom)
        return self.base[atom]

    def encode(self, sequence: AtomSequence) -> Encoded:
        encoded = [self._atomic(atom) for atom in sequence]
        for left, right, replacement in self.rules:
            encoded = _replace_pair(encoded, left, right, replacement)
        return encoded

    def encode_with_spans(self, sequence: AtomSequence) -> list[tuple[int, int, int]]:
        encoded = [(self._atomic(atom), index, index) for index, atom in enumerate(sequence)]
        for left, right, replacement in self.rules:
            output: list[tuple[int, int, int]] = []
            index = 0
            while index < len(encoded):
                if (
                    index + 1 < len(encoded)
                    and encoded[index][0] == left
                    and encoded[index + 1][0] == right
                ):
                    output.append((replacement, encoded[index][1], encoded[index + 1][2]))
                    index += 2
                else:
                    output.append(encoded[index])
                    index += 1
            encoded = output
        return encoded

    def decode_unit(self, unit: int) -> AtomSequence:
        definition = self.definitions[unit]
        if isinstance(definition, str):
            return (definition,)
        left, right = definition
        return self.decode_unit(left) + self.decode_unit(right)


@dataclass
class DistributionalClasses:
    """Merge next-unit distributions when BIC favors fewer parameters."""

    unit_class: dict[int, int] = field(default_factory=dict)
    class_counts: dict[int, Counter[int]] = field(default_factory=dict)

    @staticmethod
    def _log_likelihood(counts: Counter[int]) -> float:
        total = sum(counts.values())
        if not total:
            return 0.0
        return sum(count * log(count / total) for count in counts.values())

    @classmethod
    def learn(cls, sequences: Iterable[Encoded]) -> "DistributionalClasses":
        counts: dict[int, Counter[int]] = {}
        for sequence in sequences:
            for current, following in zip(sequence, sequence[1:]):
                counts.setdefault(current, Counter())[following] += 1
        clusters = {unit: Counter(distribution) for unit, distribution in counts.items()}
        members = {unit: {unit} for unit in counts}

        while len(clusters) > 1:
            best: Optional[tuple[float, int, int]] = None
            units = sorted(clusters)
            for left_index, left in enumerate(units):
                for right in units[left_index + 1:]:
                    left_counts, right_counts = clusters[left], clusters[right]
                    merged = left_counts + right_counts
                    total = sum(merged.values())
                    if total < 2:
                        continue
                    support = len(merged)
                    independent = cls._log_likelihood(left_counts) + cls._log_likelihood(right_counts)
                    combined = cls._log_likelihood(merged)
                    information_loss = independent - combined
                    saved_parameter_cost = 0.5 * max(0, support - 1) * log(total)
                    score = saved_parameter_cost - information_loss
                    candidate = (score, -left, -right)
                    if score > 0 and (best is None or candidate > best):
                        best = candidate
            if best is None:
                break
            _, negative_left, negative_right = best
            left, right = -negative_left, -negative_right
            clusters[left] += clusters[right]
            members[left].update(members[right])
            del clusters[right]
            del members[right]

        ordered = sorted(members, key=lambda root: min(members[root]))
        remap = {root: index for index, root in enumerate(ordered)}
        model = cls()
        for root, class_index in remap.items():
            model.class_counts[class_index] = clusters[root]
            for unit in members[root]:
                model.unit_class[unit] = class_index
        return model

    def get(self, unit: int) -> int:
        # A novel atomic unit remains a singleton instead of being forced into
        # a known class.  Negative IDs cannot collide with learned classes.
        return self.unit_class.get(unit, -unit - 1)


@dataclass
class SparsePredictor:
    exact: dict[int, Counter[int]] = field(default_factory=dict)
    by_class: dict[int, Counter[int]] = field(default_factory=dict)
    by_crystal_class: dict[int, Counter[int]] = field(default_factory=dict)

    @staticmethod
    def _add(table: dict[int, Counter[int]], context: int, following: int) -> None:
        table.setdefault(context, Counter())[following] += 1

    @staticmethod
    def _best(counts: Optional[Counter[int]]) -> Optional[int]:
        if not counts:
            return None
        return max(counts.items(), key=lambda item: (item[1], -item[0]))[0]

    def predict(self, previous: int, unit_class: int, class_crystal: int, mode: str) -> Optional[int]:
        if previous in self.exact:
            return self._best(self.exact[previous])
        if mode == "A":
            return None
        if mode == "A+B+C" and class_crystal in self.by_crystal_class:
            return self._best(self.by_crystal_class[class_crystal])
        if unit_class in self.by_class:
            return self._best(self.by_class[unit_class])
        return None


@dataclass
class ThreePassStream:
    pass_a: Crystallizer
    classes: DistributionalClasses
    pass_c: Crystallizer
    predictor: SparsePredictor

    @classmethod
    def learn(
        cls,
        sequences: Iterable[AtomSequence],
    ) -> "ThreePassStream":
        material = [tuple(sequence) for sequence in sequences]
        pass_a = Crystallizer.learn(material)
        encoded = [pass_a.encode(sequence) for sequence in material]
        classes = DistributionalClasses.learn(encoded)
        class_sequences = [tuple(str(classes.get(unit)) for unit in sequence) for sequence in encoded]
        pass_c = Crystallizer.learn(class_sequences)
        model = cls(pass_a, classes, pass_c, SparsePredictor())
        for sequence in material:
            model._observe(sequence)
        return model

    def _observe(self, sequence: AtomSequence) -> None:
        encoded = self.pass_a.encode(sequence)
        class_atoms = tuple(str(self.classes.get(unit)) for unit in encoded)
        crystal_spans = self.pass_c.encode_with_spans(class_atoms)
        crystal_at_end = {end: unit for unit, _, end in crystal_spans}
        for index, following in enumerate(encoded[1:]):
            previous = encoded[index]
            self.predictor._add(self.predictor.exact, previous, following)
            self.predictor._add(self.predictor.by_class, self.classes.get(previous), following)
            if index in crystal_at_end:
                self.predictor._add(
                    self.predictor.by_crystal_class,
                    crystal_at_end[index],
                    following,
                )

    def update(self, sequences: Iterable[AtomSequence]) -> None:
        """Use existing units and add counts; merge rules are never retrained."""

        for sequence in sequences:
            self._observe(tuple(sequence))

    def evaluate(self, sequences: Iterable[AtomSequence]) -> dict[str, dict[str, float]]:
        totals = {mode: [0, 0, 0] for mode in ("A", "A+B", "A+B+C")}
        for sequence in sequences:
            encoded = self.pass_a.encode(tuple(sequence))
            class_atoms = tuple(str(self.classes.get(unit)) for unit in encoded)
            spans = self.pass_c.encode_with_spans(class_atoms)
            crystal_at_end = {end: unit for unit, _, end in spans}
            for index, following in enumerate(encoded[1:]):
                previous = encoded[index]
                unit_class = self.classes.get(previous)
                class_crystal = crystal_at_end.get(index, -previous - 1)
                for mode in totals:
                    predicted = self.predictor.predict(previous, unit_class, class_crystal, mode)
                    totals[mode][1] += 1
                    if predicted is not None:
                        totals[mode][2] += 1
                    if predicted == following:
                        totals[mode][0] += 1
        report: dict[str, dict[str, float]] = {}
        for mode, (correct, total, covered) in totals.items():
            report[mode] = {
                "accuracy": correct / total if total else 0.0,
                "coverage": covered / total if total else 0.0,
                "transitions": float(total),
            }
        return report

    def statistics(self) -> dict[str, int]:
        return {
            "units": len(self.pass_a.definitions),
            "merges": len(self.pass_a.rules),
            "classes": len(self.classes.class_counts),
            "class_crystal_units": len(self.pass_c.definitions),
            "exact_contexts": len(self.predictor.exact),
            "class_contexts": len(self.predictor.by_class),
        }
