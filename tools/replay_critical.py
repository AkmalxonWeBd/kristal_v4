#!/usr/bin/env python3
"""Print held-out predictions as raw JSON Lines; never alter the answers."""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from kristal.io import read_jsonl
from kristal.model import KristalModel, evaluate_events
import pickle


def main() -> None:
    model_path, data_path = sys.argv[1], sys.argv[2]
    with Path(model_path).open("rb") as source:
        model = pickle.load(source)
    if not isinstance(model, KristalModel):
        raise TypeError("unexpected model")
    facts, examples = read_jsonl(data_path)
    report = evaluate_events(model, facts, examples)
    for row in report["rows"]:  # type: ignore[index]
        print(json.dumps(row, ensure_ascii=False, separators=(",", ":")))


if __name__ == "__main__":
    main()
