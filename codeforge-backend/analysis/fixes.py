import ast
import difflib
import json
import os
import subprocess
import sys
import tempfile
from collections import Counter
from typing import Tuple

from .models import Issue


def get_issue_context(full_code: str, target_line: int) -> Tuple[str, int, int]:
    lines = full_code.splitlines(keepends=True)
    total_lines = len(lines)
    if total_lines == 0:
        return "", 1, 1

    try:
        tree = ast.parse(full_code)
        matches = [
            n for n in ast.walk(tree)
            if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))
            and n.lineno <= target_line <= getattr(n, "end_lineno", n.lineno)
        ]
        if matches:
            best = min(matches, key=lambda n: getattr(n, "end_lineno", n.lineno) - n.lineno)
            start_line = best.lineno
            end_line = getattr(best, "end_lineno", best.lineno)
            return "".join(lines[start_line - 1 : end_line]), start_line, end_line
    except Exception:
        pass

    start_line = max(1, target_line - 20)
    end_line = min(total_lines, start_line + 39)
    if end_line - start_line < 39:
        start_line = max(1, end_line - 39)
    return "".join(lines[start_line - 1 : end_line]), start_line, end_line


def splice_code(full_code: str, replacement: str, start_line: int, end_line: int) -> str:
    lines = full_code.splitlines(keepends=True)
    before = "".join(lines[: start_line - 1])
    after = "".join(lines[end_line:])
    clean = replacement.strip("\r\n")
    if clean:
        clean += "\n"
    return before + clean + after


def make_diff(old_code: str, new_code: str) -> str:
    return "\n".join(
        line for line in difflib.unified_diff(old_code.splitlines(), new_code.splitlines(), lineterm="")
        if line.startswith(("+", "-")) and not line.startswith(("+++", "---"))
    )


def _run_static_tools(code: str) -> Counter:
    rules = []
    with tempfile.TemporaryDirectory() as tmp:
        path = os.path.join(tmp, "code.py")
        with open(path, "w", encoding="utf-8") as f:
            f.write(code)

        try:
            p_ruff = subprocess.run(
                [sys.executable, "-m", "ruff", "check", path, "--output-format", "json"],
                capture_output=True, text=True, timeout=15,
            )
            for r in json.loads(p_ruff.stdout or "[]"):
                rules.append(r.get("code") or "SYNTAX")
        except Exception:
            pass

        try:
            p_bandit = subprocess.run(
                [sys.executable, "-m", "bandit", "-f", "json", "-q", path],
                capture_output=True, text=True, timeout=15,
            )
            for b in json.loads(p_bandit.stdout or "{}").get("results", []):
                rules.append(b.get("test_id"))
        except Exception:
            pass

    return Counter(rules)


def validate(issue: Issue, new_code: str) -> str:
    # ML findings are statistical, so they cannot be deterministically validated
    if issue.source.startswith("ML") or issue.rule == "ML-VULN":
        return "incomplete"

    try:
        compile(new_code, "<string>", "exec")
    except Exception:
        return "failed"

    old_counts = Counter(issue.analysis.issues.values_list("rule", flat=True))
    if issue.analysis.code:
        for r, c in _run_static_tools(issue.analysis.code).items():
            old_counts[r] = max(old_counts[r], c)
    new_counts = _run_static_tools(new_code)

    target_dropped = new_counts.get(issue.rule, 0) < old_counts.get(issue.rule, 0)
    no_new_issues = all(new_counts[r] <= old_counts.get(r, 0) for r in new_counts)
    return "validated" if (target_dropped and no_new_issues) else "failed"
