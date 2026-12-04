"""Conservative Python project optimizer.

This module performs static analysis and produces actionable optimization findings.
It never rewrites, deletes, or executes project source code.

Public API:
    analyze_project(path, **options) -> dict
    format_text_report(report) -> str

CLI:
    python program_optimizer.py ./project
    python program_optimizer.py ./project --json
"""
from __future__ import annotations

import argparse
import ast
import hashlib
import json
import os
from pathlib import Path
import sys
from typing import Any, Iterable

DEFAULT_EXCLUDED_DIRS = {
    ".git", ".hg", ".svn", ".venv", "venv", "env", "__pycache__",
    ".mypy_cache", ".pytest_cache", ".tox", "node_modules", "build",
    "dist", "site-packages",
}


class _NameCollector(ast.NodeVisitor):
    def __init__(self) -> None:
        self.names: set[str] = set()

    def visit_Name(self, node: ast.Name) -> None:
        self.names.add(node.id)


class _ComplexityCounter(ast.NodeVisitor):
    """A lightweight, explainable cyclomatic-complexity approximation."""

    def __init__(self) -> None:
        self.score = 1

    def visit_If(self, node: ast.If) -> None:
        self.score += 1
        self.generic_visit(node)

    def visit_For(self, node: ast.For) -> None:
        self.score += 1
        self.generic_visit(node)

    def visit_AsyncFor(self, node: ast.AsyncFor) -> None:
        self.score += 1
        self.generic_visit(node)

    def visit_While(self, node: ast.While) -> None:
        self.score += 1
        self.generic_visit(node)

    def visit_IfExp(self, node: ast.IfExp) -> None:
        self.score += 1
        self.generic_visit(node)

    def visit_ExceptHandler(self, node: ast.ExceptHandler) -> None:
        self.score += 1
        self.generic_visit(node)

    def visit_comprehension(self, node: ast.comprehension) -> None:
        self.score += 1
        self.score += sum(1 for condition in node.ifs)
        self.generic_visit(node)

    def visit_BoolOp(self, node: ast.BoolOp) -> None:
        self.score += max(0, len(node.values) - 1)
        self.generic_visit(node)


def _iter_python_files(root: Path, excluded_dirs: set[str]) -> Iterable[Path]:
    for current, dirs, files in os.walk(root, followlinks=False):
        dirs[:] = sorted(
            name for name in dirs
            if name not in excluded_dirs and not (Path(current) / name).is_symlink()
        )
        for filename in sorted(files):
            candidate = Path(current) / filename
            if candidate.suffix == ".py" and not candidate.is_symlink():
                yield candidate


def _relative(path: Path, root: Path) -> str:
    return path.relative_to(root).as_posix()


def _function_records(tree: ast.AST, relative_path: str) -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    for node in ast.walk(tree):
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        # Ignore docstrings and source locations so equivalent bodies compare equally.
        body = list(node.body)
        if body and isinstance(body[0], ast.Expr) and isinstance(
            body[0].value, (ast.Str, ast.Constant)
        ) and isinstance(getattr(body[0].value, "value", None), str):
            body = body[1:]
        normalized = ast.dump(ast.Module(body=body, type_ignores=[]), include_attributes=False)
        digest = hashlib.sha256(normalized.encode("utf-8")).hexdigest()
        counter = _ComplexityCounter()
        counter.visit(node)
        end_line = getattr(node, "end_lineno", node.lineno)
        records.append({
            "name": node.name,
            "path": relative_path,
            "line": node.lineno,
            "lines": max(1, end_line - node.lineno + 1),
            "complexity": counter.score,
            "fingerprint": digest,
        })
    return records


def _unused_imports(tree: ast.AST) -> list[dict[str, Any]]:
    collector = _NameCollector()
    collector.visit(tree)
    used = collector.names
    findings: list[dict[str, Any]] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                bound_name = alias.asname or alias.name.split(".", 1)[0]
                if bound_name not in used:
                    findings.append({
                        "name": bound_name, "module": alias.name,
                        "line": node.lineno,
                    })
        elif isinstance(node, ast.ImportFrom):
            for alias in node.names:
                if alias.name == "*":
                    continue
                bound_name = alias.asname or alias.name
                if bound_name not in used:
                    findings.append({
                        "name": bound_name,
                        "module": "." * node.level + (node.module or ""),
                        "line": node.lineno,
                    })
    return findings


