"""Induce question roles and generate answers from versioned memory.

No token has a built-in meaning.  A hypothesis says which question captures
constrain a fact cell, which fact projection fills an answer slot, and which
history function is used.  Hypotheses survive only if they reproduce dialogue
answers; leave-one-out predictions determine their quality.
"""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, field, replace
from itertools import product
from typing import Iterable, Optional

from .history import (
    ORDERS,
    SELECTORS,
    Captures,
    SchemaStore,
    contains,
    join,
    order_selections,
    possible_connectors,
)
from .patterns import MinedPattern, Pattern, Slot, mine_patterns
from .types import Example, Fact, Prediction, Tokens


@dataclass(frozen=True)
class Source:
    kind: str
    fact_slot: int = -1
    question_slot: int = -1

    @classmethod
    def from_fact(cls, index: int) -> "Source":
        return cls(kind="fact", fact_slot=index)

    @classmethod
    def copy(cls, index: int) -> "Source":
        return cls(kind="copy", question_slot=index)


@dataclass
class Relation:
    question_pattern: Pattern
    answer_pattern: Pattern
    fact_pattern: Pattern
    value_slot: int
    selector: str
    constraints: tuple[tuple[int, int], ...]
    sources: tuple[Source, ...]
    store: SchemaStore = field(repr=False)
    choice: bool = False
    order: str = ORDERS[0]
    connectors: tuple[Tokens, ...] = ()
    empty_captures: Optional[tuple[Tokens, ...]] = None
    choice_map: dict[bool, Tokens] = field(default_factory=dict)
    selector_ambiguous: bool = False
    selector_variants: tuple["Relation", ...] = ()
    support: int = 0
    cv_correct: int = 0
    cv_total: int = 0

    @property
    def cv_score(self) -> float:
        return self.cv_correct / self.cv_total if self.cv_total else 0.0

    @property
    def confidence(self) -> float:
        total = self.support + self.cv_total
        if not total:
            return 0.0
        return (self.support + self.cv_correct) / total

    @property
    def complexity(self) -> int:
        return (
            len(self.constraints)
            + len(self.sources)
            + self.fact_pattern.slot_count
            + int(self.choice)
        )

    def quality(self) -> tuple[float, int, int, int]:
        return (
            self.cv_score,
            self.question_pattern.literal_count,
            self.support,
            -self.complexity,
        )

    def signature(self) -> str:
        mode = "choice" if self.choice else self.selector
        return "%s => %s | %s value={%d} %s" % (
            self.question_pattern.signature(),
            self.answer_pattern.signature(),
            self.fact_pattern.signature(),
            self.value_slot,
            mode,
        )


@dataclass(frozen=True)
class _BoundExample:
    example: Example
    question: Captures
    answer: Captures


