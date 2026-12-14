# HARNESS-RUNTIME-002 — Developer questions (step C)

## HR2-C-7T — Plan section 6 item 7: truncated-transcript rejection has no implementing tool

- Role and stage: Developer, step C (P5 validators, P6 tests).
- Requirement: plan section 6 item 7 (Capture) requires that a verbatim capture hash equals its source, that a truncated transcript marker is rejected, and that leaking Reviewer text blocks capture.
- What is met: the verbatim hash rule (`guard.digest`/`file_digest` equality) and the leak block (`harness_privacy.require_clean`) are covered by `tools/scripts/test_harness_runtime.py` (class `Capture`, passing).
- What cannot be met inside the step C allowlist: no capture function or truncation-marker check exists in the repository. Plan P3 and P4 (steps B) did not implement capture, and Roadmap section 5 describes capture as an Orchestrator procedure. The only places that could hold such a check are `tools/scripts/harness_guard.py` or a new capture tool, and neither is in the step C allowlist (`validate_agents.py`, `test_harness_hardening.py` for `test_static_roles_and_docs_links` only, and `test_harness_runtime.py`).
- Current evidence: `test_truncated_transcript_marker_rejected` is reported as SKIP with the message "NOT RUN". It is not a PASS.

### Options for the Coordinator and the user

1. Record the truncation-marker sub-check as NOT RUN for HARNESS-RUNTIME-002, and carry it into a follow-up Task that adds capture tooling with its own test. The verbatim-hash and leak-block parts stay covered. (Developer recommendation: the Roadmap defines capture as a procedure, and no authorized step has implemented a capture tool.)
2. Authorize a change to `tools/scripts/harness_guard.py` (or a new capture tool) that implements the truncation-marker rejection, plus its test, before the Reviewer runs. This needs a scope change, which is a human decision.

Impact: step C is otherwise complete (see the Step C section of `task-HARNESS-RUNTIME-002-dev-report.md`). Plan section 6 item 7 stays incomplete until option 1 is recorded or option 2 is done.

**Resolution (2026-12-14, resolved by D17, fixing step I):** Option 1 was chosen by the user. HR2-C-7T is accepted as NOT RUN for HARNESS-RUNTIME-002; the test stays a visible skipped test and is never reported as PASS. The capture route is the session-record hash check plus the privacy module; a follow-up Task builds the capture tool with the truncated-transcript rejection and its own test. Spec section 13 and plan section 36 record the amendment. No code or test was changed.

BLOCKED: HR2-C-7T