def analyze_project(
    project_path: str | os.PathLike[str],
    *,
    max_file_lines: int = 800,
    max_function_lines: int = 80,
    complexity_threshold: int = 12,
    excluded_dirs: Iterable[str] | None = None,
) -> dict[str, Any]:
    """Analyze Python files under a directory without modifying or executing them."""
    root = Path(project_path).expanduser().resolve()
    if not root.exists() or not root.is_dir():
        raise ValueError(f"Project path is not an existing directory: {root}")
    if min(max_file_lines, max_function_lines, complexity_threshold) < 1:
        raise ValueError("All thresholds must be positive integers")

    ignored = set(DEFAULT_EXCLUDED_DIRS)
    if excluded_dirs:
        ignored.update(excluded_dirs)

    files_scanned = 0
    parse_errors: list[dict[str, Any]] = []
    findings: list[dict[str, Any]] = []
    functions: list[dict[str, Any]] = []
    fingerprint_groups: dict[str, list[dict[str, Any]]] = {}

    for path in _iter_python_files(root, ignored):
        relative = _relative(path, root)
        try:
            source = path.read_text(encoding="utf-8")
        except (OSError, UnicodeError) as exc:
            parse_errors.append({"path": relative, "error": str(exc)})
            continue

        files_scanned += 1
        line_count = len(source.splitlines())
        if line_count > max_file_lines:
            findings.append({
                "type": "large_module", "severity": "medium", "path": relative,
                "line": 1, "metric": line_count, "threshold": max_file_lines,
                "message": "Consider splitting this module by responsibility.",
            })
        try:
            tree = ast.parse(source, filename=relative)
        except SyntaxError as exc:
            parse_errors.append({
                "path": relative, "line": exc.lineno, "error": exc.msg,
            })
            continue

        for item in _function_records(tree, relative):
            functions.append(item)
            if item["lines"] > max_function_lines:
                findings.append({
                    "type": "large_function", "severity": "medium",
                    "path": relative, "line": item["line"],
                    "name": item["name"], "metric": item["lines"],
                    "threshold": max_function_lines,
                    "message": "Consider extracting cohesive helper functions.",
                })
            if item["complexity"] > complexity_threshold:
                findings.append({
                    "type": "high_complexity", "severity": "high",
                    "path": relative, "line": item["line"],
                    "name": item["name"], "metric": item["complexity"],
                    "threshold": complexity_threshold,
                    "message": "Consider simplifying branches or separating decision logic.",
                })
            # Empty and trivial bodies are common and not useful duplicate targets.
            if item["lines"] >= 3:
                fingerprint_groups.setdefault(item["fingerprint"], []).append(item)

        for unused in _unused_imports(tree):
            findings.append({
                "type": "unused_import", "severity": "low", "path": relative,
                "line": unused["line"], "name": unused["name"],
                "module": unused["module"],
                "message": "Review whether this import is still required.",
            })

    for group in fingerprint_groups.values():
        unique_locations = {(item["path"], item["line"]) for item in group}
        if len(unique_locations) > 1:
            locations = sorted(
                group, key=lambda item: (item["path"], item["line"])
            )
            findings.append({
                "type": "duplicate_function_body", "severity": "medium",
                "locations": [
                    {"path": item["path"], "name": item["name"], "line": item["line"]}
                    for item in locations
                ],
                "message": "Review whether these function bodies can share one implementation.",
            })

    findings.sort(key=lambda item: (
        {"high": 0, "medium": 1, "low": 2}.get(item.get("severity"), 3),
        item.get("path", ""),
        item.get("line", 0),
        item["type"],
    ))
    return {
        "optimizer": "GreenCo Program Optimizer",
        "version": "1.0.0",
        "project_path": str(root),
        "files_scanned": files_scanned,
        "functions_scanned": len(functions),
        "finding_count": len(findings),
        "parse_error_count": len(parse_errors),
        "findings": findings,
        "parse_errors": parse_errors,
        "safety": {
            "source_modified": False,
            "source_executed": False,
            "network_access": False,
            "automatic_fixes": False,
        },
    }


def format_text_report(report: dict[str, Any]) -> str:
    lines = [
        f"{report['optimizer']} v{report['version']}",
        f"Project: {report['project_path']}",
        f"Files scanned: {report['files_scanned']} | "
        f"Functions scanned: {report['functions_scanned']}",
        f"Findings: {report['finding_count']} | "
        f"Parse/read errors: {report['parse_error_count']}",
        "",
    ]
    if not report["findings"]:
        lines.append("No optimization findings at the configured thresholds.")
    for finding in report["findings"]:
        location = finding.get("path", "")
        if finding.get("line"):
            location += f":{finding['line']}"
        if finding.get("name"):
            location += f" ({finding['name']})"
        lines.append(
            f"[{finding.get('severity', 'info').upper()}] "
            f"{finding['type']} {location} — {finding['message']}"
        )
        if finding.get("locations"):
            for item in finding["locations"]:
                lines.append(
                    f"    {item['path']}:{item['line']} ({item['name']})"
                )
    if report["parse_errors"]:
        lines.append("")
        lines.append("Files requiring manual inspection:")
        for error in report["parse_errors"]:
            lines.append(
                f"  {error['path']}: {error.get('error', 'read error')}"
            )
    lines.extend([
        "",
        "Safety: analysis only; no source files were changed or executed.",
    ])
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Analyze a Python project for conservative optimization opportunities."
    )
    parser.add_argument("project_path", help="Directory containing the project")
    parser.add_argument("--json", action="store_true", help="Print machine-readable JSON")
    parser.add_argument("--max-file-lines", type=int, default=800)
    parser.add_argument("--max-function-lines", type=int, default=80)
    parser.add_argument("--complexity-threshold", type=int, default=12)
    args = parser.parse_args(argv)
    try:
        report = analyze_project(
            args.project_path,
            max_file_lines=args.max_file_lines,
            max_function_lines=args.max_function_lines,
            complexity_threshold=args.complexity_threshold,
        )
    except (ValueError, OSError) as exc:
        print(f"Optimizer error: {exc}", file=sys.stderr)
        return 2
    print(
        json.dumps(report, indent=2, sort_keys=True)
        if args.json else format_text_report(report)
    )
    return 1 if report["parse_error_count"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
