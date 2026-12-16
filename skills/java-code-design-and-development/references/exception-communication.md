# Exception Communication

Read when scoped code or proposed behavior throws or converts an exception, returns an error response, writes a failure log, documents a failure contract, or involves a `catch` or `finally` path. This includes requested analysis of existing failure behavior. Apply repository-specific exception types, error catalogs, localization, logging ownership, and privacy rules first; recommendations do not authorize edits.

## Separate The Audiences

Treat failure communication as three distinct contracts:

- caller-visible error codes and messages help a person or API consumer understand the outcome safely
- internal exceptions and logs help developers or operators locate and diagnose the failure
- source comments explain why the failure path changes control flow and what guarantee is preserved or skipped

Do not ask one message to satisfy all three. A clear `catch` comment does not repair a vague caller message, and a detailed log does not make it safe to return technical details to a caller.

## Exception Boundaries

Treat every changed `try-catch-finally` as a behavioral boundary. Catch only the failures the branch can handle, preserve unexpected exceptions and caller-relevant error categories, and prevent fallback, cleanup, or recovery failures from masking the original cause. Remove context-free catch-log-rethrow blocks and assign diagnostic logging to one owning layer.

For each added catch, identify its concrete contribution: a required caller contract, recovery, or useful context unavailable at the diagnostic owner. Do not wrap every stage just to give it another message or satisfy a comment rule. A narrow authentication catch that adds a needed account identifier and retains the cause can be useful; wrapping an already adequate domain error in another generic failure may add no value. Keep later validation outside a catch that would relabel it as an earlier operation's failure. Evaluate this together with the complete normal path, not by banning catches or imposing a nesting limit.

## Caller-Visible Errors

Use the project's established language and domain terms. A caller-visible error should identify the failed subject or action, give the most specific cause the current boundary can state truthfully, and include a next step only when the caller can actually take one.

When several sources, destinations, requests, or responses coexist, include the direction, owning operation, phase, or field location needed to distinguish them. An internal role name alone may not locate the user's problem. Shared components should receive the relevant context or let the owning boundary supply it, rather than guessing direction from a generic type or fixed message. Missing generated output establishes an unmet condition, not whether the source was empty, configuration was missing, or a transformation returned null. State the observed failure and only an evidenced cause; use applicable UI/API terminology without exposing restricted internals or imposing a fixed verbose template.

Reject vague business or interface-layer messages such as `invalid parameter`, `operation failed`, `system error`, or `data not found` when the code knows the field, resource, state, constraint, or action involved. Do not claim a resource is missing when it may instead be disabled or inaccessible; describe the combined contract accurately when the source cannot distinguish those cases.

Keep the error code, exception type, HTTP or RPC status, and human-readable message in the same category. A format violation is not `NOT_FOUND`; a state conflict is not an authentication failure. Preserve established public codes and response shapes unless the task explicitly changes that contract.

Never expose stack traces, Java class or method names, SQL, storage structure, internal URLs, credentials, tokens, secret or personal data, sensitive configuration, or an unsanitized downstream `exception.getMessage()`. Do not invent a trace identifier field, but include the project's existing safe correlation identifier in an outer-boundary fallback when available.

Do not treat a structured business error returned by a successful remote transport as interchangeable with `exception.getMessage()`. When changed code handles HTTP, Feign, RPC, or external SDK failures, read [remote-calls.md](remote-calls.md) and preserve the downstream business reason through the repository's caller or diagnostic contract.

An outermost handler for an unexpected, unclassified failure may return a safe generic message such as `The request could not be completed` when it also returns the established stable error code and records the full internal diagnosis. Add retry advice only when retry is safe and useful under the actual operation contract. Known validation, state, permission, dependency, and persistence failures still require their specific caller contract.

## Cause And Recovery Alignment

Trace every condition that can reach a caller-visible error. The subject, stated cause, error category, and suggested recovery must be true for all of them.

When distinguishable causes have different error categories or effective recovery actions, retain that distinction and use separate guards, errors, or a typed failure reason. Do not collapse them behind a compound condition, boolean helper, or shared exception factory merely to reuse wording. Sharing one error is acceptable only when every path has the same caller-relevant meaning, category, and recovery.

If the current boundary genuinely cannot distinguish the causes, describe the combined contract truthfully and preserve the underlying reason for internal diagnosis. Do not recommend refresh, retry, resubmission, or reconfiguration when that action resolves only some paths. Recovery advice must correspond to a recovery mechanism the code or product actually provides.

Lead caller messages with the business subject and action. Include a field name, protocol term, or other technical identifier only when the intended API consumer, support operator, or developer can use it as a useful diagnostic anchor. Do not impose one technical format on end-user messages.

