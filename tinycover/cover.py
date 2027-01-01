"""Line and branch coverage, in the standard library, so the number can be argued with.

Line coverage answers "did this line run". Branch coverage answers the question
that matters more: for every `if`, `for`, `while` and `try`, did both ways
through it run? Neither answers "is the code right", and this module says so in
its report rather than letting a percentage imply it.
"""

from __future__ import annotations

import ast
import io
import os
import sys
from dataclasses import dataclass, field


@dataclass
class FileCoverage:
    path: str
    statements: set[int] = field(default_factory=set)
    executed: set[int] = field(default_factory=set)
    branches: list[tuple[int, str, set[int]]] = field(default_factory=list)

    @property
    def missing(self) -> list[int]:
        return sorted(self.statements - self.executed)

    @property
    def covered_branches(self) -> int:
        return sum(1 for _, _, lines in self.branches if lines & self.executed)

    @property
    def line_percent(self) -> float:
        if not self.statements:
            return 100.0
        return 100.0 * len(self.statements & self.executed) / len(self.statements)

    @property
    def branch_percent(self) -> float:
        if not self.branches:
            return 100.0
        return 100.0 * self.covered_branches / len(self.branches)


@dataclass
class Report:
    files: dict[str, FileCoverage] = field(default_factory=dict)
    failed_under: float | None = None
    threshold: float | None = None

    @property
    def line_percent(self) -> float:
        statements = sum(len(f.statements) for f in self.files.values())
        covered = sum(len(f.statements & f.executed) for f in self.files.values())
        return 100.0 if not statements else 100.0 * covered / statements

    @property
    def branch_percent(self) -> float:
        branches = sum(len(f.branches) for f in self.files.values())
        covered = sum(f.covered_branches for f in self.files.values())
        return 100.0 if not branches else 100.0 * covered / branches

    def text(self) -> str:
        lines = ["file                                  lines    branch   missing lines"]
        for path in sorted(self.files):
            coverage = self.files[path]
            missing = ", ".join(str(line) for line in coverage.missing[:12]) or "none"
            lines.append(
                f"{os.path.basename(path):<32} {coverage.line_percent:6.1f}%  {coverage.branch_percent:6.1f}%   {missing}"
            )
        lines.append(f"{'all files':<32} {self.line_percent:6.1f}%  {self.branch_percent:6.1f}%")
        return "\n".join(lines)


def _statements_and_branches(tree: ast.AST) -> tuple[set[int], list[tuple[int, str, set[int]]]]:
    """The lines that count as code, and the ways through every decision in them.

    Only the inside of functions is measured: a module's imports and docstrings
    run once, when it is first imported, usually before tracing starts, and they
    are not the behaviour anybody is asking about.
    """
    statements: set[int] = set()
    branches: list[tuple[int, str, set[int]]] = []

    def body_lines(body) -> set[int]:
        found: set[int] = set()
        for node in body:
            for child in ast.walk(node):
                if isinstance(child, ast.stmt):
                    found.add(child.lineno)
        return found

    def own_nodes(function):
        """The nodes of this function, not of the functions defined inside it."""
        stack = list(function.body)
        while stack:
            node = stack.pop()
            yield node
            for child in ast.iter_child_nodes(node):
                if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                    continue
                stack.append(child)

    for function in [n for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))]:
        for node in own_nodes(function):
            if isinstance(node, ast.stmt):
                statements.add(node.lineno)
            if isinstance(node, ast.If):
                branches.append((node.lineno, "then", body_lines(node.body)))
                if node.orelse:
                    branches.append((node.lineno, "else", body_lines(node.orelse)))
            elif isinstance(node, (ast.For, ast.While)):
                branches.append((node.lineno, "loop body", body_lines(node.body)))
                if node.orelse:
                    branches.append((node.lineno, "loop else", body_lines(node.orelse)))
            elif isinstance(node, ast.Try):
                branches.append((node.lineno, "try", body_lines(node.body)))
                for handler in node.handlers:
                    branches.append((node.lineno, "except", body_lines(handler.body)))

    unique = list({(line, kind, frozenset(lines)): (line, kind, set(lines)) for line, kind, lines in branches}.values())
    return statements, unique


class Coverage:
    """Trace the code that runs inside the `with` block, for the files you name."""

    def __init__(self, roots: list[str]):
        self.roots = [os.path.abspath(root) for root in roots]
        self.executed: dict[str, set[int]] = {}
        self._previous = None

    def _wanted(self, filename: str) -> bool:
        if not filename.endswith(".py"):
            return False
        absolute = os.path.abspath(filename)
        return any(absolute.startswith(root) for root in self.roots)

    def _trace(self, frame, event, arg):
        if event == "call":
            return self._trace if self._wanted(frame.f_code.co_filename) else None
        if event == "line":
            self.executed.setdefault(os.path.abspath(frame.f_code.co_filename), set()).add(frame.f_lineno)
        return self._trace

    def __enter__(self):
        self._previous = sys.gettrace()
        sys.settrace(self._trace)
        return self

    def __exit__(self, *exc_info):
        sys.settrace(self._previous)
        return False

    def report(self) -> Report:
        report = Report()
        for path, executed in self.executed.items():
            try:
                with io.open(path, encoding="utf-8") as handle:
                    tree = ast.parse(handle.read())
            except (OSError, SyntaxError):
                continue
            statements, branches = _statements_and_branches(tree)
            report.files[path] = FileCoverage(path=path, statements=statements, executed=set(executed), branches=branches)
        return report

    def check(self, minimum: float) -> Report:
        report = self.report()
        report.threshold = minimum
        report.failed_under = None if report.line_percent >= minimum else report.line_percent
        return report