class DialogueModel:
    def __init__(self, relations: Iterable[Relation], last_ordinal: int = 0) -> None:
        self.relations = list(relations)
        self.last_ordinal = last_ordinal
        stores: dict[tuple[object, int], SchemaStore] = {}
        for relation in self.relations:
            key = (relation.fact_pattern.parts, relation.value_slot)
            stores[key] = relation.store
        for store in stores.values():
            store.queries = 0
            store.candidate_visits = 0
        self.stores = stores
        self.calibrator: object | None = None
        self.relation_index: dict[str, set[int]] = {}
        literal_frequency: Counter[str] = Counter()
        for relation in self.relations:
            literal_frequency.update(relation.question_pattern.literals)
        unanchored: set[int] = set()
        for index, relation in enumerate(self.relations):
            literals = relation.question_pattern.literals
            if not literals:
                unanchored.add(index)
                continue
            anchor = min(literals, key=lambda atom: (literal_frequency[atom], atom))
            # Every full match contains its anchor.  Indexing only the rarest
            # anchor avoids activating every relation through a common mark.
            self.relation_index.setdefault(anchor, set()).add(index)
        self.unanchored_relations = unanchored
        self.relation_queries = 0
        self.relation_candidate_visits = 0
        self.fallback_queries = 0
        self.fallback_answers = 0

    @classmethod
    def learn(cls, facts: list[Fact], examples: list[Example]) -> "DialogueModel":
        if not facts or not examples:
            return cls([], max([item.ordinal for item in facts + examples], default=0))
        inducer = _Inducer(facts, examples)
        relations = inducer.induce()
        last = max([item.ordinal for item in facts + examples], default=0)
        return cls(relations, last)

    def add_fact(self, fact: Fact) -> int:
        """Incrementally update active cells; no pattern is retrained."""

        changed = sum(store.add(fact) for store in self.stores.values())
        self.last_ordinal = max(self.last_ordinal, fact.ordinal)
        return changed

    def answer(self, question: Tokens, ordinal: Optional[int] = None) -> Prediction:
        when = self.last_ordinal + 1 if ordinal is None else ordinal

        def collect(unordered: bool) -> list[tuple[Relation, Optional[Tokens]]]:
            candidate_ids = set(self.unanchored_relations)
            for atom in set(question):
                candidate_ids.update(self.relation_index.get(atom, set()))
            self.relation_queries += 1
            self.relation_candidate_visits += len(candidate_ids)
            found: list[tuple[Relation, Optional[Tokens]]] = []
            for index in sorted(candidate_ids):
                relation = self.relations[index]
                if unordered:
                    capture_options = relation.question_pattern.unordered_matches(question)
                else:
                    exact = relation.question_pattern.match(question)
                    capture_options = () if exact is None else (exact,)
                for captures in capture_options:
                    if relation.selector_ambiguous:
                        for variant in relation.selector_variants:
                            found.append(
                                (relation, _predict(variant, question, captures, when))
                            )
                    else:
                        found.append((relation, _predict(relation, question, captures, when)))
            return found

        predictions = collect(False)
        strategy = "ordered"
        if not predictions:
            # Reserve the weaker matcher for questions with no ordered match.
            strategy = "unordered_fallback"
            self.fallback_queries += 1
            predictions = collect(True)
        if not predictions:
            return Prediction(None, 0.0, "no_supported_relation", strategy=strategy)

        predictions.sort(
            key=lambda item: (
                tuple(-value for value in item[0].quality()),
                item[0].signature(),
            )
        )
        best = predictions[0][0]
        tied = [
            (relation, tokens)
            for relation, tokens in predictions
            if relation.quality() == best.quality()
        ]
        distinct = {tokens for _, tokens in tied}
        if len(distinct) > 1:
            reason = "selector_not_identified" if best.selector_ambiguous else "equal_hypotheses_disagree_or_abstain"
            return Prediction(
                None,
                0.0,
                reason,
                alternatives=tuple(sorted(tokens for tokens in distinct if tokens is not None)),
                strategy=strategy,
            )
        answer = next(iter(distinct))
        if answer is None:
            reason = "selector_not_identified" if best.selector_ambiguous else "best_hypotheses_abstain"
            return Prediction(None, 0.0, reason, best.signature(), strategy=strategy)
        if strategy == "unordered_fallback":
            # Full-fit support is not evidence for a newly permuted form.  Only
            # the relation's CV successes count, over the original total.
            confidence = (
                best.cv_correct / (best.support + best.cv_total)
                if best.support + best.cv_total else 0.0
            )
            self.fallback_answers += 1
            return Prediction(
                answer,
                confidence,
                "generated_unordered_fallback",
                best.signature(),
                strategy=strategy,
            )
        if best.selector_ambiguous:
            confidence = (
                best.cv_correct / (best.support + best.cv_total)
                if best.support + best.cv_total else 0.0
            )
            return Prediction(
                answer,
                confidence,
                "generated_selector_consensus",
                best.signature(),
                strategy=strategy,
            )
        confidence = best.confidence
        if self.calibrator is not None:
            confidence = self.calibrator.transform(confidence)  # type: ignore[attr-defined]
        return Prediction(answer, confidence, "generated", best.signature(), strategy=strategy)

    def statistics(self) -> dict[str, int | float]:
        queries = sum(store.queries for store in self.stores.values())
        visits = sum(store.candidate_visits for store in self.stores.values())
        return {
            "relations": len(self.relations),
            "active_schemas": len(self.stores),
            "cells": sum(len(store.cells) for store in self.stores.values()),
            "versions": sum(
                len(cell.versions)
                for store in self.stores.values()
                for cell in store.cells.values()
            ),
            "cell_queries": queries,
            "cell_candidate_visits": visits,
            "mean_cell_candidates": visits / queries if queries else 0.0,
            "relation_queries": self.relation_queries,
            "relation_candidate_visits": self.relation_candidate_visits,
            "fallback_queries": self.fallback_queries,
            "fallback_answers": self.fallback_answers,
            "mean_relation_candidates": (
                self.relation_candidate_visits / self.relation_queries
                if self.relation_queries else 0.0
            ),
        }


