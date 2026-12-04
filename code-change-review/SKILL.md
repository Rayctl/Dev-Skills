---
name: code-change-review
description: Review completed code changes against accepted requirements and previous behavior, with focused regression and compatibility evidence.
---

# 代码变更审查

Use for requested review or acceptance of completed changes, investigation of a suspected regression, or a behavior-sensitive review handoff. Do not trigger a full review for ordinary coding, pure planning, or generic questions. A small rename or comment edit needs only a local check unless its actual effects are broader.

This Skill owns the review process and evidence, not a second language/style rulebook. Apply available language/project rules only to relevant concerns. It works without a particular company reviewer, approval stamp, or another installed Skill. Preserve formal project review requirements; reuse relevant current evidence instead of repeating the same review.

## Bind Scope And Authority

Review is read-only unless repairs are separately authorized. Do not edit source, tests, configuration, business data, or Git history to make a review pass. Safe reproductions may write to an isolated temporary directory. Do not contact live providers or production data without authorization.

Establish the accepted requirements and later user decisions, the comparison base, and the final code under review. Preserve a user-selected base. Otherwise use the recorded task-start baseline when applicable; do not silently choose the latest remote or a new merge-base. Clarify materially ambiguous scope. For working changes include relevant staged, unstaged, renamed, and untracked files without staging them. Record the revision and relevant dirty content; a HEAD hash alone does not identify an uncommitted review snapshot.

Requirements define intended behavior; old source/tests establish observed behavior. An implementer's summary, a new test, or a green check does not authorize a behavior change. Keep approved changes distinct from behavior that must remain and unresolved decisions. If requirements or baseline evidence are missing, continue bounded inspection, identify the gap, and avoid claiming compatibility or treating every difference as a defect.

## Check The Actual Change

Read the final diff and enough callers, consumers, configuration, and tests to trace its effects. Independently compare actual effects with requirements, including changes omitted from the summary. Prioritize shared paths, filters, early returns, required fields, defaults, type/shape conversion, validation, exception handling, ordering, side effects, and altered tests. A changed condition can affect callers outside the named feature; inspect them as context without expanding into unrelated cleanup.

For each material difference determine:

- which inputs, states, callers, and operations reach it
- the previous and new observable result, failure, order, or side effect
- whether the accepted requirement covers that difference and its reach
- which evidence verifies it, or which important gap remains

Use a compact note or table when useful; no mandatory document set. Do not infer permission from phrases such as "validate configuration", "use the current schema", "clean up", or "all tests pass" when the specific rejection, omission, or failure policy remains undecided. Sharing a mechanism does not make one caller's policy valid for every caller.

Trace relevant editable configuration through unchanged-content save, reload, disable/re-enable, and execution to the final consumer. A runtime success can coexist with a broken save path; successful compilation can silently omit an enabled rule. Distinguish requiredness, selection, field availability, and rule enablement by their actual owners. Follow only operations exposed by the change.

## Challenge The Verification

Derive expectations from accepted outcomes and representative old behavior before relying on new assertions. Inspect removed or weakened assertions, changed fixtures, exclusions, and mocks. A failed old test may expose a regression, an authorized change, or an inaccurate fixture; identify which with evidence before accepting the test edit. In a review, report the issue rather than rewriting the test.

For material compatibility changes, compare a concrete old-supported case and an authorized new case. Use isolated before/after execution where practical; otherwise give a bounded code trace and label it unexecuted. Read [references/behavior-comparison.md](references/behavior-comparison.md) when choosing a differential replay, investigating a regression, or evaluating disputed differences. Run only checks that answer a relevant question. Reuse valid test results tied to the reviewed snapshot, but check what actually executed and what dependencies were mocked.

For "worked before, fails now", examine the relevant code/configuration change before classifying the input as wrong. Distinguish a proven regression, an intentional contract change with rollout obligations, a pre-existing defect, and an unverified risk. A configuration workaround is not proof that the code change was legitimate; never present migration, data cleanup, or a relaxed safety check as the default fix without its requirements basis.

## Independence And Handoff

For behavior-sensitive changes, prefer a fresh read-only reviewer context when available and authorized. Supply the original requirements/decisions, baseline, final scope, raw artifacts, and environment limits. Do not withhold approved behavior changes or present the implementer's suspected answer as fact. If independent review cannot run, label the result self-review and its limits; no automatic spawning, new chat, or extra permission loop is required for every change.

Reuse language-specific rules without copying them here. Java work may use `$java-code-design-and-development` for its relevant contracts and quality details; this does not restart its review handoff. Missing optional Skills do not prevent this review. Review findings do not authorize repairs, commits, pushes, or release approval. If repairs are already authorized, keep review and edit phases distinct and recheck the affected final changes afterward.

## Report Findings And Limits

Lead with evidenced actionable defects, including file/location, trigger, before/after behavior, impact, and requirement or compatibility basis. Use project severity rules; absent those, P1 for major likely incorrect behavior or broken critical contracts, P2 for bounded functional/compatibility defects, P3 for concrete minor issues. Grade actual reach and consequence, not the presence of a keyword. Keep unverified risks and optional improvements separate from findings. Authorized changes and another valid design are not defects.

Briefly state base and reviewed snapshot, material intended changes, relevant preservation checks, actual tests/replays, and important gaps. "No findings in this scope" is not universal correctness or production-readiness approval. Report build/style/unit/integration evidence separately when it matters. Any later relevant mutation invalidates the affected review evidence; check the final state before delivering a conclusion. Never silently move the comparison base to make differences disappear.
