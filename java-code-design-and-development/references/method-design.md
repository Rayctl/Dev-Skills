# Method Design And Small Abstractions

Read when the scoped code or proposed implementation involves private helpers, compact fields or constants, wrappers, diagnostic scaffolding, deferred execution, parameter design, nested types, or an abstraction-granularity question. An explicit analysis of an unchanged helper qualifies. Do not load it for annotations, imports, independent contract constants, or already clear framework methods without a relevant design concern. Apply editing instructions only when implementation is authorized.

## Section Lookup

Choose the sections needed for the current decision; read their full conditions and exceptions. Other sections remain available when the scope changes.

- `Compare With The Code At Its Use Sites`
- `When A Helper May Remain`
- `Short Methods That Express A Useful Rule`
- `Method Shape`
- `Compare Synchronous Callbacks With Direct Calls`
- `Read The Whole Normal Path`
- `Initialization Entrances And Recursive Workers`
- `Make Parameters Understandable At Calls`
- `Choose Type Placement By Cohesion`
- `Place Types With Their Responsibility`
- `Scope And Severity`
- `Sources And Local Choices`

## Compare With The Code At Its Use Sites

For every in-scope private helper and every private field or constant extracted only to reuse a compact literal or expression, mentally replace its uses with the underlying body or value. Prefer the form that makes the current branch understandable with less navigation and exposes the evidence needed to verify behavior.

Compare compact logic or values at their use sites with a named abstraction. Prefer direct code when it makes the caller easier to understand without scattering one jointly maintained rule, and reveals useful details such as:

- null handling, field sources, or the concrete values being compared
- the actual predicate, component, remote client, or repository being called
- the selected error category and exact caller-visible message at the branch that throws it
- pure parameter forwarding or short expressions and linear statements that add no useful concept beyond their underlying operations
- a single guard followed by a simple assignment or direct call
- local caller values that extraction merely turns into a long parameter list

Neither three nor eight uses decides the outcome. Compare navigation and exposed branch evidence with the cost of changing the same rule consistently across callers. Reuse count, a clear name, or a stable-policy label alone is insufficient, but an actual shared rule or governed message is a valid reason to centralize. Allow small incidental duplication; do not duplicate a jointly maintained contract merely to avoid a jump. Equal text can represent different rules and must not couple unrelated causes.

Body length and expression count are not deletion criteria either. Compare the actual caller in both forms: does the helper let the reader make the next decision using a meaningful concept, or merely force a jump to recover field sources, null handling, or an already named operation? Apply the short-rule criteria below before expanding a composed predicate.

Typical helpers to write out at their use sites include:

```java
private boolean isCatalogReference(Field field) {
    return field != null
            && FieldCatalog.isReference(field.getCode(), field.getPath());
}

private CommonException invalidReferenceException() {
    return new CommonException(
            ErrorCode.ILLEGAL_ARGUMENT,
            "字段引用不符合约束");
}

private static final String FIELD_DEFINITION_MISMATCH_MESSAGE =
        "字段定义已更新，请刷新页面后重新配置";
```

At each call site, the expanded predicate shows the null rule and source fields, while the expanded exception or message literal shows the exact failure category and caller message. Compare a private message constant with local wording; retain it when callers share a real error contract whose coordinated maintenance outweighs the extra navigation.

## When A Helper May Remain

Retain a helper when it makes the complete path easier to understand, centralizes a genuinely shared rule, or satisfies a required method identity. Consider maintenance across callers as well as local reading. Valid reasons include:

- hiding non-trivial branching, iteration, an algorithm, or low-level mechanics
- combining low-level checks into a useful business or protocol concept, including a short predicate, under the criteria below
- owning enforceable transaction demarcation, resource acquisition and release, side-effect ordering, compensation, or a dynamic failure policy
- classifying failures from context, converting exceptions while retaining the cause, or adding useful diagnostic data
- satisfying a framework callback, annotation, reflection, serialization, or generated contract

Retain a field or constant when the value has an independent identity or externally governed contract, such as a protocol or persistence identifier, a framework-required compile-time constant, a localization key, an externally stable public identifier, or a structured template with real formatting ownership. Stable error-code constants and enum members remain valid semantic categories. A shared message catalog or factory can also own a consistent error contract; verify that callers really share the category, reason, and recovery action.

A fixed exception code and message do not constitute a dynamic failure policy, but a demonstrated shared error contract can justify a factory or constant. A wrapper around one persistence or remote call does not own a meaningful boundary unless it also enforces transaction, ordering, compensation, lifecycle, or failure semantics.

Before removing a helper, exclude framework, annotation, reflection, serialization, and other implicit callers. Do not delete a method based only on textual reference counts.