Before changing an established message or splitting an error, inspect error-code compatibility, response contracts, client parsing, localization, and tests. Improve the message without silently breaking a public contract.

## Write And Recheck Understandable Messages

Before drafting or changing a caller-visible message, identify its audience and map the conditions that reach this failure: the operation or field, its location or owner, allowed scope or type, required state, and any other condition needed to understand or correct the failure. Include only applicable information, using existing UI labels or API documentation terms rather than internal predicate or class names. Do not make this a fixed sentence template or enumerate unrelated validation rules.

Make relationships explicit instead of stacking modifiers. A reader should distinguish which interface or operation owns the configuration, where the field belongs, and what property or state is required. Put one main rule first; use another clause or sentence when necessary. Brackets, quotation marks or other separators may help identify actual configuration labels when consistent with the project, but are optional and do not make an incomplete message clear.

Distinguish a permitted-scope statement from a diagnosis of the current failure. "Only request-body object fields support this option" may describe a rule, but does not explain why an object field already in that location fails because it is disabled or unnamed. When the boundary can safely distinguish the cause, prefer a specific explanation. Apply the cause-and-recovery rules above when categories or effective corrections differ; changing prose alone does not authorize changing validation order, error codes, or failure precedence. If sharing a message is valid, its description must cover the relevant failure conditions without asserting that every condition failed. A wording-only task must not silently become a business-logic refactor.

For example, assume an option is allowed only on request-body object fields that are enabled and have a name:

```text
Incomplete: 仅请求正文中的对象字段支持文本传输
Complete scope: 仅支持将请求正文中已启用且有字段名的对象字段配置为文本传输
Specific cause, when established: 当前字段未启用，启用后才能配置文本传输
```

After rewriting, compare each relevant condition with the final message and actual correction. Do not lose enabled state, field-name requirements, location, type, absence semantics, or other necessary qualifications just to shorten or smooth the wording. Preserve AND/OR meaning and supported scope; never replace a truthful multi-cause description with one guessed cause. Read the message without the implementation: can the intended audience locate the configuration and understand the unmet rule or next step? A safe field path can locate the issue, but cannot replace the explanation. Do not add unsupported recovery advice, expose restricted security checks or sensitive values, or require all internal predicates to appear in a public message.

Grade omissions by impact: a lost condition or misleading diagnosis that causes incorrect configuration or recovery follows the existing `P2` alignment rule; merely dense but accurate wording is `P3`. Another equally clear phrasing is not a finding. These are semantic checks, not keyword, bracket-count, length, or fixed-format rules.

## Keep Failure Reasons Searchable

For new or changed error messages and failure logs, keep a complete, stable phrase describing the failed subject and reason, or a complete parameterized sentence template, at the reporting site or in the owning message catalog. A reader starting from the reported error should be able to find that template and follow its uses to the relevant failure condition. Do not scatter the distinguishing sentence across caller-supplied prefixes, operation-name fragments, and helper suffixes merely to reuse prose. A message can be understandable when rendered yet unnecessarily hard to locate in source.

Keep paths, identifiers, actual/expected values, and other dynamic details in placeholders or accompanying fields without breaking up the main reason. Concatenation, format strings, required context prefixes, and shared diagnostic helpers are allowed when they preserve that complete phrase or template. There is no required punctuation, field order, or ban on `+`; the entire rendered message, including runtime values, need not exist verbatim in source.

Generic categories such as `ILLEGAL_ARGUMENT`, a common event title, or a trace/request ID do not identify a particular failure condition. They cannot justify fragmenting an otherwise editable message. A specific error code or event name can help locate a governed error contract, but preserve the complete message template it owns. Follow required localization, shared catalogs, and externally fixed response formats; trace their keys/templates to the reporting branch rather than duplicating messages, inventing identifiers, or changing a public contract for search convenience. If an external format cannot be changed, report the lookup route and any remaining limitation.

```java
// The subject and reason are spread across callers and helper fragments
String prefix = area + "字段 [" + fieldPath + "]";
throw new BusinessException(ErrorCode.ILLEGAL_ARGUMENT,
        prefix + "的类型为 [" + actualType + "]，要求 [" + expectedType + "]");

// The reason stays intact; runtime details explain this occurrence
throw new BusinessException(ErrorCode.ILLEGAL_ARGUMENT,
        "字段类型与配置要求不一致; 区域: " + area + ", 字段: " + fieldPath
                + ", 实际类型: " + actualType + ", 要求类型: " + expectedType);
```

