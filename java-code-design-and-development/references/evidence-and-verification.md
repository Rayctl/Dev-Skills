# Evidence, Context, And Final Verification

Read when planning, analyzing, implementing, or reviewing existing behavior or data semantics, when business decisions need diagnostic evidence, when evidence is missing or conflicting, or when tools may change files after an edit. Investigate the requested semantic neighborhood in any mode; the implementation loop and final-state readback below apply when files are actually edited. See [task-modes.md](task-modes.md) for read-only output and verification boundaries.

## Section Lookup

Choose the sections needed for the current decision; read their full conditions and exceptions. Other sections remain available when the scope changes.

- `Incremental Implementation Loop`
- `Preserve The Agreed Change Boundary`
- `Quality Requirements And Acceptance Evidence`
- `Map The Semantic Neighborhood`
- `Explain Existing Behavior Before Changing It`
- `Trace Important Business Changes And Results`
- `Classify Evidence`
- `Check New Restrictions Before Enforcing Them`
- `Decide Under Uncertainty`
- `Keep Diagnosis And Verification Claims Bounded`
- `Read Back The Final State`
- `Semantic Evaluation`

## Incremental Implementation Loop

Use a light loop for simple changes and a checkpoint loop for complex changes. Complexity is semantic, not a line-count threshold.

Preserve the user's approved requirements and behavior changes throughout discovery and verification. Source and tests establish previous behavior; they do not veto an authorized contract change. Preserve unaffected semantics, update affected callers and tests, and ask only about remaining material conflicts that the accepted requirements do not resolve.

A change is usually simple when it is a local rename, direct assignment, getter, pure conversion, isolated branch, or test-data adjustment with no external call, persistent state, cross-field invariant, lifecycle, error-policy, or diagnostic change. Read the target neighborhood, route only triggered references, make the edit, then reread the changed method and final diff. Do not pause after every line or load unrelated references.

Treat a change as complex when it has multiple business stages, changes a boundary call, reads or writes a database, cache, file, queue, or remote service, crosses a transaction or asynchronous boundary, changes state or lifecycle, has retries or compensation, changes error or logging behavior, or relies on related fields jointly expressing a contract. A simple task becomes complex as soon as the edit introduces one of these concerns. Do not downgrade the checks merely because an individual statement is short.

Before the first edit of a complex task:

1. Record the trigger, affected callers, data sources, stage outputs, failure paths, diagnostics, and tests needed to explain the existing behavior
2. Classify the stages and load only references whose triggers are present
3. Identify assumptions that would require a user decision if the evidence remains unresolved

For adaptation, compatibility, aggregation, or ownership moves, walk one representative input to the final output before choosing the edit. Include only the branch combinations that can change the contract; a compact example or reasoning note is enough. Use [contracts-and-lifecycles.md](contracts-and-lifecycles.md) for defaults, later overwrites, identity/cardinality, absence, units, versions, and failure boundaries. Do not turn this into a mandatory document for simple local changes.

Implement complex work in meaningful slices. After each meaningful stage or boundary call, and before moving to a new responsibility:

1. Read the code just written together with the next consumer
2. Confirm input source, output handoff, validation order, state changes, side effects, error category, recovery path, and diagnostic ownership
3. Check that local names and comments still describe the current behavior and that no helper or constant hides needed branch evidence
4. Recompute the change scope and reference triggers; if a new logging, exception, remote, lifecycle, parameter, or structure concern appeared, load its reference before editing that part

Do not write all stages first and postpone these checks until the final diff. A slice may contain the small statements needed to complete one responsibility, but it must leave a readable handoff to the next consumer before implementation continues. A database write followed by a remote notification, for example, is two checkpoints even if each call is one line.

If a checkpoint reveals that the requirement, data relationship, error meaning, or existing special handling was misunderstood, stop at that boundary. Report the evidence, the changed interpretation, the concrete options and impact, and ask when the remaining choice would change behavior beyond the user's approved requirements. Preserve already-correct stages and discard only conclusions invalidated by the new evidence.

