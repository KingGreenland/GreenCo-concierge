"""Static inventory of HTTP routes, database tables, and worker surfaces.

This module parses source text only. It does not import application modules,
connect to services, execute SQL, start workers, or run project code. Test
references are evidence candidates, not proof of behavioral coverage.
"""
from __future__ import annotations

import ast
import re
from pathlib import Path

_EXCLUDED = {".git", ".venv", "venv", "__pycache__", "site-packages", "node_modules"}
_MAX_FILES = 5000
_MAX_TEXT_BYTES = 2_000_000
_ROUTE_RE = re.compile(r"^/")

def _files(root: Path, suffixes: set[str]) -> list[Path]:
    found = []
    for path in sorted(root.rglob("*")):
        if len(found) >= _MAX_FILES:
            break
        if not path.is_file() or path.is_symlink() or path.suffix.lower() not in suffixes:
            continue
        try:
            relative = path.relative_to(root)
        except ValueError:
            continue
        if any(part in _EXCLUDED for part in relative.parts):
            continue
        found.append(path)
    return found


def _read(path: Path) -> str | None:
    try:
        if path.stat().st_size > _MAX_TEXT_BYTES:
            return None
        return path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return None


def _route_literals(method: ast.FunctionDef) -> list[dict]:
    rows = []
    for node in ast.walk(method):
        if isinstance(node, ast.If) and isinstance(node.test, ast.Compare):
            test = node.test
            if isinstance(test.left, ast.Name) and test.left.id == "path":
                for operator, comparator in zip(test.ops, test.comparators):
                    if isinstance(operator, ast.Eq) and isinstance(comparator, ast.Constant):
                        value = comparator.value
                        if isinstance(value, str) and _ROUTE_RE.match(value):
                            rows.append({"path": value, "route_kind": "literal", "line": node.lineno})
                    elif isinstance(operator, ast.In) and isinstance(comparator, (ast.Set, ast.Tuple, ast.List)):
                        for element in comparator.elts:
                            if isinstance(element, ast.Constant) and isinstance(element.value, str) and _ROUTE_RE.match(element.value):
                                rows.append({"path": element.value, "route_kind": "literal", "line": node.lineno})
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
            if node.func.attr in {"fullmatch", "match"} and len(node.args) >= 2:
                pattern, target = node.args[0], node.args[1]
                if isinstance(pattern, ast.Constant) and isinstance(pattern.value, str) and isinstance(target, ast.Name) and target.id == "path":
                    rows.append({"path": pattern.value, "route_kind": "regex", "line": node.lineno})
    return rows


def discover_routes(root: Path) -> tuple[list[dict], list[str]]:
    app_path = root / "app.py"
    source = _read(app_path)
    if source is None:
        return [], ["app.py is missing, unreadable, or exceeds the static scan limit."]
    try:
        tree = ast.parse(source, filename="app.py")
    except SyntaxError as exc:
        return [], [f"app.py could not be parsed at line {exc.lineno or 0}."]
    routes = []
    for node in ast.walk(tree):
        if isinstance(node, ast.ClassDef):
            for method in node.body:
                if isinstance(method, ast.FunctionDef) and method.name in {"do_GET", "do_POST", "do_PUT", "do_DELETE", "do_PATCH"}:
                    for row in _route_literals(method):
                        routes.append({
                            "method": method.name[3:],
                            "path": row["path"],
                            "route_kind": row["route_kind"],
                            "handler": method.name,
                            "source": "app.py",
                            "line": row["line"],
                        })
    unique = {}
    for row in routes:
        unique[(row["method"], row["path"], row["route_kind"])] = row
    return sorted(unique.values(), key=lambda row: (row["method"], row["path"])), []


def discover_database_tables(root: Path) -> tuple[list[dict], list[str]]:
    files = _files(root, {".py", ".sql"})
    table_sources: dict[str, set[str]] = {}
    for path in files:
        relative = path.relative_to(root).as_posix()
        if relative.startswith(("tests/", "test/")) or path.name.startswith("test_"):
            continue
        source = _read(path)
        if source is None:
            continue
        for match in re.finditer(
            r"\bCREATE\s+TABLE\s+(?:IF\s+NOT\s+EXISTS\s+)?[\"'`]?([A-Za-z_][A-Za-z0-9_$.]*)",
            source,
            flags=re.IGNORECASE,
        ):
            name = match.group(1).split(".")[-1]
            table_sources.setdefault(name, set()).add(path.relative_to(root).as_posix())
    rows = [{"table": name, "definition_sources": sorted(sources)} for name, sources in sorted(table_sources.items())]
    errors = [] if rows else ["No CREATE TABLE definitions were discovered in Python or SQL source."]
    return rows, errors


