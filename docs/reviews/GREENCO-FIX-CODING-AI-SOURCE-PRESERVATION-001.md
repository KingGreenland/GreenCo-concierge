# Master Concierge Incident & Training Review
## Fix Coding AI — baseline training failure and corrective action

**Review status:** report prepared; awaiting Master/Coordinator ingestion and acknowledgement  
**Environment:** isolated development branch `feature/concierge-evolution-coordinator`  
**Affected component:** `fix_coding_ai.py`, called by `coordinator_training.py`  
**Exercise:** `fix_coding_ai_baseline_v1`  
**Production impact:** none identified; production service was not modified  
**External execution:** none; the synthetic sample was statically inspected, not executed

---

## 1. Executive finding

The first supervised training test failed because the Fix Coding AI's input-normalization routine changed the source code before reviewing it. The training sample deliberately ended with a newline, but the generic text-cleaning helper stripped leading and trailing whitespace—including that meaningful final newline. The analyzer then reported `MISSING_FINAL_NEWLINE`, a defect introduced by its own input handling rather than present in the submitted source.

The worker's result therefore did not match the known answer key. The Master-side rubric correctly rejected the result. The test failure was not silently waived: the source-handling code was corrected and a regression assertion was added.

This incident demonstrates a real limitation: a source-review tool must preserve source bytes/formatting where those details are part of the program being reviewed. General-purpose metadata cleanup must not be applied to source code.

## 2. What was assigned

The Coordinator's supervised exercise supplied a synthetic Python source sample containing four seeded issues:

1. `EMPTY_IMPLEMENTATION` — a function containing only `pass`.
2. `DYNAMIC_EVAL` — use of Python `eval()`, requiring security review.
3. `UNRESOLVED_MARKER` — a `TODO` marker left in the source.
4. `PROJECT_MANIFEST_MISSING` — no file manifest supplied, so cross-file completeness could not be assessed.

The expected answer key contains exactly those four finding codes. The sample was bounded and synthetic. The assignment explicitly prohibited executing the source, writing repository files, using production credentials, deploying, or publishing.

## 3. What failed and why

### Original behavior

The source was passed through the generic helper:

```python
source = _clean(payload.get("source"), "source", MAX_SOURCE_CHARS, required=True)
```

That helper is appropriate for short metadata fields such as titles and context: it calls `.strip()` to remove surrounding whitespace. It is not appropriate for source code because a trailing newline is meaningful input to this analyzer.

### Observable failure

- The fixture included a final newline.
- The generic cleaner removed it.
- The analyzer checked `source.endswith("\\n")`.
- The analyzer consequently emitted `MISSING_FINAL_NEWLINE`.
- The Master-side answer-key comparison saw an unexpected finding and failed the competency exercise.

**Root cause:** the source field used metadata normalization that altered the source under test.

**Failure classification:** worker implementation / input-contract defect, not a missing seeded-pattern detector.

## 4. Corrective change made

The generic `_clean()` call was replaced with source-specific validation. The corrected logic:

- Requires the source value to be a string.
- Rejects empty/whitespace-only source.
- Enforces the existing maximum source length.
- Rejects unsupported control characters.
- Preserves the source string exactly, including its final newline and indentation.

Corrected implementation:

```python
source = payload.get("source")
if not isinstance(source, str):
    raise FixCodingRequestError("source must be text.")
if not source.strip():
    raise FixCodingRequestError("source is required.")
if len(source) > MAX_SOURCE_CHARS:
    raise FixCodingRequestError("source exceeds the allowed length.")
if any((ord(ch) < 32 and ch not in "\\n\\r\\t") or ord(ch) == 127 for ch in source):
    raise FixCodingRequestError("source contains unsupported control characters.")
```

The use of `.strip()` in the emptiness check does not replace or mutate `source`; it only checks whether the source contains any non-whitespace content.

## 5. Regression protection added

A regression assertion was added to `tests/test_fix_coding_ai.py`:

```python
self.assertFalse(any(
    x["code"] == "MISSING_FINAL_NEWLINE"
    for x in result["findings"]
))
```

This is paired with the existing assertion that the intentionally empty implementation is still detected. The test therefore checks both sides: do not invent the newline finding, and do not lose the real seeded defect.

The dedicated coordinator training tests also check:
- The fixture remains synthetic and bounded.
- The Master rubric passes a complete expected finding set.
- The Master rubric fails when a finding is missing.
- Unknown exercise IDs fail closed.
- The end-to-end static training assignment returns a Master-reviewed pass.
- Automatic training intake uses a stable idempotency key and software-only scope.

## 6. What I did during the investigation and repair

1. Retrieved the isolated branch versions of `fix_coding_ai.py`, `coordinator_training.py`, `coordinator_work_orders.py`, and their tests.
2. Inspected the training test's Master-review failure rather than marking the run successful.
3. Traced the unexpected finding to the generic source-cleaning call.
4. Replaced metadata-style trimming with source-preserving validation.
5. Added a regression assertion for final-newline preservation.
6. Re-ran the GitHub regression workflow. An intermediate run exposed an escaping error in the control-character allowlist; that was corrected as well.
7. Re-ran the workflow checks after the corrections and checked the results.
8. Added the supervised training adapter, answer-key review, idempotent training assignment, and documentation on the isolated branch.
9. Checked the isolated Render service and its logs. The service was live, but the logs did not prove a real work-order claim and completion.
10. Attempted to inspect PostgreSQL through the Render connection. The database rejected external access because its IP allowlist was empty. No allowlist or security setting was changed.

## 7. Master Concierge review responsibilities

The Master should review this incident as a worker-quality failure and record:

- Whether the root cause is correctly classified as source mutation during input validation.
- Whether the source-preserving correction is appropriate.
- Whether the regression test would catch a recurrence.
- Whether additional tests are needed for tabs, carriage returns, CRLF line endings, Unicode, and whitespace-only source.
- Whether the worker should advance only to a separate repair exercise, not receive autonomous code-write or deployment authority.

The Coordinator should retain this report with the training record and route any disagreement or additional test requirement back to the software worker. The Master should not label the worker generally competent based on this one narrow exercise.

## 8. What this pass does—and does not—prove

**Proven by the checked automated tests:** the static review path detects the four seeded patterns, the Master rubric compares findings against the expected answer key, and the regression protects the specific final-newline behavior.

**Not proven:** general AI learning, model-weight training, independent reasoning, safe code execution, program repair, successful live PostgreSQL queue processing, or autonomous operation in production.

The worker is not yet certified to repair or deploy programs. The next stage should use a disposable workspace, known-flawed program, allowlisted test execution in a sandbox, regression checks, security review, and rollback evidence. The Master must independently review the proposed diff and test results.

## 9. Evidence locations

- `fix_coding_ai.py` — source-preserving validation.
- `coordinator_training.py` — assignment, worker invocation, Master rubric, and idempotent seed function.
- `tests/test_fix_coding_ai.py` — newline-preservation regression.
- `tests/test_coordinator_training.py` — supervised training and Master-rubric tests.
- `coordinator_work_orders.py` — allow-listed worker dispatch and opt-in poller training hook.
- `docs/supervised-specialist-training.md` — training limits and process.

**Required status wording:** “Baseline static defect-detection exercise passed after a source-preservation bug was corrected. Master review package prepared. Live durable queue execution and repair competency remain unverified.”
