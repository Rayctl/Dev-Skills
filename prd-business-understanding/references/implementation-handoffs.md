# Business Behavior, Handoffs, And Completion

Read for evolving requirements, handoffs, delivery scope, editable-state behavior, or meaningful implementation explanations. These checks supplement the entrypoint's evidence rules; they neither authorize edits nor require every task to produce a new document.

## Preserve Decisions And Delivery Scope

Keep current-iteration acceptance, explicitly approved future support, unapproved proposals, and unresolved connections distinct when they affect a decision. A feature absent from the current PRD may still have been approved in the conversation. No current consumer is a reason to examine its value, not permission to remove it; approval of future support does not automatically make it a current release acceptance requirement. Explain any proposed deferral and obtain a scope decision only when not already authorized.

When a material requirement changes, briefly record the new decision and source and which earlier decision it supersedes. Name the affected consumer, behavior, and regression scenarios even when edits are deferred. Reconcile affected plans, implementation, tests, and handoff or delivery notes; do not keep an obsolete restriction or deployment instruction. Carry unaffected decisions forward, including across chats and repository updates. A product example is evidence to reconcile with an accepted contract, not permission to silently drop another requirement. No separate decision register is required.

Recover the relevant original decision before contradicting a handoff or another chat's scope. Distinguish decisions from reports of code or environment state; another agent's summary is not independent execution evidence. Check the version and path relevant to the question rather than assuming the current checkout represents the intended release. Do not automatically switch branches or contact another chat; use available evidence and existing authorization, asking only about a material gap that remains.

## Walk A Concrete Business Case

For changed editable settings or state, explain the relevant part of one complete cycle: the user's action, submitted data, saved state, reopened view, runtime use, and observable outcome. Distinguish selection, requiredness, enablement, and content retention at their actual levels. Check relevant disable/re-enable and unchanged-content saves rather than assuming similarly named flags mean the same thing. An allowed configuration does not itself determine whether a consumer executes it or returns its result.

For derived data or asynchronous views, connect the actual write and transaction to the event, reload, and visible result. For example, a primary record's existing event may reload associated details; a new detail field alone does not establish a need for a separate subscription. Conversely, an independent detail update can leave that view stale. Use current evidence for the relevant paths and label unverified environment conditions; do not turn ordinary deployment assumptions into new mandatory work without a concrete dependency.

## Explain Changes Where Understanding Matters

During implementation, explain only business-significant changes. At a key branch, state the scenario, why the change is needed, what the user or next system will observe, and whether its basis is a verified fact, accepted requirement, agreed decision, or assumption. A short input-to-result example is often enough; do not narrate ordinary statements line by line or impose a diagram for every change.

If the user does not understand a proposed connection, explain it before requesting a dependent choice. For example, distinguish saving a field definition, running a transformation, and choosing which result a later call consumes. Do not present the implementation mechanism as proof of the business need. When implementation exposes an inaccurate PRD assertion, correct settled facts visibly and ask only if a material choice remains unresolved. Recheck affected conclusions while preserving unaffected decisions and authorization.

## Check The Unfinished Connections

Before declaring an accepted behavior complete, follow its real producer through transport, conversion, persistence or execution, and the consuming result. A DTO field, ignored mapping, TODO, or mock-provided value does not prove that the path is connected. A component can be complete within an agreed boundary while the whole feature remains blocked; state both accurately. Do not blame another team or infer its overall progress from an unconnected field in the inspected code.

For each material gap, state what is missing, the consumer affected, and the evidence or decision needed to proceed. A repeated assumption that the field is still undecided must not override an already authorized contract. Continue authorized work when the needed facts are available; pause only a genuinely unresolved dependency.

At completion, briefly map business scenarios to changed locations, supporting decisions/evidence, actual verification, and material gaps. Separate business pass criteria from diagnostic comparisons or future enhancements. State which checks passed, failed, were excluded, or did not run; do not claim full integration from a partial test or another agent's report. Keep the report proportional to the task.
