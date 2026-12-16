# Comments And JavaDoc

Read for Java class, method, JavaDoc, comment, guard-cluster, or non-trivial-body edits, and requested assessment of existing documentation or stage coverage. During planning, load it for proposed independent actions or hidden stage contracts that need documentation; identify those needs without reporting absent comments in unwritten code. Skip imports, annotations, constants, or generated and inherited declarations with no relevant semantics. Read-only modes assess coverage without adding comments.

## Section Lookup

Choose the sections needed for the current decision; read their full conditions and exceptions. Other sections remain available when the scope changes.

- `Separate Current Meaning From Local Style`
- `Separate Documentation Scopes`
- `Top-Level Stage Comments`
- `Write Clear, Natural Wording`
- `Sources And Local Choices`
- `Describe The Current Contract`
- `Comment Maintenance`
- `Formatting And Severity`

## Separate Current Meaning From Local Style

Before updating comments for changed behavior, establish the accepted current rule from the requirement, final implementation, affected callers, tests, and configuration. Old comments are clues to investigate and constraints to recheck, not the outline into which new behavior must fit. If implementation and the accepted contract conflict, resolve that discrepancy rather than changing the comment to endorse either an obsolete promise or an unintended implementation.

Before drafting or rewriting a comment, inspect a small representative set of nearby comments with the same role in the current file. Compare method JavaDoc with similar methods, class documentation with classes, and stage comments with stages; a short field comment is not the template for a multi-step business method. If the file has no useful examples, look at a comparable type in the same package without scanning the whole repository.

Use their layout, language, established business vocabulary, level of detail, and relevant tags as a reference for form. Derive factual claims from the current rule, not the old wording. For example, keep a coherent multi-line method-documentation style instead of introducing a dense one-line summary; a clear one-line JavaDoc can remain for a comparable simple action. Local style does not prove a universal rule or the new method's behavior. Explicit user instructions and formal repository requirements take precedence, and required documentation coverage remains intact.

When styles are mixed, choose the nearest clear and applicable examples without asking the user to resolve ordinary formatting. Do not copy obsolete guarantees, ambiguous shorthand such as an unexplained "clear old / set new", or irrelevant tags merely to look consistent. Keep the actual object and action clear; concision does not require omitting them or fitting every fact on one line. During final readback, compare the changed comments with their surroundings for both consistency and accuracy. Do not reformat unrelated comments or cache the file's comment patterns in project guidance.

## Separate Documentation Scopes

Treat class JavaDoc, method JavaDoc, top-level stage comments, and branch-local comments as different contracts. One scope cannot substitute for another.

Class JavaDoc states the class responsibility and important collaboration boundaries.

Document caller-visible contracts and independent business actions in method JavaDoc when readers need purpose, timing, inputs, absence behavior, state changes, side effects, or failures beyond what the signature and surrounding code clearly express. Prefer a brief useful description for independent business actions; body length or a clear name does not prove that these contracts are evident.

Follow explicit project documentation requirements, including public API obligations. Generated declarations, complete inherited contracts, self-evident accessors, and simple helpers need no repeated description unless the project requires it. A fully self-explanatory action may omit redundant JavaDoc when no documentation obligation applies; do not invent guarantees to fill a template.

Method JavaDoc and body comments serve different reading locations. Important hidden stage contracts still need local explanation, even when the method has JavaDoc. Conversely, a simple linear body does not need extra stage comments just because its method has documentation.

Keep API, Swagger, field, and enum documentation focused on caller-visible meaning and non-obvious defaults, fallback, compatibility, units, or boundaries. Do not repeat enum values already exposed by the type or `allowableValues` unless omission creates a concrete misuse risk.

## Top-Level Stage Comments

Before non-trivial code, divide the method into business stages. Add a top-level comment at a stage's first statement when names and types do not reveal one or more of:

- why the stage exists or which contract it enforces
- its precondition, data source, or state boundary
- the consumer of its result
- ordering, compatibility, or selection policy
- caller-visible side effects or failure consequences

Always inspect independent-source comparisons, filtering or reshaping, compatibility paths, ordered work, hidden selection rules, and calls whose ordinary-looking name hides a special policy.

Treat adjacent calls as separate stages when responsibility changes, an intermediate result is handed off, or ordering, side effects, failure consequences, or compensation boundaries differ. This applies even when the calls share one receiver. Preparation or mapping cannot share one comment with remote execution, persistence, publication, or response construction unless purpose, precondition, result consumer, and failure semantics are all the same.

### State Changes And Diagnostic Logging