class _Inducer:
    def __init__(self, facts: list[Fact], examples: list[Example]) -> None:
        self.facts = sorted(facts, key=lambda item: item.ordinal)
        self.examples = examples
        self.question_patterns = mine_patterns(item.question for item in examples)
        self.fact_patterns = mine_patterns(item.tokens for item in facts)
        self._fact_matches: dict[tuple[object, ...], list[tuple[Fact, Captures]]] = {}
        self._stores: dict[tuple[tuple[object, ...], int], SchemaStore] = {}

    def matches_for(self, pattern: Pattern) -> list[tuple[Fact, Captures]]:
        key = pattern.parts
        if key not in self._fact_matches:
            found: list[tuple[Fact, Captures]] = []
            for fact in self.facts:
                captures = pattern.match(fact.tokens)
                if captures is not None:
                    found.append((fact, captures))
            self._fact_matches[key] = found
        return self._fact_matches[key]

    def store_for(self, pattern: Pattern, value_slot: int) -> SchemaStore:
        key = (pattern.parts, value_slot)
        if key not in self._stores:
            store = SchemaStore.create(pattern, value_slot)
            store.extend(self.facts)
            self._stores[key] = store
        return self._stores[key]

    def induce(self) -> list[Relation]:
        relations: list[Relation] = []
        explained: list[tuple[tuple[object, ...], set[int]]] = []
        ordered_questions = sorted(
            self.question_patterns,
            key=lambda item: (
                len(item.members),
                -item.pattern.literal_count,
                item.pattern.slot_count,
                item.pattern.signature(),
            ),
        )
        for mined_question in ordered_questions:
            indexed = [
                (index, self.examples[index])
                for index in mined_question.members
            ]
            question_examples = [example for _, example in indexed]
            if len(question_examples) < 2:
                continue
            answer_patterns = mine_patterns(
                (item.answer for item in question_examples),
                allow_all_slot=True,
                include_coarsenings=True,
            )
            explained_here: list[tuple[tuple[object, ...], set[int]]] = []
            for mined_answer in answer_patterns:
                removed: set[int] = set()
                for answer_parts, examples in explained:
                    if answer_parts != mined_answer.pattern.parts:
                        removed.update(examples)
                group = [
                    question_examples[index]
                    for index in mined_answer.members
                    if indexed[index][0] not in removed
                    and mined_question.pattern.match(question_examples[index].question) is not None
                ]
                bound = self._bind_group(
                    mined_question.pattern,
                    mined_answer.pattern,
                    group,
                )
                if len(bound) < 2:
                    continue
                candidates = self._candidates_for(
                    mined_question,
                    mined_answer,
                    bound,
                )
                if candidates:
                    best_quality = candidates[0].quality()
                    best = [
                        candidate for candidate in candidates
                        if candidate.quality() == best_quality
                    ]
                    relations.extend(best)
                    if (
                        all(candidate.cv_total and candidate.cv_correct == candidate.cv_total for candidate in best)
                        and not any(candidate.selector_ambiguous for candidate in best)
                    ):
                        # Explaining away: a fully validated narrower question
                        # pattern removes only the examples it actually explains.
                        explained_here.append(
                            (
                                mined_answer.pattern.parts,
                                {
                                    indexed[index][0]
                                    for index in mined_answer.members
                                    if indexed[index][0] not in removed
                                },
                            )
                        )
            explained.extend(explained_here)
        return relations

    def _bind_group(
        self,
        question: Pattern,
        answer: Pattern,
        examples: list[Example],
    ) -> list[_BoundExample]:
        bound: list[_BoundExample] = []
        for example in examples:
            question_captures = question.match(example.question)
            answer_captures = answer.match(example.answer)
            if question_captures is not None and answer_captures is not None:
                bound.append(_BoundExample(example, question_captures, answer_captures))
        return bound

    def _candidates_for(
        self,
        mined_question: MinedPattern,
        mined_answer: MinedPattern,
        group: list[_BoundExample],
    ) -> list[Relation]:
        question_pattern = mined_question.pattern
        answer_pattern = mined_answer.pattern
        candidates: list[Relation] = []
        for mined_fact in self.fact_patterns:
            fact_pattern = mined_fact.pattern
            matches = self.matches_for(fact_pattern)
            question_options, answer_options = self._evidence(
                fact_pattern,
                matches,
                group,
            )
            if not any(question_options):
                continue

            constraint_options: list[tuple[int, ...]] = []
            for question_slot in range(question_pattern.slot_count):
                constraint_options.append(tuple([-1] + sorted(question_options[question_slot])))
            answer_source_options: list[tuple[Source, ...]] = []
            for answer_slot in range(answer_pattern.slot_count):
                answer_source_options.append(tuple(answer_options[answer_slot]))

            for mapping in product(*constraint_options):
                active = [index for index in mapping if index >= 0]
                if not active or len(set(active)) != len(active):
                    continue
                constraints = tuple(
                    (question_slot, fact_slot)
                    for question_slot, fact_slot in enumerate(mapping)
                    if fact_slot >= 0
                )
                for value_slot in range(fact_pattern.slot_count):
                    store = self.store_for(fact_pattern, value_slot)
                    for selector in SELECTORS:
                        base = Relation(
                            question_pattern=question_pattern,
                            answer_pattern=answer_pattern,
                            fact_pattern=fact_pattern,
                            value_slot=value_slot,
                            selector=selector,
                            constraints=constraints,
                            sources=(),
                            store=store,
                        )
                        constrained_questions = {
                            question_slot for question_slot, _ in constraints
                        }
                        required_questions = set(range(question_pattern.slot_count))
                        if (
                            answer_pattern.slot_count == 1
                            and constrained_questions == required_questions
                        ):
                            # A choice has no copied answer source.  Leaving a
                            # variable question slot unused would silently
                            # discard part of the question's meaning.
                            choice = replace_choice(base)
                            fitted = self._fit_with_cv(choice, group)
                            if fitted is not None:
                                candidates.append(fitted)
                        if not answer_source_options or any(
                            not options for options in answer_source_options
                        ):
                            continue
                        for sources in product(*answer_source_options):
                            if not any(source.kind == "fact" for source in sources):
                                continue
                            copied_questions = {
                                source.question_slot
                                for source in sources
                                if source.kind == "copy"
                            }
                            if constrained_questions | copied_questions != required_questions:
                                continue
                            candidate = replace_sources(base, sources)
                            fitted = self._fit_with_cv(candidate, group)
                            if fitted is not None:
                                candidates.append(fitted)
        _mark_selector_ambiguity(candidates, group)
        return sorted(
            candidates,
            key=lambda relation: (
                tuple(-value for value in relation.quality()),
                relation.complexity,
                relation.signature(),
            ),
        )

    def _evidence(
        self,
        fact_pattern: Pattern,
        matches: list[tuple[Fact, Captures]],
        group: list[_BoundExample],
    ) -> tuple[list[set[int]], list[set[Source]]]:
        question_slots = group[0].question
        answer_slots = group[0].answer
        question_options: list[set[int]] = [set() for _ in question_slots]
        answer_options: list[set[Source]] = [set() for _ in answer_slots]
        for item in group:
            for fact, captures in matches:
                if fact.ordinal >= item.example.ordinal:
                    continue
                for question_slot, question_value in enumerate(item.question):
                    if not question_value:
                        continue
                    for fact_slot, fact_value in enumerate(captures):
                        if question_value == fact_value:
                            question_options[question_slot].add(fact_slot)
                for answer_slot, answer_value in enumerate(item.answer):
                    for fact_slot, fact_value in enumerate(captures):
                        if contains(answer_value, fact_value):
                            answer_options[answer_slot].add(Source.from_fact(fact_slot))
                    for question_slot, question_value in enumerate(item.question):
                        if contains(answer_value, question_value):
                            answer_options[answer_slot].add(Source.copy(question_slot))
        return question_options, answer_options

    def _fit_with_cv(
        self,
        base: Relation,
        group: list[_BoundExample],
    ) -> Optional[Relation]:
        fitted = _fit(base, group)
        if fitted is None:
            return None
        correct = 0
        for held_out in range(len(group)):
            training = [item for index, item in enumerate(group) if index != held_out]
            fold = _fit(base, training)
            predicted = None
            if fold is not None:
                item = group[held_out]
                predicted = _predict(
                    fold,
                    item.example.question,
                    item.question,
                    item.example.ordinal,
                )
            if predicted == group[held_out].example.answer:
                correct += 1
        fitted.support = len(group)
        fitted.cv_correct = correct
        fitted.cv_total = len(group)
        return fitted


