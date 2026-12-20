"""Reproducible source audit: real grep plus structural AST findings."""

from __future__ import annotations

import ast
import subprocess
import tempfile
from pathlib import Path


def grep_vocabulary(vocabulary: set[str], root: str | Path) -> list[str]:
    atoms = sorted(atom for atom in vocabulary if any(character.isalnum() for character in atom))
    if not atoms:
        return []
    root_path = Path(root)
    with tempfile.NamedTemporaryFile("w", encoding="utf-8") as patterns:
        for atom in atoms:
            patterns.write(atom + "\n")
        patterns.flush()
        process = subprocess.run(
            [
                "grep",
                "-R",
                "-n",
                "-F",
                "-w",
                "-f",
                patterns.name,
                "--include=*.py",
                str(root_path),
            ],
            capture_output=True,
            text=True,
            check=False,
        )
    if process.returncode not in (0, 1):
        raise RuntimeError(process.stderr)
    return sorted(line for line in process.stdout.splitlines() if line)


def structural_findings(root: str | Path) -> list[dict[str, object]]:
    findings: list[dict[str, object]] = []
    root_path = Path(root)
    paths = [root_path] if root_path.is_file() else sorted(root_path.rglob("*.py"))
    for path in paths:
        source = path.read_text(encoding="utf-8")
        tree = ast.parse(source, filename=str(path))
        for node in ast.walk(tree):
            kind = ""
            if isinstance(node, ast.Compare):
                if isinstance(node.left, ast.Call) and isinstance(node.left.func, ast.Name):
                    if node.left.func.id == "len" and any(
                        isinstance(comparator, ast.Constant)
                        and isinstance(comparator.value, (int, float))
                        for comparator in node.comparators
                    ):
                        kind = "numeric_length_comparison"
            if (
                isinstance(node, ast.Subscript)
                and isinstance(node.slice, ast.Constant)
                and isinstance(node.slice.value, int)
            ):
                kind = "constant_subscript"
            if kind:
                findings.append(
                    {
                        "kind": kind,
                        "file": str(path),
                        "line": node.lineno,
                        "source": source.splitlines()[node.lineno - 1].strip(),
                    }
                )
    return findings


def audit(vocabulary: set[str], root: str | Path) -> dict[str, object]:
    return {
        "grep_command": "grep -R -n -F -w -f <data-vocabulary> --include=*.py <source-root>",
        "language_token_hits": grep_vocabulary(vocabulary, root),
        "structural_findings": structural_findings(root),
    }