When a primary state change is followed by multi-line diagnostic-log assembly, keep the actual write visible before the log block when that matches the event being described and preserves audit and failure semantics. If the log payload's field extraction or serialization could make the write easy to miss, put one intent comment between the write and the log block. Name the changed subject and the diagnostic fact being recorded; do not imply persistence, request transmission, or overall success unless those have happened.

For example, after replacing an address in request parameters, a comment can explain that the following log records which address the request will use and the before/after values. Do not annotate the `put` merely to restate assignment. A clear write followed immediately by a self-explanatory one-line log does not need an extra comment. If a confirmed audit contract requires logging before the write, preserve that order and explain the contract instead of reordering for appearance.

Three or more terminating entry guards are a prompt to inspect the validation boundary, not an automatic documentation obligation. Add one leading comment when readers would otherwise miss a shared prerequisite, validation order, source boundary, or error-classification rule, even with fewer guards. Clear independent required-field checks may need no cluster comment; do not add "validate parameters" to satisfy a count.

Comments explain intent, boundaries, downstream use, or consequences rather than restating syntax. Do not comment self-evident assignments, pure predicates, getters, or direct calls whose full contract is visible. JavaDoc, logs, catch-local comments, and nested comments do not replace a required top-level stage comment.

### Avoid Mechanical Comments

Before writing a body comment, ask what information it adds: identify the business reason, source boundary, ordering guarantee, compatibility role, selection policy, or failure consequence a reader would otherwise have to infer. For self-explanatory code without a documentation obligation, omit a comment that adds nothing.

Apply a deletion test after drafting: would removing the comment lose useful information? Remove redundant comments when no project documentation obligation applies; retain or improve explanations of hidden contracts and required API documentation. Guard counts, method length, and control-flow counts prompt review, not filler. For behavior-changing catches, explain any otherwise hidden failure policy locally; a self-explanatory direct conversion need not repeat the code. A comment that could be pasted above unrelated code without becoming false is too generic. Length or visual spacing alone does not justify comments.

One precise comment can explain several statements enforcing the same invariant. Independent preparation, remote execution, persistence, or response stages still need their own explanations when their hidden contracts differ. Improve names or types when they express the missing fact better; do not extract trivial helpers merely to replace comments.

## Write Clear, Natural Wording

Check both factual content and wording while writing each stage and during final readback. A useful fact can still be expressed mechanically.

- Name the actual object and action. Replace ambiguous subjects such as "状态", "结果", "该阶段", or "后续逻辑" when the reader cannot tell which value or operation they mean
- Use ordinary project language. Expressions such as "消费结果", "承接状态", or "收敛逻辑" are examples of potentially vague wording, not banned words; retain established domain terms when they accurately identify a concept
- State one main point first. Add a second sentence or line when another necessary condition would overload it; preserve qualifiers rather than shortening away null behavior, ordering, compatibility, or failure guarantees
- Explain a specific rule directly. Do not force every sentence into "为了...先...避免...", write numbered stage labels, or paraphrase method names. Genuine causal statements and necessary negative guarantees remain valid
- Verify claims against implementation, callers, tests, configuration, or a confirmed contract. Never invent a business reason, automatic retry, atomicity, or recovery guarantee to make prose sound purposeful. If the reason is unknown, investigate it; describe only supported behavior and ask when the unresolved choice affects correctness
- JavaDoc starts with a concise description of the action or contract, without padding such as "本方法用于". Describe meaningful inputs, absence behavior, outputs, side effects, and errors as applicable; do not fill a fixed checklist with irrelevant sentences. Preserve tags required by repository documentation rules

Read the comment with its code as a maintainer who did not participate in the task. They should identify the object, rule, and supported consequence in one pass without guessing pronoun references or translating abstract prose. Wording improvements must not change the documented behavior.

Examples below assume the stated behavior is established by the code and contract; they are not phrases to paste into unrelated code:

```java
// Vague: 完成校验后执行后续持久化逻辑
// Specific: 全部明细校验通过后再保存，任一明细无效时不写入订单

// Vague: 异常时执行降级处理，保证主流程正常进行
// Specific: 缓存写入失败仍返回渠道结果，不重试缓存写入

// Dense: 消费当前有效状态完成结果收敛并维持接口输出一致性
// Specific: 将渠道响应转换为调用方约定的响应格式，保留渠道返回的业务错误
```

## Sources And Local Choices