def replace_choice(base: Relation) -> Relation:
    return Relation(
        question_pattern=base.question_pattern,
        answer_pattern=base.answer_pattern,
        fact_pattern=base.fact_pattern,
        value_slot=base.value_slot,
        selector=base.selector,
        constraints=base.constraints,
        sources=(),
        store=base.store,
        choice=True,
    )


def replace_sources(base: Relation, sources: tuple[Source, ...]) -> Relation:
    return Relation(
        question_pattern=base.question_pattern,
        answer_pattern=base.answer_pattern,
        fact_pattern=base.fact_pattern,
        value_slot=base.value_slot,
        selector=base.selector,
        constraints=base.constraints,
        sources=sources,
        store=base.store,
    )


def _mark_selector_ambiguity(
    candidates: list[Relation],
    group: list[_BoundExample],
) -> None:
    """Reject history choices that training evidence cannot distinguish."""

    families: dict[tuple[object, ...], list[Relation]] = {}
    for relation in candidates:
        key = (
            relation.question_pattern.parts,
            relation.answer_pattern.parts,
            relation.fact_pattern.parts,
            relation.value_slot,
            relation.constraints,
            relation.sources,
            relation.choice,
            id(relation.store),
        )
        families.setdefault(key, []).append(relation)
    for family in families.values():
        behaviors: dict[tuple[Optional[Tokens], ...], list[Relation]] = {}
        for relation in family:
            behavior = tuple(
                _predict(
                    relation,
                    item.example.question,
                    item.question,
                    item.example.ordinal,
                )
                for item in group
            )
            behaviors.setdefault(behavior, []).append(relation)
        for equivalent in behaviors.values():
            if len({relation.selector for relation in equivalent}) > 1:
                variants = tuple(
                    replace(relation, selector_ambiguous=False, selector_variants=())
                    for relation in equivalent
                )
                for relation in equivalent:
                    relation.selector_ambiguous = True
                    relation.selector_variants = variants


