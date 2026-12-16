# Java Naming Reference

Read when a name in scoped code or a proposed implementation uses generic or unfamiliar vocabulary, an enum lookup or rename is under assessment, or a caller cannot understand the complete responsibility from the call site. Existing names can be assessed without a diff; do not rename them during read-only work. Otherwise clear identifiers do not by themselves trigger this reference.

## Call-Site Test

Read only the receiver, method name, parameter roles, return type, and result use. The call site should reveal:

- the concrete subject, product, or decision
- the primary action and meaningful result or state change
- persistence, remote I/O, transaction, compensation, fallback, retry, or other caller-relevant side effects

Do not make the caller depend on an implementation jump or JavaDoc to learn the basic responsibility. A clear receiver may supply one unambiguous subject, but `Batch`, `List`, `Data`, `Info`, `Context`, `Item`, and `Result` describe shape only.

Apply the same semantic check to fields, parameters, and local variables. When the type does not fully identify the value, the name should reveal its data, state, source, scope, or intended consumer. Do not use generic carriers merely because the static type is broad.

Use the same established domain term for the same concept across the changed path. Do not alternate synonyms that suggest different responsibilities, or add every implementation detail to a name. Include only distinctions the caller needs; receiver context and types may provide the rest. Names such as `validated`, `latest`, or `saved` describe an established state, not an intended next step. Rename or separate a value when its role changes rather than letting a stale name claim a guarantee the code has not established

## Prefer Familiar, Precise Words

When two names express the same contract accurately, prefer words the project's developers can understand on first reading. Use a familiar action plus the concrete business subject and only caller-relevant distinctions. Do not choose a rare synonym to sound technical, use unexplained abbreviations to shorten it, or pack the implementation into a sentence-length name. Apply this to new or changed method names and related identifiers; do not rename unrelated history.

Read the primary call site again: must the reader first translate an unfamiliar word to understand the operation, and is there an equally accurate common expression? For example, only when these are the actual responsibilities:

| Actual responsibility | Less direct name | More direct name |
| --- | --- | --- |
| Fill missing address fields from already available data | `hydrateAddress` | `fillMissingAddressFields` |
| Repair an inconsistent schema revision | `reconcileSchemaRevision` | `repairSchemaRevision` |
| Construct a shipment request in memory | `instantiateShipmentRequest` | `buildShipmentRequest` |
| Construct an order request from already available values | `assembleOrderRequest` | `buildOrderRequest` |

Do not default to `Assembler` or `assembleXxx` merely to give ordinary construction an architectural label. When construction is the actual responsibility, prefer `buildXxx`; for a target-shape conversion, consider `convertToXxx`. A dedicated `XxxBuilder` type may be appropriate when it already owns meaningful construction, but renaming alone does not justify creating that type, another wrapper, or a standard Builder pattern. Keep required framework names and precise established project terms. If the operation also queries, persists, or calls remotely, preserve that visible contract rather than mechanically replacing its name with `buildXxx`.

These examples are not substitutions or a forbidden-word list. If reconciliation compares two sources, resolves conflicts, and synchronizes both, `repair` may be inaccurate. If hydration loads data remotely or persists changes, a name suggesting only in-memory filling hides relevant behavior. Preserve the existing operation, absence rules, and side effects when renaming.

Keep established business terms, Java and technical vocabulary such as `serialize`, `rollback`, and `commit`, and required interface or third-party signatures when they carry precise shared meaning. Check comparable current names before inventing a simpler synonym; simplify the surrounding action when possible. Do not replace a precise term with `process` or `handle` merely because those words are familiar. An unfamiliar-to-one-reader term is not automatically a defect; explain the concrete reading problem and an equally accurate alternative.

This is a readability preference subordinate to explicit user and formal project requirements. Optional vocabulary alternatives are suggestions; a demonstrated local comprehension problem is at most `P3`; a misleading name that hides a caller-relevant contract follows the impact-based naming severity below. Do not add a dictionary or keyword-based Python rule.

