# Deterministic Style Checker

Read this reference when using `--base`, `--line-range`, or `--exclude`, when scope cannot be established, or when checker errors, exact CLI behavior, or rule identifiers need investigation. Default advisory checks can run without loading it; read this reference before choosing enforcement.

## Commands

Use the checker on changed Java files, selected ranges, or explicit paths:

```text
py -3 "<skill-directory>\scripts\check_java_backend_style.py" --changed [--base <ref>] [--repo <path>] [--exclude <path>]... [paths...]
py -3 "<skill-directory>\scripts\check_java_backend_style.py" --line-range "<file>:<start>-<end>" [...]
py -3 "<skill-directory>\scripts\check_java_backend_style.py" [--exclude <path>]... <full-path> [<full-path>...]
```

`--changed` selects staged, unstaged, and untracked Java changes after `HEAD`. With `--base`, select the merge-base between that ref and `HEAD` through the current worktree. Positional paths narrow the selected files. In changed mode, resolve relative paths and exclusions from `--repo`; in explicit-path mode, resolve them from the current directory.

`--line-range` checks only the supplied changed lines and cannot be combined with `--exclude`. Method-level findings are reported when the selected range intersects the containing method. Exclusions win over inclusion, may name absent files, do not accept globs, and must resolve inside the selected repository where applicable.

The checker is read-only. It must not infer authorship by scanning the whole project or report unrelated historical, generated, or vendored code. An explicitly requested unchanged file or method can be assessed with explicit paths or ranges; it is not excluded merely because `--changed` finds nothing. If the intended change surface cannot be established, request a baseline or explicit target instead of guessing.

Planning, analysis, and review do not require a checker run merely because the Skill loaded. Run it only when deterministic style evidence is relevant to the selected target; do not use `--changed` to claim an unchanged target passed. Plans describe future checks, and tests against current code cannot validate an unwritten implementation. Semantic judgments and mode selection remain outside the checker's rules.

Changed-mode diffs use `--text`, with external diff and text conversion disabled, so a binary Git attribute cannot silently hide Java text changes. Unexpected non-text diff output is an input error, not a clean result. Brace findings carry evidence from the control header through its corresponding statement body, allowing body-only edits and brace deletions to intersect the selected scope without scanning unrelated statements as new findings.

Business before/after snapshots, relevant input/output evidence, event correlation, truthful outcome labels, and familiar but precise naming require semantic review. The checker does not require paired logs, count log calls, ban uncommon words, or prove that a recorded value reflects the intended point in time. Logging also does not replace input/output correctness tests.

## Rule Identifiers

- `STYLE-COMMENT-001`: a Java comment ends with `。` or `.`
- `STYLE-METHOD-001`: adjacent method declarations are not separated by exactly one blank line
- `STYLE-CATCH-001`: a behavior-changing `catch` lacks a local intent comment before the changed behavior
- `STYLE-GUARD-001`: at least three terminating method-entry guards lack one leading cluster comment
- `STYLE-INTENT-001`: a method with at least 15 non-blank code lines and three control-flow nodes has no top-level stage intent comment
- `STYLE-BRACE-001`: an `if`, `else`, `for`, `while`, or `do while` body is not enclosed in braces

The guard rule permits pure local-value extraction between guards. `STYLE-BRACE-001` ignores comments, strings, text blocks, and the `while` condition belonging to a `do while` statement. JavaDoc, logs, catch-local comments, and nested comments do not satisfy the top-level intent rule. The checker conservatively detects complete absence only; it cannot judge comment quality, stage coverage, whether a comment should describe only the current invariant or retain a real legacy compatibility fact, whether adjacent calls belong to separate processor stages, whether a private helper should be written out at its use sites at any reference count, whether a reuse-only message constant should remain visible at its failure sites, whether current variation justifies a design pattern, or whether a ternary expression is harder to read than an `if`. It also cannot determine a change's semantic neighborhood, relationships between fields without direct references, the diagnostic purpose of legacy logs, or whether local project guidance is current and applicable. Error-message audience or clarity, distinguishable causes, recovery actions, error-code alignment, diagnostic sufficiency, sensitive-information disclosure, remote-call log coverage, raw-payload policy, failure classification, mapping evidence, and downstream diagnostics require semantic skill review. Reference counts, call-site readability, structure choice, line wrapping, retries, suppression, compensation, degradation, and other semantic decisions also require skill review.

Short predicates that compose a useful business or protocol rule must be distinguished from null-safe getters and delegation wrappers by semantic review. The checker does not decide extraction from line count, boolean-operator count, naming prefixes, or reuse count.

Initialization entrances and recursive workers require comparison of the complete call path and traversal state. The checker cannot decide whether they should merge, prove root or ancestor-state equivalence, or justify a split from different signatures or recursion alone. Do not add method-count or name-based rules for this decision.

Message rewrites require semantic comparison with the reachable failure conditions, audience, and correction: smoother wording or added brackets do not prove completeness. The checker does not detect omitted state or naming requirements, preserve AND/OR meaning, or distinguish a permitted-scope statement from an actual diagnosis. Do not add keyword, bracket-count, or fixed-message templates for these checks.