def _rows(
    relation: Relation,
    question_captures: Captures,
    before: int,
) -> list[tuple[Tokens, ...]]:
    selections = relation.store.select(
        relation.selector,
        before,
        relation.constraints,
        question_captures,
    )
    rows: list[tuple[Tokens, ...]] = []
    seen: set[tuple[Tokens, ...]] = set()
    for selection in order_selections(selections, relation.order):
        row: list[Tokens] = []
        for source in relation.sources:
            if source.kind == "copy":
                row.append(question_captures[source.question_slot])
            elif source.fact_slot == relation.value_slot:
                row.append(selection.value)
            else:
                row.append(relation.store.component(selection.cell, source.fact_slot))
        value = tuple(row)
        if value not in seen:
            seen.add(value)
            rows.append(value)
    return rows


def _fit(base: Relation, group: list[_BoundExample]) -> Optional[Relation]:
    if not group:
        return None
    if base.choice:
        mapping: dict[bool, Tokens] = {}
        for item in group:
            selected = base.store.select(
                base.selector,
                item.example.ordinal,
                base.constraints,
                item.question,
            )
            exists = bool(selected)
            value = item.answer[0]
            if exists in mapping and mapping[exists] != value:
                return None
            mapping[exists] = value
        base.order = ORDERS[0]
        base.choice_map = mapping
        return base

    for order in ORDERS:
        base.order = order
        base.empty_captures = None
        common: list[Optional[set[Tokens]]] = [None for _ in base.sources]
        empty: list[Optional[Tokens]] = [None for _ in base.sources]
        possible = True
        for item in group:
            rows = _rows(base, item.question, item.example.ordinal)
            if not rows:
                # Empty output is learned only when all empty observations use
                # the same answer captures.  It is not the same as no relation.
                for answer_slot, value in enumerate(item.answer):
                    if empty[answer_slot] is None:
                        empty[answer_slot] = value
                    elif empty[answer_slot] != value:
                        possible = False
                        break
                if not possible:
                    break
                continue
            for answer_slot in range(len(base.sources)):
                values = [row[answer_slot] for row in rows]
                options = possible_connectors(item.answer[answer_slot], values)
                if not options:
                    possible = False
                    break
                # With one value the connector is unobserved.  It must not
                # contradict a connector learned from a longer observed list.
                if len(values) > 1:
                    current = common[answer_slot]
                    common[answer_slot] = options if current is None else current & options
                    if not common[answer_slot]:
                        possible = False
                        break
            if not possible:
                break
        if possible:
            normalized = tuple(options if options is not None else {()} for options in common)
            if all(normalized):
                base.connectors = tuple(
                    min(options, key=lambda value: (len(value), value))
                    for options in normalized
                )
                if all(value is not None for value in empty):
                    base.empty_captures = tuple(value for value in empty if value is not None)
                return base
    return None


def _predict(
    relation: Relation,
    question: Tokens,
    captures: Captures,
    before: int,
) -> Optional[Tokens]:
    if relation.choice:
        selected = relation.store.select(
            relation.selector,
            before,
            relation.constraints,
            captures,
        )
        value = relation.choice_map.get(bool(selected))
        if value is None:
            return None
        return relation.answer_pattern.fill((value,))

    rows = _rows(relation, captures, before)
    if not rows:
        if (
            relation.empty_captures is not None
            and relation.store.has_evidence(before, relation.constraints, captures)
        ):
            return relation.answer_pattern.fill(relation.empty_captures)
        return None
    answer_captures: list[Tokens] = []
    for answer_slot, connector in enumerate(relation.connectors):
        values = [row[answer_slot] for row in rows]
        answer_captures.append(join(values, connector))
    return relation.answer_pattern.fill(tuple(answer_captures))