## Generic Actions

Generic verbs need a concrete subject, product, rule, or outcome:

- construction: `build`, `create`, `make`, `prepare`, `generate`
- conversion: `convert`, `map`, `transform`
- lookup or decision: `get`, `find`, `query`, `load`, `resolve`, `check`, `validate`
- mutation: `save`, `update`, `delete`, `apply`, `merge`, `sync`, `refresh`, `finalize`
- orchestration: `process`, `handle`, `execute`, `run`

Apply the action to the actual contract:

- `build` names the concrete product and primarily constructs it; a business-input `XxxBuilder#build(...)` is not automatically exempt
- `convertToXxx` and `mapToXxx` name a concrete target shape and use `To`, not `2`
- `transform` names the actual transformation or target form; adding only a broad subject is insufficient when the action remains unknown
- boolean decisions prefer `is`, `has`, `can`, or `should`; throwing validation names the checked object or contract, such as `validateRequestContract`
- mutation and orchestration names identify their target and must not disguise persistence, remote calls, transactions, compensation, or degradation as ordinary calculation
- a shape or quantity suffix does not make a name specific: `saveBatch`, `buildData`, and `processList` remain unclear

## Name The Actual Transformation

Prefer an observable operation or named target when `normalize` would leave the rule unclear:

```text
normalizeSystemContext -> fillMissingSystemIdentity
normalizeHeaderNames   -> convertHeaderNamesToLowerCase
normalizeCodes         -> trimAndDeduplicateCodes
normalizedConfig      -> configWithResolvedDefaults
```

These are conditional examples, not a forbidden-word list. `normalize`, `Assembler`, and other technical words may remain when they accurately name an established project concept or technical contract and the intended maintainers understand them. Prefer an equally accurate familiar expression; do not rename a precise operation to a misleading simpler verb. Explain necessary domain vocabulary where readers need it.

Do not replace an unclear word with another broad synonym such as `adjust` or `process`. Report the missing meaning and its consequence, not the presence of a word. Hidden defaults, security filtering, compatibility behavior, or state mutation may be P2; an optional vocabulary preference alone is not a defect.

## State And Collection Names

State suffixes and prefixes are contracts, not generic labels. Use `candidate` only while an item belongs to a deliberately broad set and still awaits an explicit selection rule. Include the subject, scope, and container, such as `routeCandidateList`; do not use bare `candidates`. Replace it when the value is actually a condition builder, an already-filtered result, or an ordinary loop item:

```text
candidates -> routeConditions   // lambda parameter that builds route predicates
schemaCandidates -> activeSchemaList   // query already returned active schemas
for (Schema schemaCandidate : activeSchemaList) -> for (Schema schema : activeSchemaList)
```

When the user/project chooses container suffixes, apply them to application-internal collections where they aid reading. Without that policy, retain clear semantic names with or without suffixes; do not rename only to enforce this preference. Examples for the opt-in convention:

- `List<T>` uses `...List`, such as `requestedAppList`
- `Set<T>` uses `...Set`, such as `requestedAppCodeSet`
- `Map<K, V>` and `Map<K, Collection<V>>` use `...Map`

The suffix does not replace semantic naming. Put the subject, established state or source, and map key relationship before it; `dataList`, `itemSet`, and `appMap` remain insufficient. Do not add a container suffix to a serialized field, public API contract, framework signature, or third-party identifier when renaming it would alter compatibility.

Names should also reveal collection cardinality and lookup state. For an index-style map:

- use a singular value noun for one value per key: `Map<Code, Schema> activeSchemaByCodeMap`
- use a plural value noun only when each key maps to multiple values: `Map<Code, List<Schema>> schemasByCodeMap`
- include meaningful state such as `active`, `validated`, `pending`, or `latest` only after the code establishes it

