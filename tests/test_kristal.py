from __future__ import annotations

import unittest

from kristal.calibration import calibration_table
from kristal.history import SchemaStore
from kristal.model import KristalModel, evaluate_events, fit_calibrator
from kristal.patterns import Pattern, Slot, generalize
from kristal.stream import Crystallizer, ThreePassStream
from kristal.types import Fact

from tests.abstract import make_data, make_development


class PatternTests(unittest.TestCase):
    def test_variable_width_and_no_fixed_length(self) -> None:
        pattern = generalize(("A", "x", "Z"), ("A", "y", "Z"))
        self.assertEqual(pattern.match(("A", "new", "Z")), (("new",),))
        self.assertEqual(
            pattern.match(("A", "new", "extra", "Z")),
            (("new", "extra"),),
        )

    def test_adjacent_slots_remain_distinct_when_filled(self) -> None:
        pattern = generalize(("a", "x", "Z"), ("b", "y", "Z"))
        self.assertEqual(pattern.fill((("a",), ("x",))), ("a", "x", "Z"))
        self.assertNotEqual(pattern.fill((("a",), ("x",))), ("a", "a", "Z"))

    def test_list_slot_is_not_member_count(self) -> None:
        pattern = Pattern((Slot(0),))
        self.assertEqual(pattern.match(("a", "b", "c")), (("a", "b", "c"),))


class StreamTests(unittest.TestCase):
    def test_incremental_update_does_not_add_merge_rules(self) -> None:
        stream = ThreePassStream.learn((("a", "b", "a", "b"), ("a", "b", "c")))
        rules = len(stream.pass_a.rules)
        stream.update((("a", "b", "c"),))
        self.assertEqual(rules, len(stream.pass_a.rules))
        report = stream.evaluate((("a", "b", "c"),))
        self.assertEqual(set(report), {"A", "A+B", "A+B+C"})

    def test_crystal_round_trip(self) -> None:
        crystal = Crystallizer.learn((tuple("ababa"), tuple("abac")))
        for sequence in (tuple("ababa"), tuple("abac")):
            encoded = crystal.encode(sequence)
            decoded = tuple(atom for unit in encoded for atom in crystal.decode_unit(unit))
            self.assertEqual(sequence, decoded)


class SparseCellTests(unittest.TestCase):
    def test_hash_index_and_incremental_history(self) -> None:
        pattern = Pattern(("R", Slot(0), Slot(1)))
        store = SchemaStore.create(pattern, 1)
        store.add(Fact(("R", "a", "z"), 0))
        store.add(Fact(("R", "b", "z"), 1))
        store.add(Fact(("R", "a", "y"), 2))
        current = store.select("last", 3, ((0, 0),), (("a",),))
        previous = store.select("previous", 3, ((0, 0),), (("a",),))
        self.assertEqual([item.value for item in current], [("y",)])
        self.assertEqual([item.value for item in previous], [("z",)])
        self.assertEqual(store.candidate_visits, 2)
        store.add(Fact(("R", "c", "z"), 3))
        reverse = store.select("last", 4, ((0, 1),), (("z",),))
        self.assertEqual(len(reverse), 2)


class DialogueTests(unittest.TestCase):
    def run_corpus(self, alternate: bool = False) -> dict[str, object]:
        facts, examples, test_facts, test_examples = make_data(alternate)
        model = KristalModel.learn(facts, examples)
        self.assertGreater(len(model.dialogue.relations), 0)
        return evaluate_events(model, test_facts, test_examples)

    def test_unseen_combinations(self) -> None:
        report = self.run_corpus()
        rows = report["rows"]
        by_question = {row["question"]: row for row in rows}
        self.assertEqual(by_question[("C", "x00", "?")]["predicted"], ("c", "z02"))
        self.assertEqual(by_question[("H", "x01", "?")]["predicted"], ("h", "z00"))
        self.assertEqual(
            by_question[("I", "z02", "?")]["predicted"],
            ("i", "x00", "&", "x04", "&", "x05", "&", "x08"),
        )
        self.assertEqual(by_question[("P", "x04", "z02", "?")]["predicted"], ("y",))
        self.assertEqual(by_question[("P", "x04", "z01", "?")]["predicted"], ("n",))

    def test_calibration_uses_development_without_memory_leak(self) -> None:
        facts, examples, _, _ = make_data()
        development_facts, development_examples = make_development()
        model = KristalModel.learn(facts, examples)
        before = model.statistics()
        fit_calibrator(model, development_facts, development_examples)
        self.assertEqual(before, model.statistics())
        self.assertIsNotNone(model.dialogue.calibrator)

    def test_same_code_with_another_order(self) -> None:
        report = self.run_corpus(alternate=True)
        by_question = {row["question"]: row for row in report["rows"]}
        self.assertEqual(by_question[("?", "x01", "H")]["predicted"], ("z00", "h"))
        self.assertEqual(
            by_question[("?", "z02", "I")]["predicted"],
            ("x08", "&", "x05", "&", "x04", "&", "x00", "i"),
        )

    def test_missing_history_is_unknown_not_invented(self) -> None:
        report = self.run_corpus()
        row = next(row for row in report["rows"] if row["question"] == ("H", "x04", "?"))
        self.assertEqual(row["status"], "correct_rejection")


class CalibrationTests(unittest.TestCase):
    def test_monotonic_fit_and_raw_preservation(self) -> None:
        rows = calibration_table(((0.2, True), (0.4, False), (0.8, True)))
        fitted = [row["monotone_accuracy"] for row in rows]
        self.assertEqual(fitted, sorted(fitted))
        self.assertEqual(rows[0]["observed_accuracy"], 1.0)
        self.assertFalse(rows[0]["raw_monotonic"])


if __name__ == "__main__":
    unittest.main()
