"""Abstract data only: symbols carry no built-in meaning in the learner."""

from __future__ import annotations

from kristal.types import Example, Fact


def make_data(alternate_order: bool = False) -> tuple[list[Fact], list[Example], list[Fact], list[Example]]:
    facts: list[Fact] = []
    examples: list[Example] = []
    test_facts: list[Fact] = []
    test_examples: list[Example] = []
    clock = 0

    def arrange(tokens: tuple[str, ...]) -> tuple[str, ...]:
        return tuple(reversed(tokens)) if alternate_order else tokens

    def fact(target: list[Fact], owner: str, value: str) -> None:
        nonlocal clock
        target.append(Fact(arrange(("R", owner, value)), clock, "s", "f%d" % clock))
        clock += 1

    def qa(
        target: list[Example],
        question: tuple[str, ...],
        answer: tuple[str, ...],
        answerable: bool = True,
    ) -> None:
        nonlocal clock
        target.append(
            Example(
                arrange(question),
                arrange(answer),
                clock,
                "s",
                "q%d" % clock,
                answerable,
            )
        )
        clock += 1

    initial = (
        ("x00", "z00"),
        ("x01", "z00"),
        ("x02", "z01"),
        ("x03", "z01"),
        ("x04", "z02"),
        ("x05", "z02"),
        ("x06", "z03"),
        ("x07", "z03"),
        ("x09", "z06"),
        ("x10", "z09"),
    )
    for owner, value in initial:
        fact(facts, owner, value)
    for owner, value in (
        ("x00", "z02"),
        ("x03", "z04"),
        ("x06", "z00"),
        ("x09", "z07"),
        ("x09", "z08"),
        ("x10", "z09"),
        ("x10", "z10"),
    ):
        fact(facts, owner, value)

    for owner, value in (
        ("x01", "z00"),
        ("x02", "z01"),
        ("x04", "z02"),
        ("x07", "z03"),
        ("x00", "z02"),
        ("x03", "z04"),
        ("x06", "z00"),
        ("x09", "z08"),
        ("x10", "z10"),
    ):
        qa(examples, ("C", owner, "?"), ("c", value))
    for owner, value in (
        ("x00", "z00"),
        ("x03", "z01"),
        ("x06", "z03"),
        ("x09", "z07"),
    ):
        qa(examples, ("H", owner, "?"), ("h", value))
    for value, owners in (
        ("z02", ("x00", "x04", "x05")),
        ("z01", ("x02",)),
        ("z00", ("x01", "x06")),
        ("z03", ("x07",)),
    ):
        answer: list[str] = ["i"]
        for index, owner in enumerate(owners):
            if index:
                answer.append("&")
            answer.append(owner)
        qa(examples, ("I", value, "?"), tuple(answer))
    for owner, value, answer_token in (
        ("x01", "z00", "y"),
        ("x01", "z01", "n"),
        ("x00", "z02", "y"),
        ("x00", "z00", "n"),
        ("x03", "z04", "y"),
        ("x03", "z01", "n"),
    ):
        qa(examples, ("P", owner, value, "?"), (answer_token,))

    # These events are a later, unseen timeline.  Their answers are never
    # presented to induction or calibration.
    fact(test_facts, "x08", "z02")
    fact(test_facts, "x01", "z05")
    for owner, value in (("x00", "z02"), ("x06", "z00"), ("x03", "z04")):
        qa(test_examples, ("C", owner, "?"), ("c", value))
    qa(test_examples, ("H", "x01", "?"), ("h", "z00"))
    qa(test_examples, ("I", "z02", "?"), ("i", "x00", "&", "x04", "&", "x05", "&", "x08"))
    qa(test_examples, ("I", "z04", "?"), ("i", "x03"))
    qa(test_examples, ("I", "z05", "?"), ("i", "x01"))
    qa(test_examples, ("I", "z00", "?"), ("i", "x06"))
    qa(test_examples, ("P", "x04", "z02", "?"), ("y",))
    qa(test_examples, ("P", "x04", "z01", "?"), ("n",))
    qa(test_examples, ("H", "x04", "?"), (), answerable=False)
    qa(test_examples, ("C", "x99", "?"), (), answerable=False)
    return facts, examples, test_facts, test_examples


def make_development(alternate_order: bool = False) -> tuple[list[Fact], list[Example]]:
    """A third timeline used only for confidence fitting, never final scoring."""

    clock = 0
    facts: list[Fact] = []
    examples: list[Example] = []

    def arrange(tokens: tuple[str, ...]) -> tuple[str, ...]:
        return tuple(reversed(tokens)) if alternate_order else tokens

    def add_fact(owner: str, value: str) -> None:
        nonlocal clock
        facts.append(Fact(arrange(("R", owner, value)), clock, "d", "df%d" % clock))
        clock += 1

    def add_qa(
        question: tuple[str, ...],
        answer: tuple[str, ...] = (),
        answerable: bool = True,
    ) -> None:
        nonlocal clock
        examples.append(
            Example(
                arrange(question),
                arrange(answer),
                clock,
                "d",
                "dq%d" % clock,
                answerable,
            )
        )
        clock += 1

    add_fact("x11", "z11")
    add_fact("x11", "z12")
    add_fact("x12", "z13")
    add_qa(("C", "x11", "?"), ("c", "z12"))
    add_qa(("H", "x11", "?"), ("h", "z11"))
    add_qa(("I", "z12", "?"), ("i", "x11"))
    add_qa(("P", "x12", "z13", "?"), ("y",))
    add_qa(("P", "x12", "z14", "?"), ("n",))
    add_qa(("C", "x98", "?"), answerable=False)
    add_qa(("H", "x12", "?"), answerable=False)
    return facts, examples