## Short Methods That Express A Useful Rule

A short predicate may remain when it actually combines checks into one coherent concept used by the caller, and expanding those checks distracts from the caller's decision. For example, `isXmlContentType` can group application/xml, text/xml, and structured +xml suffix recognition; `isJsonContentType` can group JSON compatibility matching and +json suffix recognition. Two lines or one caller do not remove that benefit.

Compare these cases:

- a content-type classifier composes recognition rules so the caller can choose an encoder or decoder without repeating media-type details
- a null-safe Schema getter only traverses fields; writing it out exposes the data source and absence behavior
- a helper that checks null, extracts two fields, and delegates to an existing named predicate usually adds no new classification rule; writing it out exposes the actual arguments
- a fixed exception factory hides the error code and message needed to understand the failing branch

A descriptive name or multiple boolean operators alone is insufficient. The grouped conditions must express one concept; do not group unrelated eligibility, authorization, or state checks if the caller needs their separate failure reasons or recovery actions. A newly extracted pure predicate must not conceal I/O, mutation, or failure handling.

Verify that the name and contract match the actual accepted values, exclusions, and null behavior. Retain meaningful recognition details in concise JavaDoc when they are not evident from the name, including whether null is rejected or returns false. Do not silently change matching or null behavior to justify extraction. An isXxx prefix is not an exemption, and allowing a useful local helper does not itself justify introducing a shared utility or new class.

## Method Shape

Choose method boundaries by one coherent responsibility, the information a caller needs, and real behavior ownership. Shortness, parameter count, and reuse are signals to inspect, not quality thresholds. Splitting a coherent operation into tiny wrappers can increase reading cost; a longer method is not automatically acceptable either when it mixes independent contracts or makes state and failure paths difficult to verify. Extract a meaningful operation when it reduces that burden, and write compact wrappers back at their use sites when extraction hides the needed evidence

Use intermediate values and parameters only when they expose a real processing stage, contract, state, source, or result consumer. Do not introduce generic carriers or parameter objects merely to shorten a signature or reduce visible lines.

Use deferred functions only when a lock, retry, transaction, cache, fallback, or asynchronous API genuinely requires deferred execution. Verify when and how often the function runs, which state it captures, and whether exception behavior remains unchanged.

Do not hide meaningful I/O, mutation, retry, fallback, compensation, or cleanup behind a method that appears to be a pure calculation or predicate. Method names and boundaries must expose caller-relevant effects.

## Compare Synchronous Callbacks With Direct Calls

For an application-controlled synchronous callback, read the complete caller, callback body, invocation, and returned result together. In a method that accepts a predicate and returns a selected object, distinguish the predicate's boolean result from the object's return path. Fewer lines or a reusable scanning loop does not alone justify this indirection. With a small fixed set of conditions, prefer ordinary methods or local branches when they make selection and result flow easier to follow.

Keep a callback when it represents real caller-supplied variation or an established API and improves the whole path. This is not a ban on lambdas, streams, or framework callbacks; synchronous predicates do not require an asynchronous lifecycle to be useful. Do not remove a callback by adding obscure mode flags, mutable output holders, forwarding wrappers, or a strategy registry. Preserve candidate order, fallback, evaluation count, supported formats, and exception behavior, rather than simplifying only the happy path.

## Read The Whole Normal Path

Check whether a supposedly input-only parameter is a hidden output. Passing a mutable map through validation helpers to collect data for later assembly couples otherwise separate responsibilities. Prefer returning the existing query result explicitly and letting validation and assembly consume it when that clarifies the path. Keep deliberate mutation APIs whose names and contracts expose it; do not introduce a context class, wrapper family, or another remote call merely to remove an output parameter.

Before adding queries, recursive indexes, conversion passes, or snapshots, identify their owner and consumer. A new component that only relocates duplicate work or reconstructs another owner's model does not resolve the underlying cost or responsibility overlap. Remove consecutive redundant copies only after checking mutation and ownership boundaries; retain isolation needed for deferred execution or independent consumers. An unused return value is a signal to inspect the method's real contract, not permission to remove a public or framework result.

After reviewing individual stages, read the complete operation from input to result. Check whether diagnostic payload assembly, early declarations with later assignments, or repeated exception wrappers obscure the actual work. A variable initialized to null only for a distant summary can blur not-started, failed, and absent-result states. Prefer values near their first meaningful use and diagnostics near the boundary they describe when the contract permits.

Do not add an outer try/finally, mutable status carrier, helper family, or shared parameter object merely to collect one summary. Compare the complete alternatives, including failure paths and new navigation, rather than optimizing each local block separately. Use [exception-communication.md](exception-communication.md) for the purpose of each catch and [remote-calls.md](remote-calls.md) for diagnostic coverage.