def discover_worker_surfaces(root: Path) -> list[dict]:
    rows = []
    for path in _files(root, {".py"}):
        source = _read(path)
        if source is None:
            continue
        try:
            tree = ast.parse(source, filename=path.name)
        except SyntaxError:
            continue
        functions = [
            node.name for node in ast.walk(tree)
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
            and node.name in {"run_forever", "run_once", "process_job", "worker_loop", "scheduled_run"}
        ]
        name_match = re.search(r"worker|scheduler|cron|coordinator|job", path.stem, flags=re.IGNORECASE)
        if not name_match and not functions:
            continue
        rows.append({
            "module": path.relative_to(root).as_posix(),
            "worker_functions": sorted(set(functions)),
            "discovery_basis": "filename_and_or_worker_entrypoint",
        })
    return rows


def _test_sources(root: Path) -> list[tuple[str, str]]:
    rows = []
    for path in _files(root, {".py"}):
        relative = path.relative_to(root).as_posix()
        if not (relative.startswith("tests/") or relative.startswith("test/") or path.name.startswith("test_")):
            continue
        source = _read(path)
        if source is not None:
            rows.append((relative, source))
    return rows


def discover_runtime_surface_inventory(repository_root: str | Path) -> dict:
    root = Path(repository_root).resolve()
    if not root.is_dir() or root.is_symlink():
        raise ValueError("A real repository directory is required.")
    routes, route_errors = discover_routes(root)
    tables, table_errors = discover_database_tables(root)
    workers = discover_worker_surfaces(root)
    tests = _test_sources(root)

    for row in routes:
        token = row["path"]
        references = [name for name, source in tests if token in source]
        row["test_reference_count"] = len(references)
        row["test_reference_files"] = references[:5]
        row["test_reference_state"] = "static_reference_found" if references else "no_static_test_reference"
    for row in tables:
        token = row["table"]
        references = [name for name, source in tests if re.search(rf"\b{re.escape(token)}\b", source)]
        row["test_reference_count"] = len(references)
        row["test_reference_files"] = references[:5]
        row["test_reference_state"] = "static_reference_found" if references else "no_static_test_reference"
    for row in workers:
        stem = Path(row["module"]).stem
        references = [
            name for name, source in tests
            if row["module"] in source or re.search(rf"\b{re.escape(stem)}\b", source)
        ]
        row["test_reference_count"] = len(references)
        row["test_reference_files"] = references[:5]
        row["test_reference_state"] = "static_reference_found" if references else "no_static_test_reference"

    route_gaps = [row["path"] for row in routes if not row["test_reference_files"]]
    table_gaps = [row["table"] for row in tables if not row["test_reference_files"]]
    worker_gaps = [row["module"] for row in workers if not row["test_reference_files"]]
    errors = route_errors + table_errors
    return {
        "inventory_status": "complete" if not errors else "incomplete",
        "coverage_status": "static_references_complete" if not (route_gaps or table_gaps or worker_gaps) else "test_mapping_gaps",
        "routes": routes,
        "database_tables": tables,
        "worker_surfaces": workers,
        "counts": {
            "routes": len(routes),
            "database_tables": len(tables),
            "worker_surfaces": len(workers),
            "test_files_scanned": len(tests),
            "routes_without_static_test_reference": len(route_gaps),
            "tables_without_static_test_reference": len(table_gaps),
            "workers_without_static_test_reference": len(worker_gaps),
        },
        "coverage_gaps": {
            "routes": route_gaps[:500],
            "database_tables": table_gaps[:500],
            "worker_surfaces": worker_gaps[:500],
        },
        "errors": errors,
        "evidence_semantics": "Static filename/text references only; this does not prove test execution, behavioral coverage, runtime health, or integration success.",
        "safety": {
            "source_imported": False,
            "project_code_executed": False,
            "sql_executed": False,
            "network_accessed": False,
            "database_accessed": False,
            "workers_started": False,
            "repository_mutated": False,
        },
    }