The final pass is not a substitute for checkpoints. It rereads the complete changed path, verifies cross-stage invariants and final callers, runs the deterministic checker and focused tests, and records checks that could not run. For a simple change it may be the only post-edit review; for a complex change it confirms every checkpoint rather than relying on a final diff glance.

Derive meaningful expected results from the accepted contract and concrete examples, not solely by copying the implementation's current assignments into test assertions. When requirements change, update the affected expectations and dependent conclusions while preserving unaffected decisions. Discovering a related historical risk does not authorize repairing it; distinguish a proven regression from a hypothesis and explain any change required outside the agreed scope. An exclusion for one planning or commit operation does not silently become a permanent review exclusion.


## Preserve The Agreed Change Boundary

Use four questions before behavior-sensitive implementation, at meaningful stage checkpoints, and on final readback. This applies to new features as well as changes to old code; a new path still has caller and collaborator contracts. A brief reasoning note is enough, not a mandatory table or document:

1. **What must the requirement change?** Separate accepted outcomes, related behavior to preserve, and material open choices. Retain later user decisions; source and old tests do not veto an authorized fix
2. **What does the code actually change?** Check both directions: each accepted outcome reaches its consumer, and each material implementation effect has a basis in the accepted scope. Include acceptance/rejection, omitted or substituted results, defaults, selection, ordering, side effects, retries, failure handling, and diagnostics when affected. Labels such as refactoring, defensive coding, cleanup, or reuse do not make those effects behavior-neutral
3. **Does the evidence support that decision?** Trace the meaning, subject, producer, timing, and limits of a value used to choose behavior. A name, cached observation, derived hint, copied field, nearby implementation, or existing assertion does not alone establish the conclusion being drawn. Reusing data or a helper is not proof of reusing its surrounding guarantees; inspect relevant owners and prerequisites under [contracts-and-lifecycles.md](contracts-and-lifecycles.md)
4. **Could verification expose a mistaken assumption?** Choose relevant expectations from requirements, caller contracts, and preserved behavior before relying on new assertions. For a consequential decision, seek a plausible case that would distinguish the justified behavior from the proposed shortcut. Check the observable result and relevant effects, not just whether the new branch executes

These questions guide ordinary implementation judgment, not approval for every line. Follow settled contracts and routine internal choices directly. Investigate available evidence first; ask only when a remaining ambiguity would materially change behavior beyond accepted decisions, and pause only dependent work. Missing documentation alone proves neither a defect nor permission to remove necessary protection. For a simple rename or comment correction, a focused local check is sufficient.

For a new or moved filter, early return, required field, default, conversion, validation, or failure branch, compare the affected callers and conditions before and after. A shared helper can impose a new policy on an old entry point even if its caller barely changed. Confirm the subject and level of flags, when the check runs, and whether failure rejects, omits, substitutes, or partially completes work. Broad wording such as "validate against current configuration" does not settle an undisclosed change from accepting an old input to silently skipping it. Resolve material choices outside the accepted scope before implementing that dependent change; do not ask again about already-approved behavior.

Choose verification for both the new outcome and representative preserved behavior. Where shared configuration or validation changes, include a relevant old-supported combination and follow applicable unchanged saves, reloads, re-enables, execution, and final consumption. Use isolated old/new replay when practical, or label a source trace as unexecuted. Baseline code, inputs, dependencies, and environment must be identified; a sampled core comparison is not full production compatibility. Differences required by an approved change are expected, and intermediate differences need consumer-visible impact before being classified as regressions.

When an old test fails, first determine whether it exposes a regression, an approved contract change, or an inaccurate fixture. Explain the basis before changing its assertion or fixture; preserve a representative old input when preservation is required. Do not make the input conform to a new restriction merely to restore green tests. At stage checkpoints revisit the recorded boundary; at delivery report consequential actual behavior differences and their basis, preservation evidence, and unresolved gaps. A test count or the implementer's summary cannot substitute for this comparison.

