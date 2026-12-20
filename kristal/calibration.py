"""Honest confidence diagnostics with monotonic calibration fitted out of sample."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, Optional


@dataclass
class _Block:
    start: float
    end: float
    weight: float
    total: float

    @property
    def mean(self) -> float:
        return self.total / self.weight


@dataclass
class MonotoneCalibrator:
    """Weighted pool-adjacent-violators regression.

    No interval count or target confidence is chosen manually.  Blocks are
    merged only when observations violate monotonicity.
    """

    blocks: list[_Block]

    @classmethod
    def fit(cls, samples: Iterable[tuple[float, bool]]) -> "MonotoneCalibrator":
        ordered = sorted((float(score), float(correct)) for score, correct in samples)
        blocks: list[_Block] = []
        for score, correct in ordered:
            blocks.append(_Block(score, score, 1.0, correct))
            while len(blocks) > 1 and blocks[-2].mean > blocks[-1].mean:
                right = blocks.pop()
                left = blocks.pop()
                blocks.append(
                    _Block(
                        left.start,
                        right.end,
                        left.weight + right.weight,
                        left.total + right.total,
                    )
                )
        return cls(blocks)

    def transform(self, score: float) -> float:
        if not self.blocks:
            return 0.0
        for block in self.blocks:
            if score <= block.end:
                return block.mean
        return self.blocks[-1].mean


def _fit_blocks(groups: list[dict[str, float]]) -> list[_Block]:
    blocks: list[_Block] = []
    for group in groups:
        blocks.append(
            _Block(
                group["confidence"],
                group["confidence"],
                group["count"],
                group["correct"],
            )
        )
        while len(blocks) > 1 and blocks[-2].mean > blocks[-1].mean:
            right = blocks.pop()
            left = blocks.pop()
            blocks.append(
                _Block(
                    left.start,
                    right.end,
                    left.weight + right.weight,
                    left.total + right.total,
                )
            )
    return blocks


def calibration_table(samples: Iterable[tuple[float, bool]]) -> list[dict[str, float | bool]]:
    """One empirical row per observed score, plus a monotonic fitted column.

    Raw empirical accuracy is never silently altered.  ``monotone_accuracy`` is
    explicitly identified as the PAVA fit and is monotonic by construction.
    """

    grouped: dict[float, list[float]] = {}
    for score, correct in samples:
        group = grouped.setdefault(float(score), [0.0, 0.0])
        group[0] += 1.0
        group[1] += float(correct)
    groups = [
        {"confidence": score, "count": values[0], "correct": values[1]}
        for score, values in sorted(grouped.items())
    ]
    blocks = _fit_blocks(groups)
    rows: list[dict[str, float | bool]] = []
    for group in groups:
        block = next(
            block for block in blocks
            if block.start <= group["confidence"] <= block.end
        )
        rows.append(
            {
                "confidence": group["confidence"],
                "count": group["count"],
                "observed_accuracy": group["correct"] / group["count"],
                "monotone_accuracy": block.mean,
                "raw_monotonic": True,
            }
        )
    monotonic = all(
        rows[index]["observed_accuracy"] <= rows[index + 1]["observed_accuracy"]
        for index in range(len(rows) - 1)
    )
    for row in rows:
        row["raw_monotonic"] = monotonic
    return rows
