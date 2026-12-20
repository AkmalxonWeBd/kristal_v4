#!/usr/bin/env python3
"""Compare raw JSONL predictions with the independently written key."""

from __future__ import annotations

import json
import sys
from pathlib import Path


def main() -> None:
    raw_path, key_path, output_path = sys.argv[1:4]
    raw = {
        row["id"]: row
        for row in map(json.loads, Path(raw_path).read_text(encoding="utf-8").splitlines())
    }
    key = json.loads(Path(key_path).read_text(encoding="utf-8"))["answers"]
    lines = ["| question | key | raw code answer | verdict |", "|---|---|---|---|"]
    mismatches: list[str] = []
    for expected in key:
        identifier = expected["id"]
        row = raw[identifier]
        question = " ".join(row["question"])
        wanted = expected["expected"]
        produced = row["predicted"]
        verdict = "correct" if produced == wanted else "wrong"
        if produced != wanted:
            mismatches.append(identifier)
        lines.append(
            "| %s | %s | %s | %s |"
            % (
                question,
                json.dumps(wanted, ensure_ascii=False),
                json.dumps(produced, ensure_ascii=False),
                verdict,
            )
        )
    missing = sorted(set(raw) - {item["id"] for item in key})
    if missing:
        mismatches.extend(missing)
    lines.append("")
    lines.append("mismatches=" + json.dumps(mismatches))
    Path(output_path).write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps({"rows": len(key), "mismatches": mismatches}))


if __name__ == "__main__":
    main()
