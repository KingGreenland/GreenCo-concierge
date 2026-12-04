# GreenCo Program Optimizer

The Program Optimizer is a dependency-free, read-only Python static-analysis utility.

## What it checks

- Repeated function bodies that may be consolidated
- Imports that appear unused
- Oversized Python modules
- Oversized functions
- Functions with elevated approximate cyclomatic complexity
- Python syntax/read errors that require manual inspection

It skips common virtual-environment, cache, build, distribution and dependency directories. The complexity score is a lightweight heuristic, not a formal quality or security rating.

## Run it

From the repository root:

```bash
python program_optimizer.py .
```

Machine-readable report:

```bash
python program_optimizer.py . --json
```

Customize thresholds:

```bash
python program_optimizer.py . --max-file-lines 700 --max-function-lines 65 --complexity-threshold 10
```

Exit status is 0 for a completed scan, 1 when source files could not be parsed/read, and 2 for invalid arguments or a missing project directory.

## Import it into another GreenCo module

```python
from program_optimizer import analyze_project, format_text_report

report = analyze_project("./customer_project")
print(format_text_report(report))
```

The returned report is JSON-serializable and includes explicit safety metadata.

## Safety and limitations

- The optimizer does not modify, delete, format, execute, or install project files.
- It does not access the network or invoke external services.
- An apparent unused import may be required for plugin registration, decorators, runtime side effects, or dynamic loading. Review before removal.
- Matching function bodies are candidates for review, not proof that the functions are interchangeable. Names, signatures, decorators, closure state, module globals and side effects can make apparently similar code behave differently.
- Do not apply suggested refactors automatically to authentication, payment, tenant-isolation, cryptography, safety, industrial-control, or other critical modules.
- Run the full regression and security checks after every accepted optimization.

This first release is an analysis engine. Automatic source rewriting is intentionally not included.