When building an index with `put`, `putIfAbsent`, `Collectors.toMap`, or similar operations, inspect the duplicate-key contract. Duplicates must be impossible by an enforced invariant, rejected, grouped, or resolved by an explicit deterministic rule. If first, last, latest, or highest-priority selection is intentional, make the ordering stable and expose that choice in the name or adjacent intent comment; a neutral `valueByKeyMap` name must not hide arbitrary collision resolution.

When the same query result is subsequently looked up two or more times by one stable business key and the relationship is one value per key, prefer constructing one named map over repeated list scans or a trivial `findXxxByKey` helper. This exposes the access contract at each `get` call and keeps the lookup logic local. Do not convert mechanically when there is only one lookup, encounter order matters, duplicates are meaningful, or the code naturally consumes every element once. `stream().collect(...)` is not required; choose the clearest construction and make duplicate-key behavior deliberate.

For example, a query for several applications followed by repeated `appCode` lookups should normally produce `appByCodeMap`. Before collecting, verify that `appCode` is unique; otherwise reject duplicates, group them, or apply an explicit stable selection rule rather than silently keeping an arbitrary value.

Report a hidden or nondeterministic selection policy as `P2`. Use `P3` when the data contract is sound and only the state, role, or cardinality is unclear from the identifier.

Typical corrections include:

```text
OutboundRequestUrlBuilder#build(config, request) -> buildOutboundRequestUrl
saveBatch                                      -> saveApiConfigChanges
convert                                        -> convertToApiUpdateBO
map                                            -> mapToResponse
```

## Enum Lookups

Inspect nearby enums and repository conventions before choosing a name. Do not assume one global Java convention.

- return the enum value with a local convention such as `getByCode`
- return a property with a result-plus-key name such as `getDescByCode` or `getNameByCode`
- if the repository uses `find` for optional lookup, write `findByCode`; a bare `find` hides the key
- reserve `valueOf` for Java enum-constant-name semantics unless the repository defines a distinct, unambiguous API
- when multiple fields identify the value, include the caller-relevant fields or use an established identity concept

Missing-value behavior follows the repository contract. Make `null`, `Optional`, or throwing-on-missing behavior explicit through the return type, nullability annotation, JavaDoc, or exception contract. Do not change absence semantics solely to improve the name.

## Short-Name Exemptions

A short name is acceptable when its contract is already fixed and unambiguous:

- interface overrides and framework callbacks whose signature cannot be renamed, such as `run`, `handle`, or `execute`
- a standard single-product `Builder#build()` with accumulated state, no business input, and no multi-stage orchestration
- `create`, `save`, `update`, or `delete` on a clearly named `Repository`, `Mapper`, or `DAO` for the conventional single-store operation
- Java, JDK, or third-party methods such as `toString`, `toBuilder`, and `toInstant`

A persistence abstraction that coordinates cross-store writes, compensation, or another special lifecycle must expose that responsibility despite its receiver name.

After implementation, re-read the primary call sites and rename a method if its basic responsibility is not evident there. Split or expose a stage when a generic name hides unrelated actions.

Report a misleading name as `P2` when it hides persistence, absence, exception policy, or lifecycle and could cause misuse. Use `P3` when it mainly adds navigation or local reading cost.

## Sources And Local Choices

The [Clean Code publisher contents](https://www.informit.com/store/clean-code-a-handbook-of-agile-software-craftsmanship-9780132350884) identifies meaningful names, functions, error handling, and boundaries as distinct topics; it is a topic guide, not evidence for detailed rules or a claim that the whole book was reviewed. [Google Java naming guidance](https://google.github.io/styleguide/javaguide.html#s5-naming) supplies Java naming conventions. Concrete caller contracts govern this reference. Collection suffixes, `To` conversions, and avoiding vague `normalize` names are this Skill's defaults or confirmed user preferences, not conventions imposed by those sources on every repository