These rules adapt Robert C. Martin's public [redundant-comment guidance](https://www.informit.com/articles/article.aspx?p=1327761), [poorly-written-comment guidance](https://www.informit.com/articles/article.aspx?p=1328957), and [obsolete-comment guidance](https://www.informit.com/articles/article.aspx?p=1326509), alongside [Google's JavaDoc guidance](https://google.github.io/styleguide/javaguide.html#s7-javadoc) and [Oracle's API documentation guidance](https://www.oracle.com/technical-resources/articles/java/javadoc-tool.html). They support informative, concise wording, accurate maintenance, and caller-visible contracts. Reading those pages is not a task prerequisite. The preference for brief independent-action JavaDoc and punctuation is local; information value and project documentation obligations decide coverage, not a universal comment quota.

## Describe The Current Contract

Write comments from the accepted current behavior and invariant, assuming the reader did not see the implementation history or working discussion. Do not make a superseded implementation, rejected option, old field, or unused input the center of a comment merely because it was considered during the change.

Treat wording such as "X is not used", "X does not participate", "only Y", or "instead of X" as a prompt to check relevance, not as an automatic violation:

- if X no longer affects the current contract and omitting it cannot mislead a maintainer, remove the comparison and state the positive rule directly
- if X still exists for deserialization, stored-data compatibility, public API stability, migration, fallback, or another current constraint, retain the fact and explain X's present role rather than only saying what it does not do
- if the explanation is only a record of how the implementation changed, keep it in Git history, a migration note, or a decision record instead of an inline code comment
- if coexistence remains confusing, improve the name, type, deprecation marker, validation, or code structure rather than relying on a historical aside

Necessary negative guarantees remain valid. State that a failure path skips a cache write, a branch must not publish, an input is intentionally unsupported, or a compatibility field is excluded when that fact changes caller expectations, safety, ordering, or future maintenance. The test is whether a reader without the change history needs the exclusion to understand or safely modify the current code, not whether the sentence contains negative wording.

For example, prefer `// Select the request encoder from the resolved content type` over `// Only the resolved content type selects the encoder; legacyFormat is not used`. If `legacyFormat` is still accepted for stored-data compatibility, say `// Select the request encoder from the resolved content type; legacyFormat is retained only when reading stored configurations`.

## Comment Maintenance

When a rule, branch, source priority, result, failure behavior, ownership, or ordering changes, reassess each affected comment as a complete explanation. State the current subject, conditions, action, result, and relevant guarantees directly, rather than defaulting to the old sentence plus an exception or a change announcement. Apply this to method JavaDoc and enclosing stage or branch comments as well as comments on the edited line; a comment can become stale without appearing in the initial diff.

Formulate the complete current explanation, then compare it with the prior comment to retain still-valid null, compatibility, ordering, side-effect, and failure constraints. Remove superseded claims, vague exceptions, and task-history fragments. Describe an operation as atomic only when a transaction primitive, lock, or compare-and-set contract actually guarantees it. A small wording edit is sufficient when the complete comment remains accurate and self-contained; do not rewrite accurate unaffected comments or delete required coverage merely to avoid historical wording.

For example, if the confirmed rule now selects an order-specified sender address and falls back to the warehouse address only when it is absent:

```java
// Unclear patch: 使用仓库地址生成发件信息，特殊情况支持订单地址
// Current rule: 优先使用订单指定的发件地址，未提供时使用仓库地址
```

This is a completeness check, not a ban on words such as "also", "new", or "special". In final readback, ask whether a maintainer without the old version or task discussion can understand the current rule from the comment and code, and verify that every condition and guarantee is supported. Preserve real compatibility explanations under the current-contract rules above.

## Formatting And Severity

An unsupported claim about retries, state, ordering, compatibility, or failure guarantees is graded by its actual maintenance or behavioral risk, normally P2 when it can cause a wrong change. Wording that obscures an object or condition is P3 when it only adds local reading cost. Another equally accurate, readable phrasing is not a finding; explain a concrete ambiguity before reporting prose style.

Follow the project formatter and documentation convention for punctuation and method spacing. Complete English JavaDoc summary sentences may end in periods. Omitting final punctuation or requiring exactly one blank line is an opt-in personal/project policy, not a Java correctness rule. Preserve readable existing style when no policy is given; do not ask about punctuation solely to run this check. Inspect explicitly selected style reports against their authority.

Missing method documentation is `P2` when an otherwise hidden lifecycle, state, side-effect, failure, or timing contract could cause misuse. Use `P3` for a concrete local ambiguity or applicable documentation-rule violation; a self-explanatory method without redundant JavaDoc is not automatically a finding. Missing stage or branch comments are `P2` when they hide ordering, compatibility, selection, error classification, side effects, or failure guarantees; use `P3` when they only add local reading cost. A historical comparison is `P2` when it misstates current compatibility or can cause a wrong change, and `P3` when it only distracts from an otherwise clear current rule. Punctuation, method spacing, and wrapping findings are at most `P3`.
