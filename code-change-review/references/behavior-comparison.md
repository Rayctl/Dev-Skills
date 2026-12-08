# Focused Behavior Comparison

Read when designing a before/after replay, investigating a regression, or deciding whether a difference is intended. Keep the comparison bounded to affected contracts and supported conditions.

## Select Cases From The Contract

Cover the accepted new outcome and representative behavior that must remain. Derive cases from old callers, tests, persisted forms, or permitted incident artifacts, not only the new implementation's model. A new restriction in a shared path needs a case from a caller that should not inherit it. Include combinations only when they can expose the changed condition: absent versus false, an extra optional field, empty versus singleton/multiple results, ordering, defaults, or a failure at a moved boundary.

Do not freeze every old behavior. Match each intentional difference to the approved requirement, including any confirmed migration or rollout decision. An inconsistent old return type may be a deliberately fixed bug. Conversely, a target declaration alone does not establish permission to reject every previously accepted configuration. When authoritative requirements conflict, explain the specific conflict before recommending a policy.

## Keep The Comparison Honest

First reconstruct expectations independently of the changed code. Check requirements against implemented outcomes for omissions, then implementation effects against the accepted scope for additions. A passing test written to expect a new rejection, fallback, retry, or success response proves that behavior executes; it does not prove the behavior is required. A missing baseline limits preservation claims, but current authoritative requirements can still establish a defect.

For a consequential assumption, choose a small case that can distinguish it from the contract. Trace the source and meaning of the decision data, its applicable subject/time, and the responsible layer. A projection may be useful without being authoritative for the current decision. Inspect the surrounding guarantees when a reused value bypasses the original acquisition or validation path. Do not reconstruct an entire subsystem when a bounded producer-to-consumer trace answers the question.

| Decision under review | Relevant distinguishing evidence |
| --- | --- |
| Empty query becomes a default | Whether absence, failure, and an approved default have distinct caller contracts |
| Failure triggers retry or fallback | Whether an effect already occurred; idempotency and error/result ownership |
| Catch returns success | What the caller observes when the underlying operation did not complete |
| Write or validation moves | State and calls remaining after rejection or failure, not only successful output |
| Snapshot/derived value decides eligibility | Whether its producer guarantees that conclusion at this decision point |

These are case-selection aids, not forbidden patterns. Confirmed defaults, supported idempotent retries, explicit partial success, necessary protections, and approved contract changes should pass their applicable checks. If evidence cannot decide, report the narrow uncertainty instead of inventing policy or automatically removing the behavior.

- Identify the old and new code, configurations, inputs, environment, dependency substitutions, and operations actually exercised. Do not call an old core running against new model classes a full historical deployment.
- Use identical inputs/state for a preservation claim. If approved migration changes configuration or data, also verify that transition and state that raw before/after equality is not the expected criterion.
- Compare dimensions consumed by callers: returned structure and values, errors, side effects, ordering, persistence, and diagnostics when relevant. An intermediate null-versus-empty difference may disappear at the public adapter. JSON key order or numeric text need comparison only when consumers depend on them.
- A successful plan compilation does not prove that expected work executes. Count/trace selected operations and inspect final output when filtering or early returns changed. A healthy read/execute path does not verify save or re-enable.
- Preserve meaningful duplicates, grouping, null positions, precision, and failure causes when required. Do not canonicalize away the suspected difference or update fixtures to avoid the failing state.
- Isolate execution and avoid real remote side effects. If baseline code cannot run, use source tracing or a clearly labeled limited reproduction; do not report an inferred result as an executed test.

## Classify The Result

| Evidence | Review conclusion |
| --- | --- |
| New output differs exactly as an approved change requires | Validate the new contract and any relevant compatibility transition; no regression finding for that difference |
| A supported unchanged case now fails, is omitted, or changes meaning | Report the condition, reach, and preservation basis |
| A difference is visible only in an intermediate representation | Trace the final consumer before assigning impact |
| Old and new paths fail the same way | Pre-existing in this comparison; handle only if within review scope |
| Baseline, caller contract, or incident version is unavailable | State an unverified risk and the evidence needed; do not claim a proven regression or full compatibility |

## Example

A task adds grouped export rows while retaining direct exports. A shared catalog now removes fields marked hidden in the editor. An enabled direct export rule still references one of those fields. The review must ask whether the editor flag governs runtime export, compare the old direct output, and check unchanged saves. It must not accept "the catalog is valid" as proof that silently omitting the rule is intended. If the user explicitly approved that runtime restriction and its transition, verify that contract instead of demanding old output.