An operation-wide summary, finally block, or shared trace state can remain when it owns a real audit, completion, or cleanup contract and makes all exits easier to verify. Preserve that contract and meaningful exception conversion. Simplification must retain log correlation, required event ordering, causes, and resource closure; fewer variables or try blocks alone do not prove improvement. Grade needless scaffolding as P3 when it only costs reading effort, and by actual impact when it hides or changes behavior.

Keep diagnostic ownership coherent: begin and finish a stage at a boundary that can observe both, and obtain local details where they are known. Business code should not inspect a logging module's private snapshot structure just to recover a value that can be correlated elsewhere or supplied explicitly. Reuse existing interceptors or lifecycle hooks when they actually cover the path; do not make private methods public, require a proxy, or add a generic tracing framework merely to remove visible log statements. Missing response payloads on early failures can be legitimate; retain actual stage and failure metadata rather than inventing a response that never existed.

## Initialization Entrances And Recursive Workers

When an application-defined entry method only computes initial arguments and calls another method that performs the same operation, compare the complete two-method path with one method before retaining the split. This applies to recursive workers as well as non-recursive preparation-and-forwarding pairs. The labels "entry", "position", "node", or "recursive" do not establish separate responsibilities. Prefer one method when the caller and body remain clear, no independent contract is lost, and merging removes navigation without introducing awkward inputs or changing behavior.

Trace which values belong to the entire traversal and which change for each node: location or permission may remain fixed, while the diagnostic path, ancestor state, and root identity evolve. A Body location does not make every descendant a Body root. Do not recompute root or ancestor state from location, node shape, field name, or path unless the current contract proves equivalence. Preserve validation order, null handling, traversal boundaries, evaluation count, shared-state lifetime, and the first reported failure.

A separate entrance may remain when it gives ordinary callers meaningful domain inputs and initializes necessary traversal state once, while the worker needs a changing path, root flag, ancestor state, or accumulator. Judge that benefit against the actual combined alternative; different signatures or recursion alone are not sufficient. Do not force one method by adding nullable initialization parameters, magic sentinel values, first-call detection, unrelated modes, a flag bag, a new nested type, or duplicated recursion. Do not move trivial setup to every caller solely to remove a method. Conversely, do not add a wrapper merely to label a stage or hide already clear parameters.

For example, `validatePosition(node, location, outbound)` may derive permission and pass the initial path and root identity to a recursive worker. Keep this split only when the changing recursion state makes the complete single-method form harder to understand. A wrapper that simply calls `validateTree(node)` without initialization or a separate contract should normally be removed. Record the concrete readability benefit when retaining a questionable split; do not treat either representation as a finding without an evidenced problem. Existing scope and impact-based severity still apply.

## Make Parameters Understandable At Calls

Read the changed call without entering the implementation. Adjacent boolean arguments, especially literal sequences such as `validateNode(node, false, true, false)`, require review because positional values can hide different responsibilities or invite swaps. Judge their actual meaning, not a fixed flag count. A clearly named dynamic boolean, an obvious single switch such as `setEnabled(true)`, or a framework or third-party signature can remain; do not introduce wrappers merely to remove booleans.

Separate three kinds of information:

- object properties: derive them from the existing object only when that object actually owns the fact
- invocation context: fixed regions, roles, or modes can use an existing or lightweight named enum; do not attach a request position or policy to a reusable domain object solely for this call
- traversal state: ancestor conditions and root identity may differ from the current node's properties; preserve them explicitly or simplify traversal only when equivalent behavior is demonstrated

Remove an application-controlled parameter whose relevant callers always pass one value and which has no present variation requirement, after checking implicit callers and signature contracts. This applies to fixed paths and other values as well as booleans. Preserve externally required signatures. Retain genuine dynamic state with clear names; group parameters only when they form a cohesive value with an independent contract.

A repeated `startDate, endDate` pair may justify an existing or small date-range value when those values jointly express an interval with shared validation and boundary semantics. A bag of unrelated flags does not gain cohesion by becoming an object. Do not pass a large request or entity merely to reduce the visible argument count: retain narrow inputs when they make dependencies clearer. Before deriving a value inside the method instead of passing it, check null and absence behavior, mutable snapshots, access side effects, and evaluation timing or frequency. Reading a changing value twice is not equivalent to receiving one caller-selected snapshot

Keep readable explicit entry calls when they already reveal the processed regions and order. A location enum should describe location; it need not also select nodes, run validation, or own changing traversal state. Do not add selectors, automatic loops, short forwarding methods, or parameter carriers solely to hide literal flags. Compare the whole proposed change with the original call, including new navigation and types.