Locating a reported failure in source also requires semantic review: inspect a representative message, find its stable reason/template in source or the owning catalog, and trace the failure condition. The checker cannot distinguish a useful error identifier from a generic category or prove that fragments assembled across helpers remain easy to locate. Do not add concatenation-count rules or treat passing message assertions as proof of this lookup.

Optional alternative designs do not automatically constitute findings; semantic review must identify an evidenced violation or concrete problem before assigning severity. Guidance metadata validation does not check Git commit existence, ancestry, remote freshness, or infrastructure changes.

The checker detects fixed patterns and does not read repository instructions or formatter configuration. By default every result is `ADVISORY` and exit 0 can include candidates. Inspect the output; zero is not proof of correct Java or complete documentation. Select only rules confirmed by the user or project with repeatable `--enforce-rule RULE_ID`; selected findings are `ENFORCED` and cause exit 1. Other candidates remain visible. Unknown rule IDs are usage errors (exit 2).

For example, a project that requires braces but permits JavaDoc periods can use `--enforce-rule STYLE-BRACE-001`. Do not enforce COMMENT merely to obtain a uniform result. `--enforce-rule all` explicitly restores the previous fail-on-any-finding behavior. Existing scope arguments and rule identifiers are unchanged, but the default exit behavior has changed: existing CI/hooks that intentionally require every rule must add that option. Do not modify hooks without task authorization.

COMMENT, METHOD, and BRACE are style-policy checks. CATCH, GUARD, and INTENT are structural prompts for semantic review; their thresholds cannot prove that an explanation is needed or useful. Enforce their presence only if that particular mechanical requirement is explicitly binding, not merely because the project asks for readable comments. No flag establishes correctness or assigns P2/P3. Report selected enforcement, actual exit code, candidate count, and reviewed disposition separately.

Parameter meaning, object properties versus invocation or traversal context, flag-removal equivalence, and the benefit of nested classes or enums require semantic review. The checker does not count boolean literals to force enums or wrappers, reject all nested types, or establish that a project hint's named API or offline-build assumptions still apply.

Repeated decisions, branch concentration, structural-literal meaning, and whether a named boolean improves the whole path require semantic review. The checker does not count repeated conditions or flag every numeric literal; a passing result does not exempt dense ternaries or scattered validation and execution from final review.

Incremental checkpoints are an implementation workflow, not a checker rule. The read-only checker observes a selected code snapshot and cannot prove that earlier stage handoffs were reviewed during editing.

Whole-path readability, the necessity of diagnostic state or exception wrapping, correlation across failure logs, and the distinction between task decisions and durable project hints require semantic review. A passing checker also cannot prove incident causality or behavior hidden behind test mocks. Do not add try-count, variable-count, or log-keyword rules for these decisions.

Comment wording, pronoun clarity, useful information, and evidence for claimed reasons or guarantees require semantic review. Do not use a word blacklist or add filler to silence an intent finding. Missing-comment reports are candidates for inspection: preserve required documentation, verify the hidden rule, and explain it concretely; the checker does not prove that a comment is accurate or readable.

Method cohesion, cohesive parameter values, changing snapshots, loop-versus-stream choice, resource ownership, suppressed failures, timeout uncertainty, retry amplification, and idempotency require semantic review. The checker does not enforce method-size or parameter-count limits, extract every literal, require streams, close every `AutoCloseable`, or prescribe retry counts. Source-informed recommendations remain subordinate to current contracts and explicit project rules.

Separating a database query, remote call, or non-trivial preparation from an enhanced-for source is a semantic readability preference. The checker does not classify methods by name, flag every source call, or prove lazy evaluation and resource-scope equivalence. It adds no automatic rule for this preference; review must distinguish simple accessors and preserve repeated conditions in other loop forms.

Restriction provenance and applicability, units and reached-limit outcomes, shared-mechanism versus scenario-policy boundaries, synchronous callback readability, and module/type placement require semantic review. The checker cannot justify a threshold from a constant or test, establish approval from a tentative reply, or infer architecture rules from package names. Do not add number, callback, class-suffix, or directory keyword rules for these decisions.

## Exit Codes

End-to-end field provenance and final assignments, loss of identity/cardinality, concrete absence shapes, comparable units, mixed versions, representation round trips, purpose-specific predicates, hidden output parameters, and exception-boundary changes require semantic review. The checker does not prove them from setters, class names, test counts, or log presence, and does not add keyword rules for these decisions.

- `0`: scan completed without enforced findings; advisory candidates may remain
- `1`: at least one finding matches an explicitly enforced rule; reports retain file, line, rule and evidence
- `2`: usage, input, path, Git, or environment error

Excluding every selected Java file produces no findings and must produce a clear message. Run semantic review separately for lifecycle, naming, and comment-quality decisions that are outside deterministic checks.

Behavior-change authorization, shared-policy reach, old/new compatibility, and whether a test edit masks a regression require semantic review. The Python checker does not prove them. Use evidence-and-verification.md and, for final behavior-sensitive acceptance, the available code-change review workflow; no new automatic rule or exit code is introduced.