Counterexamples depend on the decision, not on a particular technology: an empty lookup can mean absence without authorizing a default; a timed-out write may already have succeeded, making a retry duplicate it; a caught failure can become false success; moving a write before validation can leave state behind on rejection. A snapshot used to schedule refresh need not determine permission to execute. Keep only cases relevant to the changed contract. Legitimate defaults, idempotent retries, owned fallback, reordered pure computation, and authoritative admission checks remain valid when their contract and guarantees support them. These examples are prompts to verify, not universal bans.

For "worked before, fails after upgrade", compare relevant versions and configuration history before calling the input invalid. A valid current-code explanation does not establish that the new rule was intended. Label a configuration workaround separately from the root-cause repair or an approved migration; do not make users rewrite valid old data to accommodate an unconfirmed restriction.

## Quality Requirements And Acceptance Evidence

Connect each material behavior change to an accepted outcome and a way to observe it. Relevant examples can cover normal input, absence, boundaries, failure, existing clients, and stored data. Reuse established acceptance criteria; ask only about material gaps, and do not generate a scenario matrix for trivial edits. Tests derived solely from the implementation can repeat its mistaken assumption.

Correct results alone may not satisfy the task's quality needs. For affected paths, inspect relevant workload and security evidence: data volume, query/call frequency, payload size, concurrency, resource limits, input trust, authorization boundaries, and disclosure. Select only concerns actually exposed by the change. A loop query may need workload evidence; a new endpoint may need existing access-control tests. Simple naming or comment edits do not trigger a broad performance or security audit.

Reuse confirmed safeguards and current facilities. Do not invent latency targets, limits, security policies, benchmarks, or configuration merely because this section lists them. Separate a demonstrated violation from a risk that needs measurement, and use the restriction-provenance and uncertainty rules below when the choice affects behavior. Verification may use focused tests, measured evidence, or bounded inspection; explain what it establishes.