When eliminating traversal flags, verify ancestor versus current-node behavior, subtree and array boundaries, cleanup, validation order, null semantics, and error category and message. Equivalent final output alone does not prove equivalent validation or failure behavior.

## Choose Type Placement By Cohesion

Apply this comparison to new or edited non-static inner classes, static nested classes, local classes, and nested enums. First consider direct local values or an existing type. Compare nesting a private implementation detail with a separate file; an independently used responsibility normally belongs in a separate file with the minimum visibility needed by its callers; moving it out must not make it a public API by default. Do not replace a tiny temporary carrier with a separate file merely to satisfy this preference.

Nesting may remain when the type truly belongs to its enclosing implementation and reading the non-trivial behavior together reduces navigation, or when a meaningful Builder or a framework contract requires that identity. Neither fewer files nor fewer nested types proves readability. A small cohesive private value may be nested when that keeps its owner understandable; an unrelated flag bag remains a poor abstraction in either location. If outer-instance access is unnecessary and the language permits it, prefer a static nested type to avoid an implicit enclosing-instance reference.

Ordinary tests and mocks do not trigger a type hierarchy rewrite; framework-required nested tests can remain. This is a default preference subordinate to formal project conventions and explicit user rules, not a categorical ban.

## Place Types With Their Responsibility

Before introducing or moving a class, enum, business object, or configuration type, inspect the nearest applicable same-role examples and formal module rules. Check actual consumers and dependency direction, not merely the type's suffix. Respect established naming and placement while preserving framework discovery, serialization, configuration binding, and visibility contracts.

A new feature does not automatically need top-level parser/builder packages, another application service, or a shared module. Keep feature-specific processing near its owner when that reduces navigation; place genuinely shared contracts where their consumers can depend on them without a reverse dependency. Do not make a shared model depend on an upper-layer transport or view model just to reuse a field shape. Neither every business object belonging in a common module nor every parser needing its own package is a universal rule.

Compare the full path before adding a forwarding class or moving one. Preserve a non-trivial parser or builder that owns real work, and avoid moving unrelated historical types for consistency. After a move, check references and affected runtime identities; use appropriate compilation or clean-build verification when stale outputs could conceal a missing or duplicate class.

## Scope And Severity

For implementation and diff review, a helper is in scope when the current change creates or edits it or a changed call site continues to use it. A compact reuse field or constant is in scope when created, edited, or relied on in that role by a changed use site. Other unchanged declarations supply context. Planning, analysis, and explicit review of existing abstractions also include the requested target even without a diff; recommendations do not authorize edits. Do not expand either scope into unrelated historical abstractions.

For parameters, examine scoped application-defined signatures and calls plus declarations needed to understand them. For nested types, implementation and diff review cover types added or edited by the task; analysis or explicit existing-type review covers the requested target. Merely using an unchanged nested type does not activate a historical nesting cleanup.

Report a needless extraction as `P2` when it conceals ordering, side effects, failure policy, lifecycle ownership, different failure causes, error categories, recovery actions, or information needed to judge correctness. Use `P3` when it only adds navigation and local reading cost.

Assign a finding only to an evidenced rule violation or concrete readability or behavior problem. Another valid representation or a user-requested improvement alone is not a `P2` or `P3` issue. Clear fixed path strings can remain without a required typed contract or demonstrated defect; an enum may be discussed as an option without grading the existing form. This does not exempt opaque flags, hidden semantics, or applicable explicit/default rules.

Use `P3` for unclear parameter presentation or unjustified nesting that only affects reading. Nesting preferences alone are optional suggestions; applicable style violations are at most `P3`; wrong flag semantics, changed validation order, unintended object retention, or other demonstrated behavior and lifecycle risks follow impact-based severity.

## Sources And Local Choices

Fowler's [Inline Function](https://refactoring.com/catalog/inlineFunction.html) and [Extract Function](https://refactoring.com/catalog/extractFunction.html) are complementary choices, not a requirement to minimize every method. [Introduce Parameter Object](https://refactoring.com/catalog/introduceParameterObject.html) illustrates grouping values with a shared meaning. Apply the caller and behavior tests above instead of a numeric size or argument limit. The [Pragmatic Programmer DRY excerpt](https://media.pragprog.com/titles/tpp20/dry.pdf) distinguishes duplicated knowledge from coincidentally similar code. Use that distinction with both reading and change costs; showing compact delegation or fixed wording locally is a preference, not a ban on useful shared contracts. Source links are background, not a requirement to browse during implementation
