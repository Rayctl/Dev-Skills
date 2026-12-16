# Deterministic Style Checker

Read this reference when using `--base`, `--line-range`, or `--exclude`, when scope cannot be established, or when checker errors, exact CLI behavior, or rule identifiers need investigation. Default review checks can run without loading it; read this reference before selecting optional style rules or enforcement.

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

## Profiles And Rules

`--profile review` is the default: only CATCH, GUARD and INTENT candidates are displayed. They prompt semantic inspection and never establish that extra comments are needed. COMMENT, METHOD and BRACE are optional style policies; they are silent unless selected.

| Rule | Detection | Default review |
| --- | --- | --- |
| `STYLE-COMMENT-001` | Comment ends with `.` or `。` | Off |
| `STYLE-METHOD-001` | Adjacent method declarations lack exactly one blank line | Off |
| `STYLE-BRACE-001` | Control-statement body lacks braces | Off |
| `STYLE-CATCH-001` | Behavior-changing catch lacks a local explanation | Candidate |
| `STYLE-GUARD-001` | At least three terminating entry guards lack a cluster explanation | Candidate |
| `STYLE-INTENT-001` | At least 15 effective lines and three control-flow nodes lack a top-level phase comment | Candidate |

The guard detector permits pure local extraction between guards. JavaDoc, log calls, catch-local and nested comments do not count as top-level stage explanations. The brace detector masks comments, strings, text blocks and the trailing condition of do-while. These are detection limits, not mandatory documentation density or proof that valid Java is wrong.

Selection is additive:

- `--profile personal`: report all six legacy candidates, without blocking by itself. Use only when that style set is wanted
- `--include-rule RULE_ID`: add one advisory rule; repeatable
- `--enforce-rule RULE_ID`: enable and enforce one confirmed binding rule; repeatable
- `--enforce-rule all`: preserve the legacy all-rule gate, including personal punctuation/spacing. This is a compatibility option, not a universal strict mode

For a project requiring braces but permitting JavaDoc periods and two blank lines:

```text
python check_java_backend_style.py --changed --repo <repo> --enforce-rule STYLE-BRACE-001
```

For the user's explicitly chosen punctuation preference without a blocking gate:

```text
python check_java_backend_style.py --include-rule STYLE-COMMENT-001 <file.java>
```

The checker does not discover formatter or AGENTS rules. Establish policy first; keep project-compliant code even if an explicitly selected profile reports it. Standard English JavaDoc may use full sentences ending in periods. Collection naming is not an automated rule.

## Evidence Boundary

The script detects the six listed patterns and their selected line ranges. It cannot determine intent, business correctness, comment accuracy, method extraction, naming clarity, parameter meaning, logging sufficiency, error contracts, field provenance, lifecycle ownership or whether a new behavior was authorized. Those decisions belong to the relevant semantic references linked from SKILL.md; do not append a new keyword rule or capability disclaimer for every discovered example.

Inspect each candidate against the current code, contract and policy. A clear direct conversion or self-explanatory guard may need no prose; a missing explanation that hides a real failure guarantee may matter. The same structural match can therefore be harmless or actionable. Optional alternative designs are not defects. The checker does not assign P2/P3 or prove that planning, stage checks, integration tests, or final readback occurred.

Report selected profile/enforcement, candidates actually reviewed, executed tests, and gaps separately. Configuration metadata validation cannot prove Git ancestry or freshness. Tests with mocked boundaries cannot prove real provider behavior; a green style check cannot prove final output or incident causality.

## Exit Codes And Compatibility

The command-line entry point writes both stdout and stderr as UTF-8, including redirected output. Decode captured output as UTF-8; diagnostics can contain Unicode source text and paths independently of the host code page. Importing the module does not reconfigure the caller's streams.

- `0`: scan completed with no enforced candidates; advisory candidates may exist
- `1`: at least one candidate matches an explicitly enforced rule
- `2`: invalid arguments, selected profile/rule, path, Git or environment failure

Existing scope flags, rule IDs and enforcement exit semantics remain. The default display set changed: style policies are now opt-in. `--profile personal` restores the former advisory set; `--enforce-rule all` restores the former all-rule gate. Do not silently edit CI/hooks to adopt either.

An empty changed set or complete exclusion is reported explicitly. With files selected, a no-candidates result only concerns active rules; it is not a general correctness verdict. The tool is read-only. Reuse the project's existing formatter/linter when it already owns mechanical policy, and preserve this tool's changed-scope behavior where useful instead of imposing duplicate style checks.