Before completing a message change, inspect a representative rendered error or explicitly reconstructed example. Take its stable main reason, locate the phrase or parameterized template in the affected source/catalog, and trace the caller to the corresponding guard or failure branch. Check the actual scope of a claimed code/event lookup instead of accepting any identifier as sufficient. Preserve valid shared contracts even when several callers use the same template. An assertion that repeats the implementation's concatenation, a passing style checker, or merely reading this rule does not establish this lookup. Assess search difficulty by its diagnostic impact under the existing severity rules, not as an automatic correctness failure.

## Message Visibility At The Failure Site

Compare a fixed message at its throw site with a constant or error factory. Direct wording can make the guard, category, cause, and recovery easy to verify; a shared catalog or factory can keep one error contract consistent across callers. Choose by both reading and maintenance cost under [method-design.md](method-design.md).

Multiple uses or a long name alone do not justify a constant; a demonstrated requirement to evolve one shared error contract consistently does. Reuse of one message also does not prove that all branches have the same cause or recovery action; apply the alignment check above at every use and split the message when those contracts differ.

This rule does not apply to stable error-code enum members, protocol or persistence identifiers, framework-required compile-time values, localization keys, externally governed public identifiers, or established structured message catalogs. Follow a repository-mandated localization or error-catalog mechanism when it owns the caller contract.

```java
// Different causes and recovery actions must remain distinct
if (!Objects.equals(request.getDefinitionVersion(), currentDefinitionVersion)) {
    throw new BusinessException(
            ErrorCode.STATE_CONFLICT,
            "Field definitions have changed; refresh and configure them again");
}

if (field.isGroup() && field.hasValueRule()) {
    throw new BusinessException(
            ErrorCode.INVALID_ARGUMENT,
            "Group fields cannot define a value rule; remove the rule and save again");
}
```

```java
// Too vague for a known validation failure
throw new BusinessException(ErrorCode.INVALID_ARGUMENT, "Invalid parameter");

// Names the field, constraint, and a real correction
throw new BusinessException(
        ErrorCode.INVALID_ARGUMENT,
        "Callback URL must use HTTPS");
```

## Internal Diagnostics

At the layer that owns failure reporting, record the failed operation or stage, the affected subject, safe business identifiers, relevant state, and the original exception. Include only values needed to distinguish and investigate the incident.

Apply [Keep Failure Reasons Searchable](#keep-failure-reasons-searchable) to failure logs as well as caller-visible errors. Correlation identifies the operation; a complete reason/template and its reporting path locate the failure condition.

Preserve the original `cause` when converting an internal exception and the project exception type supports it. If the public exception contract cannot retain the cause, log it once at the diagnostic owner before conversion. Avoid catch-log-rethrow at every layer because duplicated logs obscure ownership and incident counts.

When cleanup or fallback also fails, retain the primary failure and relevant secondary or suppressed failures under the project's exception contract. Do not replace the original exception with only its message text or let a throwing `finally` conceal it. Resource ownership and try-with-resources are handled in [contracts-and-lifecycles.md](contracts-and-lifecycles.md) only when the changed path has that concern; a message-only edit does not require loading resource rules

Do not invent a logging or disclosure policy for remote payloads, credentials, or replayable values. Follow the repository's established policy; if it is unclear, use [remote-calls.md](remote-calls.md) to present the available logging scopes and wait for the user's choice. Prefer explicit diagnostic fields and recommend against raw credential logging, but do not silently substitute that recommendation for a repository or user decision.

```java
catch (StorageException exception) {
    // Persistence failure becomes a stable caller error while the original cause remains available internally
    LOGGER.error("Order persistence failed, orderId={}, status={}",
            orderId, orderStatus, exception);
    throw new BusinessException(
            ErrorCode.DATA_ACCESS_ERROR,
            "Order could not be saved",
            exception);
}
```

## Control-Flow Comments

Keep the `SKILL.md` catch-comment rule independent from message quality. When a catch falls back, retries, suppresses, continues, compensates, or converts an exception, explain the failed operation, next path, and skipped or preserved guarantee locally when those facts are not already clear. Logs and exception messages describe audiences and diagnosis; they do not explain hidden control-flow policy by themselves. Transparent direct rethrows and self-explanatory direct conversions need no redundant comment; do not require comments for unchanged catch behavior or every return mechanically.

## Review Severity

- use the impact-based `P0` or `P1` level for actual sensitive-data exposure, security failure, or broken public contracts
- use `P2` for unsafe disclosure risk, mismatched error categories, collapsed distinguishable causes, lost causes, ineffective or misleading recovery advice, or insufficient diagnostics that can block production investigation
- use `P3` when the meaning remains correct and safe but wording creates only local reading or support cost
