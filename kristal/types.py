"""Shared, language-neutral data types for Kristal-oqim."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional

Atom = str
Tokens = tuple[Atom, ...]


@dataclass(frozen=True)
class Fact:
    tokens: Tokens
    ordinal: int
    section: str = ""
    external_id: str = ""


@dataclass(frozen=True)
class Example:
    question: Tokens
    answer: Tokens
    ordinal: int
    section: str = ""
    external_id: str = ""
    answerable: bool = True


@dataclass(frozen=True)
class Prediction:
    tokens: Optional[Tokens]
    confidence: float
    reason: str
    relation: str = ""
    alternatives: tuple[Tokens, ...] = field(default_factory=tuple)
    strategy: str = "ordered"

    @property
    def known(self) -> bool:
        return self.tokens is not None
