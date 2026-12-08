# Control Flow And Line Wrapping

Read when scoped code or proposed behavior needs assessment of a ternary, branch, loop, structural count, index, separator, scattered repeated decision, or line wrapping. Analysis of an explicitly requested existing path does not require a diff; read-only tasks do not authorize restructuring it.

## Ternary Expressions

Use a ternary for a short value choice when the condition, absence/default behavior, and both results are easy to read. Comparisons, null checks, or a simple accessor do not automatically make it unclear:

```java
String statusText = enabled ? "启用" : "停用";
String name = user == null ? null : user.getName();
```

A braced `if` may be clearer with long receivers, nested choices, multiple actions, non-obvious defaults, or side effects. It is also appropriate when the project or user prefers it. Compare the complete alternatives, including extra mutable state and distant assignment; do not grade by operator count or line length alone.

```java
String customerBranch = null;
if (customerBranchByWarehouseCodeMap != null) {
    customerBranch = customerBranchByWarehouseCodeMap.get(addressCode);
}
```

Preserve evaluation count, lazy branch evaluation, null behavior, and side effects when changing form. Report P2 for evidenced hidden or altered behavior and P3 for a concrete reading problem or applicable style requirement. Another equally clear form is an optional suggestion.

## Keep One Processing Path Together

When an unchanged discriminator selects the same path more than once in a method, compare the current layout with one branch containing that path's validation, value extraction, and action. Prefer the concentrated form when it reduces backtracking and preserves validation order, error precedence, evaluation count, and side effects. Mutually exclusive shapes can use a braced `if` / `else if` / `else` with each path completed locally; a final branch rejects unsupported shapes.

For example, after splitting a qualified identifier, a two-part path can validate and name its prefix and local name, resolve the prefix, then create the result. A one-part path handles an unqualified name. Repeating the two-part test on either side of a mutable `validName` variable can scatter this path without providing a useful phase boundary.

A named boolean may clarify a meaningful condition, but merely changing both tests to `hasPrefix` does not concentrate the path. Decide the layout first. Introduce a boolean only when it exposes a useful fact, not solely to hide repeated syntax.

Repeated tests can remain when they serve distinct necessary phases: all inputs must be validated before any action, shared prevalidation protects multiple paths, or intervening work can change the tested state. Do not merge independent guards, move I/O before validation, cache a changing predicate, or duplicate shared validation just to remove a repeated condition. Read the intervening code and relevant contracts before deciding.

## Explain Structural Values Locally

For counts, indexes, separators, and other literals that control structure, make the relationship understandable at the use site. Use meaningful local names for the extracted parts and a concise comment when the protocol or shape is not evident:

```java
// A qualified name contains a prefix and a local name separated by a colon
if (nameParts.length == 2) {
    String prefix = nameParts[0];
    String localName = nameParts[1];
    // Validate both parts before resolving the prefix and creating the result
}
```

This is an illustrative branch fragment, not a complete implementation. The comment explains why two parts are expected; the names explain their roles. Do not invent a constant, enum, wrapper, or helper for every `0`, `1`, or `2`. A constant is appropriate when a value has an independently governed contract, configurable limit, or identity used across responsibilities. Names and comments must match the actual accepted structure and preserve invalid-input handling.

For example, a named physical constant or externally governed timeout limit has a meaning independent of one expression; a local part index may already be clear from `prefix` and `localName`. Equal literals are not necessarily the same concept, and sharing a constant must not couple unrelated limits. Fowler's [Replace Magic Literal](https://refactoring.com/catalog/replaceMagicLiteral.html) illustrates the independent-concept case with standard gravity; it does not require extracting every literal

## Choose Loops Or Streams By The Whole Path

Use the repository's established style and the clearest form for the actual operation. A short pure transformation or collection can use a stream; validation with distinct failure reasons, ordering-sensitive updates, early exit, or side effects may read better as a loop. Do not convert a loop to a stream just to shorten it, or extract trivial methods merely to make a pipeline look fluent. Verify encounter order, duplicate handling, evaluation count, null behavior, and exceptions when changing form. Never introduce parallel execution solely as a stylistic change