Delivery prerequisites and runtime feedback follow [task-modes.md](task-modes.md#lifecycle-handoffs). A regression check should reproduce the relevant condition and expected behavior without freezing unrelated implementation details. Use observed failures to improve verification, not as automatic authority to add a universal style rule.

## Map The Semantic Neighborhood

The symbol named in the request is an investigation starting point, not automatically the full change boundary. Before proposing, explaining, judging, or editing existing behavior, follow only the paths needed to understand:

- the trigger, relevant callers, and downstream consumers
- input sources, transformations, validation, serialization, persistence, remote calls, caches, outputs, and failure paths
- logs and error details used to diagnose the behavior
- tests, configuration, and contracts that define or preserve it
- other values that participate in the same invariant, decision, identity, state, or diagnostic event

Two fields can be semantically related without referencing each other. If field A and field B jointly determine a validation result, mapping, log event, cache key, state transition, duplicate policy, or caller-visible response, a change to A must explicitly decide whether B and their shared invariant also change. Searching only for A is not sufficient.

Keep the investigation proportional. Stop following a path when it no longer affects the requested behavior, its contract, or the evidence needed to make the decision. Explicitly requested unchanged code is in scope; unrelated historical defects are not. Do not read an entire module by default or turn context discovery into an unrequested refactor.

Before editing, identify the affected nodes that need a decision. After editing, revisit each node and confirm that it was updated or deliberately preserved with its invariant still valid.

## Explain Existing Behavior Before Changing It

For a non-obvious log field, compatibility branch, special value, ordering rule, or other legacy behavior, first seek its purpose in current callers, tests, configuration, comments, contracts, and comparable implementations. Use focused Git history only when current evidence cannot explain why the behavior exists and changing it could alter results, compatibility, lifecycle guarantees, or diagnostic capability.

Treat logs as diagnostic behavior rather than decoration. Before adding, removing, or changing logged fields, identify the failure or investigation scenario, how the fields correlate to locate it, which layer owns the record, and whether the resulting event still supports that investigation. A request that names field A does not justify dropping or ignoring field B when both fields make the event understandable.

If the purpose remains unknown and materially different changes are possible, pause before editing. State the evidence inspected, the exact unresolved relationship, the concrete options and effects, and a recommendation. Do not ask broad questions such as "What is the business logic here?"

## Trace Important Business Changes And Results

During planning and at meaningful stage checkpoints, ask whether the permitted evidence can explain which inputs and rules produced an important result, what changed, and where a failure occurred. Apply this to ordinary business processing as well as integrations: parameter overrides, mapping or calculations, rule selection, state transitions, automatic repair, and validation failures. Missing logs in the current implementation are not a reason to skip the assessment. Add diagnostics for a concrete evidence gap; do not log every assignment, getter, loop item, or pure conversion merely because it has input and output.

Choose fields for the actual investigation, following the repository's logging entry point, event format, levels, production enablement, and owning layer:

- overrides and repairs: the business identifier, relevant prior and resulting values, and the reason or selected source
- calculations, mapping, and rule selection: the inputs that determine the outcome, the applied rule when it can vary, and the actual result
- state transitions: the prior state, triggering decision, and the outcome at the boundary that was actually reached
- failed validation: the affected object, relevant actual value and expected condition, and the specific failure reason

Capture prior values before mutation. A second reference to the same mutable object, or a shallow copy whose nested values later change, is not a reliable before snapshot. Capture the necessary stable scalar values or a suitably isolated representation within the agreed logging scope; do not deep-copy whole objects by default. For asynchronous or deferred logging, ensure later mutation cannot rewrite either recorded snapshot. Preparing diagnostics must not trigger extra business reads, alter evaluation order, or change transaction/failure behavior merely to obtain log fields. A pre-write value is only the value this operation observed; do not claim a global or atomically verified prior state without that guarantee.

Distinguish intended values, in-memory results, attempted operations, confirmed outcomes, and committed state. Setting a request field does not mean the request was sent; a successful repository call inside a transaction does not prove the transaction committed; a timeout does not prove a remote write failed. Label the observed stage accurately and preserve failure evidence when the success path is not reached. If a completion record is required, use the existing lifecycle owner rather than inventing a success claim or a new transaction/logging framework.

Keep records attributable to the same operation and, where applicable, the same retry attempt. Reuse an existing trace or business identifier with sufficient scope; do not assume an order ID distinguishes concurrent attempts. One change event can contain before/after values, or correlated records can show inputs and results. Reuse existing diagnostics or retained evidence when they already cover the need; do not require paired logs or duplicate complete infrastructure. Keep the real state write visible and use the existing stage-comment rules for a substantial diagnostic block. Do not introduce distant null variables or an outer `finally` solely to assemble a summary; see [method-design.md](method-design.md) when such scaffolding appears.

Recording scope remains a repository/user decision. Reuse confirmed policies for fields, payload size, level, access, masking, and retention; this preference authorizes neither arbitrary full objects nor a universal masking requirement. When scope is unresolved, show the needed fields, risks, and relevant choices, then ask before broadening logs. Reuse [project-guidance.md](project-guidance.md) only for applicable hints and [remote-calls.md](remote-calls.md) when a remote boundary is involved. Consider record volume and hot paths; a bounded record at the responsible boundary may explain the outcome better than per-item logging.

Verify changed diagnostics against representative success and failure paths. When snapshot timing, correlation, or outcome labels matter, use log capture or inspect the actual logging path; tests that assert only business results do not prove those properties. Logs help investigation and observation but do not replace validation, assertions, or tests of input/output correctness. Missing necessary diagnostic evidence or false success claims are normally `P2` when they materially mislead investigation; a preference for additional harmless detail is not automatically a finding.

## Classify Evidence

Do not treat every nearby example as a project rule. Classify what supports a decision:

- **authority**: explicit user and repository instructions, published API or schema contracts, compatibility commitments, and approved product decisions
- **observed behavior**: current source, executable tests, configuration, call paths, generated output, and reproducible tool results
- **external contract**: official protocol, provider, framework, or dependency documentation confirmed for the version in use
- **local convention**: repeated nearby patterns that are consistent but not declared as a contract
- **local guidance**: deliberately recorded `.codex/project-guidance.md` hints that reduce repeated discovery but remain below current repository evidence
- **recommendation**: a Skill default or engineering preference used when stronger evidence does not decide the issue

Authority defines intended constraints; observed behavior establishes what the system currently does. Existing behavior does not veto an explicit approved change. Surface unresolved conflicts between authoritative requirements or newly discovered compatibility obligations and explain their impact; do not ask again merely because the old code or tests describe the previous behavior. Tests may preserve a bug, source may violate a published contract, and a common local pattern may still be unsafe.

Before choosing a new mechanism or restriction, identify the concrete requirement gap and why the existing path cannot meet it. This includes configuration/defaults, selection rules, duplicated validation, retries, correlation identifiers, subscriptions, wrappers, and execution tools. Check the actual caller, infrastructure owner, and operating or release workflow before implementation. A nearby implementation is a comparison point, not proof that its identity, scope, failure contract, or time budget fits this call. Briefly connect a consequential addition to that gap; no separate proposal is needed for routine internal choices already covered by the task.

Separate the necessary adaptation from optional hardening or future support. A serialization repair does not by itself require a new logging framework; a release that already installs prerequisites may not need a second code path and toggle. Retain mechanisms justified by accepted requirements or actual failure guarantees. Separate whether a configuration is needed from the applicable rule for organizing it: a mandated configuration class is not itself needless abstraction. Do not silently override a formal rule with nearby style, or promote a tool's generic guidance into project authority. Ask only about unresolved material choices; preserve decisions already made.

When applying a rule, state material evidence in the reasoning or finding. Do not present local guidance or a recommendation as an existing repository standard. Local guidance may direct targeted verification and may beat a generic recommendation when stronger evidence is silent, but it cannot create a finding by itself. Examples illustrate a rule; they do not create a universal ban.

## Check New Restrictions Before Enforcing Them

When the task introduces or reuses a size cap, timeout, query/page budget, retention period, truncation, retry count, whitelist, or required input, establish the rule before coding it. Briefly identify its source and purpose, value and unit, applicable entry points, and the consequence when it is reached. Inspect annotations, filters, helper defaults, and inherited settings as well as obvious constants. A conversation note or short rationale is enough; no separate register or approval document is required.

Distinguish a formal contract or user decision from an applicable infrastructure limit, a measured resource constraint, and a proposed engineering safeguard. A configuration property, named constant, existing test, or nearby implementation does not by itself justify a value for this operation. Check the representation and unit being bounded, such as encoded bytes versus decoded text, and the combined effect of pagination, per-call timeouts, and outer budgets when applicable.

Keep the reached condition distinct from a business outcome. A caller stopping its wait does not prove remote failure or cancellation; reaching a page cap does not prove the remaining data is absent. Truncated structured data is not a complete result. A retention expiry does not establish the remote task's outcome. Do not promote a local experiment's waiting period or reporting cutoff into product acceptance criteria without a confirmed basis.

Necessary resource and security protections are legitimate. Documentation silence alone proves neither that a safeguard is wrong nor that its chosen value is justified. Reuse applicable protections; do not remove bounds wholesale or turn every literal into configuration. Explain a consequential proposal and resolve only material open choices before changing admissible inputs, result completeness, failure semantics, or task lifetime. Routine values already settled by current contracts do not require another question.

Before closing, revisit every new restriction and its success, boundary, and failure paths against the accepted contract. Tests must exercise justified behavior rather than merely repeat the value the implementation invented. Correctness and severity follow actual impact; this is semantic review, not a ban on numeric literals or a keyword-based checker rule.

## Decide Under Uncertainty

Resolve low-risk, reversible readability choices using the Skill default and the surrounding style, and disclose a consequential assumption in the result. Ask the user only when missing or conflicting evidence leaves materially different outcomes, including:

- public API, persistence, event, or error-contract compatibility
- authorization, privacy, disclosure, data-loss, or irreversible side effects
- transaction, retry, idempotency, compensation, or resource ownership
- third-party error mapping, logging scope, or loss of diagnostic capability
- the meaning or relationship of data that drives validation, mapping, state, persistence, or output
- a new cross-cutting abstraction or architectural boundary

Before asking, report the evidence found, the unresolved decision, the concrete options, their costs, and a recommendation. If an established extension point or contract already resolves the choice, follow it without pausing.

Verify the question's premise before offering solutions: a differently named identifier or unfamiliar field does not prove that a translation table, extra input, or new configuration is needed. Trace current values and the consumer contract, including the simplest existing path. When a reply expresses a tentative preference while still questioning a material premise, answer that question and settle the remaining uncertainty before implementing the dependent change. Clear authorization and decisions unaffected by that uncertainty remain valid.

Report a missed semantic relationship according to its actual effect: likely incorrect behavior or a broken contract is `P1` or `P2` depending on certainty and impact, loss of material diagnostic capability is normally `P2`, and unnecessary navigation or local understanding cost is `P3`.

## Keep Diagnosis And Verification Claims Bounded

Distinguish a defect that exists in code, a plausible failure path, and evidence that this incident followed that path. Matching elapsed time or a nearby success log cannot by itself establish causality. State the observed facts, missing link, and a focused check that could distinguish alternatives. A missing branch log does not by itself prove either that the branch ran or that it did not. Identify existing defects as existing; investigate them only when relevant to the task, without silently expanding a repair into unrelated history.

Map verification claims to what actually executed. Tests that mock token acquisition can verify the adapter's handling of a token or exception, but cannot prove real cache, lock, or refresh behavior. Tests that assert an HTTP body or returned error do not establish log coverage unless they inspect the diagnostic path. Report compilation, deterministic style, contract tests, semantic review, and unverified integration behavior separately when the distinction matters. Preserve useful test evidence without turning a pass count into a blanket quality conclusion.

Bind a material conclusion to the code version, tested surface, and environment actually observed. A current-state claim about a release cannot rely on another branch without establishing relevance; fixed-version analysis remains fixed and requires no automatic checkout or update. Validate the result the real consumer receives, not only an intermediate file or object. Distinguish direct artifacts and execution records from another agent's claim that it loaded or checked something. Passing structural checks or one controlled run does not establish stable model behavior, production compatibility, or a particular root cause.

Keep accepted pass criteria separate from diagnostic comparisons. Byte-for-byte equality may help locate a transformation without being a business requirement. If a check cannot start or failures are excluded, report the original failure, the focused checks actually run, and the remaining gap. Call a failure pre-existing only with relevant baseline evidence; otherwise label its origin unverified. Do not change assertions or exclude tests solely to obtain a passing total, and do not describe a reduced run as the complete suite passing.

## Read Back The Final State

The code produced by an edit is provisional until later tools finish. Formatters, code generators, test repairs, IDE actions, Git hooks, and external tools can alter code, filenames, comments, imports, or generated contracts after an earlier review.

After the last mutating tool for the task:

1. reread repository status, the final task-owned diff, and every affected file whose behavior or documentation matters
2. include task-owned renamed, staged, and untracked files; validate affected generated outputs or contracts when relevant, without turning generated files into style-review targets
3. recompute reference triggers when the final code introduces a helper, exception, remote call, lifecycle boundary, control-flow change, or other routed concern
4. rerun checks invalidated by the final changes, including compilation, focused tests, and the deterministic style checker where applicable
5. distinguish checks that passed from checks that did not run, could not start, or observed only part of the final surface

Do not claim success from the intended patch, an earlier diff, stale test output, or a hook's exit code alone. If a commit or other tool rewrites files, read back the resulting files and metadata before reporting the outcome. Any later change invalidates the earlier verification for the affected surface.

## Semantic Evaluation

The deterministic checker proves only its documented rules. Use the cases under `evals/` to forward-test whether an agent makes the required semantic decisions without requiring exact wording. A case passes only when all expected decisions are present, no disallowed decision is made, and the answer stays within the stated scope.

Do not describe structural validation of the case file as proof that model behavior passed. Behavioral confidence requires running the cases with a fresh evaluator or manually reviewing the resulting decisions.
