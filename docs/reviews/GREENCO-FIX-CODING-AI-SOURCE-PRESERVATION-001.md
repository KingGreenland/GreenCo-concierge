# Master Concierge Incident & Training Review
## Fix Coding AI — baseline training failure and corrective action

**Review status:** prepared on isolated development branch; awaiting Master/Coordinator ingestion and acknowledgement  
**Environment:** `feature/concierge-evolution-coordinator`  
**Affected component:** `fix_coding_ai.py`, called by `coordinator_training.py`  
**Exercise:** `fix_coding_ai_baseline_v1`  
**Production impact:** none intended; no production service or runtime was changed  
**External execution:** none; the synthetic sample was statically inspected, not executed

## 1. Executive finding

The first supervised training test failed because Fix Coding AI's input-normalization routine changed source code before reviewing it. The training sample deliberately ended with a newline, but the generic text-cleaning helper stripped leading and trailing whitespace, including that meaningful final newline. The analyzer then reported `MISSING_FINAL_NEWLINE`, a defect introduced by its own input handling rather than present in the submitted source.

The worker's result did not match the known answer key. The Master-side rubric correctly rejected the result. The test failure was not waived: source handling was corrected and a regression assertion was added.

This is a source-integrity defect: metadata cleanup must not be applied to source code when formatting is part of the input being analyzed.

## 2. What was assigned

The Coordinator's supervised exercise supplied a synthetic Python source sample containing four seeded issues:

1. `EMPTY_IMPLEMENTATION` — a function containing only `pass`.
2. `DYNAMIC_EVAL` — use of Python `eval()`, requiring security review.
3. `UNRESOLVED_MARKER` — a `TODO` marker left in the source.
4. `PROJECT_MANIFEST_MISSING` — no file manifest supplied, so cross-file completeness could not be assessed.

The expected answer key contains exactly those four finding codes. The sample was bounded and synthetic. The assignment prohibited executing the source, writing repository files, using production credentials, deploying, or publishing.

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

**Root cause:** source was subjected to metadata normalization that altered it.

**Failure classification:** worker implementation/input-contract defect, not a missing seeded-pattern detector.

## 4. Corrective change made

The generic `_clean()` call was replaced with source-specific validation. The corrected logic requires text, rejects empty source, enforces the existing maximum length, rejects unsupported control characters, and preserves the source string exactly—including final newline and indentation.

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

The `.strip()` call in the emptiness check does not replace or mutate `source`; it only checks whether the value contains any non-whitespace content.

## 5. Regression protection added

A regression assertion was added to `tests/test_fix_coding_ai.py`:

```python
self.assertFalse(any(
    x["code"] == "MISSING_FINAL_NEWLINE"
    for x in result["findings"]
))
```

This sits beside the existing assertion that the intentionally empty implementation is still detected. The test checks both sides: do not invent the newline finding, and do not lose the real seeded defect.

The dedicated coordinator training tests also cover:
- Synthetic/bounded fixture constraints.
- Master rubric pass for the complete answer key.
- Master rubric failure when a finding is missing.
- Unknown exercise IDs failing closed.
- Full static training assignment and Master review.
- Stable idempotency key and software-only training scope.

## 6. Investigation and repair actions

1. Retrieved the isolated-branch versions of `fix_coding_ai.py`, `coordinator_training.py`, `coordinator_work_orders.py`, and their tests.
2. Inspected the failed training test and Master-review output rather than marking it successful.
3. Traced the unexpected finding to the generic source-cleaning call.
4. Replaced metadata-style trimming with source-preserving validation.
5. Added a regression assertion for final-newline preservation.
6. Re-ran GitHub regression workflows. An intermediate run exposed an escaping error in the control-character allowlist; that was corrected too.
7. Re-ran workflow checks after the corrections.
8. Added the supervised training adapter, answer-key review, idempotent training assignment, and training documentation on the isolated branch.
9. Checked the isolated Render service and its logs. The service was live, but logs did not prove a real work-order claim and completion.
10. Attempted PostgreSQL inspection through Render. External access was blocked because the database IP allowlist was empty. No database allowlist or security setting was changed.

## 7. Master and Coordinator review duties

The Master should record whether:
- The root cause is correctly classified as source mutation during input validation.
- The source-preserving correction is appropriate.
- The regression test would catch recurrence.
- Additional tests are needed for tabs, CRLF, Unicode, and whitespace-only source.
- The worker should advance only to a separate repair exercise—not receive autonomous code-write or deployment authority.

The Coordinator should retain this report with the training record and route any disagreement or additional test requirement back to the software worker. The Master should not label the worker generally competent based on this narrow exercise.

## 8. Proven versus unproven

**Proven by checked automated tests:** the static review path detects the four seeded patterns; the Master rubric compares findings with the answer key; and regression protection covers the final-newline behavior.

**Not proven:** general AI learning, model-weight training, independent reasoning, safe code execution, program repair, successful live PostgreSQL queue processing, or autonomous production operation.

The worker is not certified to repair or deploy programs. The next stage should use a disposable workspace, a known-flawed program, allowlisted sandbox tests, regression checks, security review, and rollback evidence. The Master must independently review the proposed diff and test results.

## 9. Evidence locations

- `fix_coding_ai.py` — source-preserving validation.
- `coordinator_training.py` — assignment, worker invocation, Master rubric, and idempotent seed function.
- `coordinator_work_orders.py` — allow-listed dispatch and opt-in poller training hook.
- `tests/test_fix_coding_ai.py` — newline-preservation regression.
- `tests/test_coordinator_training.py` — training and Master-rubric tests.
- `docs/supervised-specialist-training.md` — training limits and process.

**Required status wording:** “Baseline static defect-detection exercise passed after a source-preservation bug was corrected. Review package prepared on the isolated branch. Live durable queue execution and repair competency remain unverified.”