## Separate Data Acquisition From Traversal

For an enhanced `for` whose source performs a database query, remote call, or non-trivial data preparation, first assign the result to a meaningfully named local variable, then traverse it. This default preference makes the acquisition boundary, result state, and traversal visible independently and supports inspecting the result before processing. Use the actual return type and its established collection suffix; do not claim a state such as `validated` or `latest` that the acquisition has not established

```java
List<ApiSchemaDocument> activeSchemaList =
        apiSchemaRepository.queryActiveByApiCodes(apiCodeCollection);

for (ApiSchemaDocument schema : activeSchemaList) {
    // Apply the existing processing logic
}
```

The enhanced-for source expression is evaluated once before traversal, not once per element. Splitting this expression is a readability choice, not a fix for repeated queries. Existing collection variables and simple in-memory accessors such as `order.getItems()` may remain directly in the loop. Judge actual behavior rather than method-name prefixes: a getter that performs I/O still needs an acquisition boundary. Do not create a helper, copy a collection, or add an intent comment solely to perform this split; hidden contracts retain their normal comment requirements

Keep the assignment at the original execution point and inside the same guard, transaction, lock, `try`, and resource scope. Preserve evaluation count, order, null and exception behavior, and lazy consumption. A named cursor, stream, or lazy iterable is not a materialized snapshot: do not collect it into a List, pre-read all pages, or move it out of its owned resource scope merely for this preference. Calls in `while` or classic-for conditions may intentionally fetch another page or observe changing state on each iteration; never hoist them as though they were an enhanced-for source

Implementation and diff review cover added or changed task-owned traversal; explicit analysis or review of existing traversal includes the requested target. An optional preference is a suggestion; an evidenced local reading problem or applicable style-rule violation is at most `P3`; actual ordering, resource, or failure risks follow impact-based severity. Review the acquisition boundary during final control-flow readback even when the style checker passes

## Final Control-Flow Review

After editing, trace each changed path from condition to outcome. Check scattered repeated decisions, meaningful structural literals, and dense ternaries as well as braces and wrapping. Reapply the ternary rule to expressions combining null handling with allocation or calls; do not overlook them merely because the style checker passes.

A demonstrated local reading problem is `P3`. Hidden validation order, error precedence, state, or side effects follow actual impact and may be `P2` or higher. Repetition or literals alone are not findings; another valid layout is not automatically a defect.

## Braces

Follow the repository/user brace convention. When braces are required, apply them to every `if`, `else`, `for`, `while`, and `do while` body, including a single `return`, `throw`, `break`, or `continue`. Without an established policy, preserve readable existing style and judge actual control-flow risk; missing braces alone are not a universal defect. An `else if` chain is valid when every actual branch body is braced; no extra wrapper is needed around the chain.

```java
if (request == null) {
    return emptyResult();
} else if (request.isCached()) {
    return cachedResult(request);
} else {
    return loadResult(request);
}
```

The deterministic checker reports a missing body brace as `STYLE-BRACE-001`. It ignores comments, strings, and text blocks; changed mode excludes unchanged historical code, while explicit paths or ranges assess the selected target. Braces do not replace intent comments when a branch has a non-obvious business consequence.

## Line Wrapping

Use the repository's formatter or documented maximum line length first. If no project limit exists, use the active IDE's normal code viewport as a practical guide, but never optimize for a guessed pixel width.

- Keep a variable, receiver, method name, and short argument list on one line when the complete expression fits and remains easy to scan
- Wrap when the line exceeds the project limit, hides an important argument boundary, or contains multiple independent operations
- Prefer wrapping at argument or chain boundaries and align continuation lines consistently with nearby code
- Do not break a short `receiver.method(...)` only because the receiver or method name looks long
- Do not keep a visually dense one-line expression merely to avoid wrapping; split the computation into named steps when that exposes data flow better

Line wrapping is a readability decision, not a fixed screen-size rule. The checker does not enforce a universal column count; semantic review must follow the local formatter and surrounding style.
