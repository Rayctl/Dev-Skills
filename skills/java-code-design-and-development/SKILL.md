---
name: java-code-design-and-development
description: 规划、分析、实现或审查具体 Java 后端代码，按任务范围检查质量并按需读取细则。
---

# Java 代码设计与开发

For scoped Java backend production/test code and proposed implementations. Generic Java questions and unrelated document work do not trigger it.

## Scope And Authority

User/repository rules take precedence. Source establishes observed behavior, not intended requirements. Preserve accepted decisions across modes; distinguish facts, requirements, proposals, and assumptions. Planning/analysis/review are read-only unless edits are authorized.

Explicit existing-code targets are in scope without a diff. Implementation/diff review cover task-owned staged, unstaged, untracked changes or selected files/ranges/commits/branches. Collaborators supply context; exclude unrelated history, generated, vendored, and third-party code from findings and cleanup.

## Six Quality Concerns

Apply relevant concerns together:

1. **Change basis (改动依据).** Inspect triggers, callers, data, configuration, tests, and special handling before deciding or editing. Derive expected outcomes from accepted requirements/examples. Do not invent limits, defaults, or business reasons. Investigate first; ask about material unresolved choices and pause dependent work.
2. **Business behavior (业务行为).** Preserve caller-visible behavior unless change is authorized; update affected callers/tests. Trace related fields through validation, mapping, serialization, storage, remote calls, caches, logs, errors, and outputs. Check relevant absence/defaults, identity/cardinality, duplicates, units, versions, final assignments, and failures.
3. **Readability and maintenance (理解与维护).** Expose subject, action, result, parameters, and effects at calls. Compare helpers, constants, callbacks, and types by reading and maintenance cost, not counts. Do not hide I/O, mutation, fallback, or lifecycle changes as pure calculation.
4. **Useful documentation (有效注释).** Explain caller-needed contracts and hidden stage intent with accurate, evidence-backed comments. Distinguish state writes from substantial diagnostic stages. Explain hidden catch policy; obvious statements, clear rethrows/conversions need no redundant prose. Counts prompt review, not filler.
5. **Understandable and diagnosable failure (失败与排障).** Align code/type, message, reason, and recovery. Preserve permitted inputs, changes, results, causes, and correlation. Distinguish provider business, protocol, parsing, and transport failures; retain provider evidence. Follow logging/disclosure contracts; do not invent mappings.
6. **Execution reliability and verification (执行可靠性与验证).** Check ownership/order for state, transactions, cross-store work, caches, retries, compensation, locks, and resources. Assess relevant workload/security risks. Test accepted behavior, states, and failures; reread after mutating tools. Identify relevant rollout/compatibility conditions without authorizing deployment.

PRD, Git, and release workflows retain their boundaries. Consume confirmed decisions; do not assume other Skills exist or grant release approval.

## Rule Strength

- **Requirements:** uphold accepted contracts, correctness, ownership, diagnostics, and truthful verification. Findings need evidence and impact.
- **Judgment:** compare methods, comments, names, types, and flow in context. Valid designs may remain; requested improvements are not proof of defects.
- **Preferences:** follow project/user formatting and naming choices. Sentence punctuation, method spacing, braces, and collection suffixes are optional style policies, not universal defects. Preserve readable existing style when no policy decides. The personal checker profile is opt-in. Applicable style violations are at most P3; another valid style is not a finding.

The checker detects patterns, not rule authority or business correctness. Default to review candidates only; style rules require explicit selection. Inspect candidates and enforce only binding mechanical rules; read checker.md before changing profiles/enforcement. Exit 0 may include advisory candidates.

## Apply Across The Task

Infer the mode from the request. Read task-modes.md for planning/analysis, unclear scope, acceptance, delivery impact, or maintenance feedback; its lifecycle table requires no document set.

Before Java edits, inspect context and read the applicable sections using the routes below. Simple edits need precheck/final checks; multi-stage, I/O, state, error, diagnostic, transaction, async, retry, or lifecycle changes need stage checkpoints under evidence-and-verification.md. Recompute scope/routes as concerns appear; refresh affected conclusions, preserving accepted intent.

For behavior-sensitive work, check required versus actual changes, decision evidence, and whether verification challenges implementation assumptions; see evidence-and-verification.md. Recheck at stage boundaries; after the last mutating tool reread methods/diff, check affected callers, and run relevant tests/checker. Acceptance uses available `$code-change-review` or a project equivalent under task-modes.md. Simple/read-only work stays focused; no mandatory report template.

Structure advice creates no findings. Reuse existing extensions; obtain a choice for material new structures unless already selected. Pure review skips this advisory.

## Git Baseline And Project Hints

Reuse Git local/freshness; do not repeat remote checks. Check hints against HEAD, later commits, and worktree. Refresh needs confirmed freshness, HEAD equal to/descending from local, and committed relevant infrastructure; see the reference for missing handoffs/history.

In confirmed worktrees, read project-guidance.md for relevant facility/style hints. Any mode reads related sections; only implementation offers initialization/refresh, once unless authorized. Routine formatting, renames, comments, local branches, and CRUD do not initialize hints. Hints are not authority or cached code facts; masking is not automatically mandatory.

## Reference Routing

Inspect headings, then read relevant sections with exceptions; reuse them until scope changes. A rename needs naming guidance, not all method-design rules. File counts never override contract risks.

- [task-modes.md](references/task-modes.md): task boundaries and lifecycle handoffs as above
- [evidence-and-verification.md](references/evidence-and-verification.md): behavior/context, restrictions/defaults, diagnostics, acceptance evidence, or final-state checks; use matching sections
- [contracts-and-lifecycles.md](references/contracts-and-lifecycles.md): state/representation changes, multi-stage contracts/results, transactions, cross-store/async work, retries, caches, compensation, locks, or resources
- [method-design.md](references/method-design.md): helpers/constants, wrappers/diagnostic scaffolding, callbacks/deferred work, parameters, type placement, or granularity
- [naming.md](references/naming.md): vague/unfamiliar words, state/collection names, enum lookups, renames, or unclear responsibility
- [control-flow.md](references/control-flow.md): changes to branch/loop semantics, unclear ternaries, repeated decisions, literals, or wrapping/style choices
- [comments-and-javadoc.md](references/comments-and-javadoc.md): class/method/doc edits, documentation or stage-coverage analysis, or planned independent actions/hidden contracts; no missing-comment defects in unwritten code
- [exception-communication.md](references/exception-communication.md): failure messages/logs, catch/finally, exception conversion, or error mapping
- [remote-calls.md](references/remote-calls.md): HTTP, Feign, RPC, external SDK, logging, parsing, mapping, or provider failures
- [structure-choice.md](references/structure-choice.md): conditional structure advisory as above
- [project-guidance.md](references/project-guidance.md): relevant local project hints as above
- [checker.md](references/checker.md): enforcement selection, advanced scope, CLI behavior/errors, or rule identifiers

## Findings And Completion

Distinguish evidenced defects, unverified risks, and optional improvements. Grade actual conditions, reach, and impact: P0 for critical widespread urgent harm; P1 for likely wrong behavior, leaks, or broken contracts; P2 for hidden semantics, misleading recovery, unsafe disclosure or maintenance; P3 for concrete local clarity or applicable style issues.

Briefly report relevant checks, actual evidence/tests, and material gaps; simple work needs no six-part checklist. Distinguish compilation, style, semantic review, and integration evidence when limits matter. Valid evals JSON checks structure, not model behavior. Git state, checker exit, counts, and planned tests do not prove completion.
