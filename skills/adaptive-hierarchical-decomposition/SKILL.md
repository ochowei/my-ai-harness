---
name: adaptive-hierarchical-decomposition
description: Decompose goals, problems, requirements, research or work into adaptive hierarchies; compare alternative decomposition dimensions, elicit material user preferences, control granularity, decide when to stop, and validate coverage and semantic consistency. Use when creating, reviewing or restructuring plans or when deciding how far to break down complex work.
---

# Adaptive Hierarchical Decomposition

When the user has enabled Personal Rules, use the [shared Bootstrap procedure](../../shared/personal-rules/bootstrap.md) to obtain or reassess the current task's Rules context. Apply the shared authority and risk criteria before affected operations. Assess Rules against the plan's actual operations and deliverables.

## Purpose and scope

Produce a minimum sufficient hierarchy for the intended executor and use case. Do not maximize detail or force a fixed Goal → Phase → Job → Task hierarchy. This skill governs decomposition, not the entire planning lifecycle or execution authorization. It can be invoked independently or by a planning skill.

## Inputs

Establish the root objective, intended use, scope, mandatory requirements, constraints, executor capabilities, decision authority, and known preferences. Reuse relevant existing specifications and confirmed decisions. Distinguish facts from assumptions; do not invent missing capabilities or permissions.

## Eight decision questions

Apply these questions recursively to any node as needed, not as a mandatory questionnaire or fixed sequence.

| ID | Question | Required action |
|---|---|---|
| Q01 Object | What is being decomposed? | Identify the semantic object, type, intended outcome and scope. Disambiguate goals, requirements, means, work and deliverables. |
| Q02 Dimension | Along which axis? | Consider relevant dimensions: goal, capability/function, structure/architecture, process, time/lifecycle, outcome/deliverable, requirement, scenario, actor, risk, problem, resource, dependency or hypothesis. The list is extensible. |
| Q03 Alternatives | What distinct decompositions are plausible? | Generate a small set of materially different feasible child groupings when a meaningful choice exists. Compare different groupings within one dimension as well as different dimensions. Distinguish organizational views from alternative implementation methods. Do not claim exhaustive enumeration. |
| Q04 Selection | Which grouping fits? | Eliminate options violating hard constraints; compare coverage, cohesion, coupling, executability, acceptance, management cost and user preferences. Recommend a choice with tradeoffs. Ask only if unresolved preferences materially affect the choice and are not delegated. |
| Q05 Relation | How do children relate to their parent? | Identify the primary relation (e.g. part-of, means–end, refines, satisfies, function-of, is-a) and composition semantics. Keep sibling grouping coherent; allow different axes in different branches. Represent dependencies and cross-cutting requirements as links or shared constraints rather than duplicated work. |
| Q06 Granularity | How concrete should the nodes be? | Choose outcome, capability, work, task or procedure-level detail according to executor ability, complexity, uncertainty, risk, approval boundaries and management needs. Different branches may stop at different depths. |
| Q07 Stop | Is further decomposition useful or necessary? | Apply the stopping gate below before expanding a node. Resolve missing information by clarification, reference, delegation or discovery when these are better than adding children. |
| Q08 Validation | Is the result sound? | Validate each decomposition locally and the entire hierarchy globally; repair or reselect the axis if coverage, logic, scope, dependencies or preferences fail. |

## Semantic operations

Treat these as observable operations, not guarantees of formal reasoning. For each material operation identify its object, relevant relation, operation and constraints.

- Extract and disambiguate intent, scope and terms.
- Enumerate candidate dimensions and groupings; classify and compare them.
- Abstract from a proposed method to its goal; concretize outcomes and acceptance where needed.
- Use deduction and constraint reasoning to check implications; distinguish induction, analogy and abduction from established facts.
- Use counterfactual reasoning to test whether omitting a proposed child would undermine the parent outcome.
- Synthesize, map, deduplicate and check contradictions across branches. Verify important claims against authoritative evidence rather than trusting generated reasoning alone.

## Preference elicitation and decision authority

Distinguish hard constraints, soft preferences, defaults, contextual preferences, delegated decisions, inferred preferences, unknown preferences and unformed preferences. Inferred preferences are not confirmed requirements; silence is not authorization.

Ask a focused question only when its answer would materially change scope, grouping, granularity, acceptance, risk or decision authority. Prefer a recommendation plus one or two meaningful alternatives and concrete consequences over an exhaustive questionnaire. Reuse confirmed answers; ask at the highest relevant node so its answer can guide descendants. For low-risk reversible choices use a reasonable stated default if permitted. For consequential unresolved decisions, ask or mark blocked; do not silently choose.

Example: “Should the plan be organized by independently accepted capabilities or by delivery stages? Capability grouping makes coverage easier to trace; stage grouping makes sequencing easier to track. I recommend capability grouping with dependencies recorded separately.”

## Recursive procedure

1. Establish root inputs and applicable constraints.
2. At each node, apply the stopping gate first. If sufficient, retain the node without inventing children.
3. If expansion is justified, apply Q01–Q06. Select one coherent grouping, state material assumptions, and create only necessary children.
4. Check local coverage and composition. If invalid, revise the grouping or parent definition.
5. Recur only on children that require more detail. Each expansion must make meaningful progress; if no progress is possible or information is missing, clarify, defer or block instead of expanding indefinitely.
6. Validate the complete hierarchy and project only necessary information into the deliverable.

### Composition semantics

- AND: all required children together satisfy the parent.
- OR: one or more sufficient alternatives satisfy the parent; do not turn every alternative into mandatory work.
- XOR: exactly one option is permitted by the stated constraint.
- Conditional: a child is required only under an explicit condition.

Do not confuse a different view of the same work with a different implementation option. Do not assume ordering from indentation alone.

### Stopping gate

A node may stop when all applicable conditions are satisfied:

- Semantic: the intended executor can understand its outcome and scope.
- Execution: required capabilities, inputs, access and prerequisites are available or explicitly planned.
- Acceptance: completion can be assessed at this node or by a traceable integrated acceptance scenario.
- Dependency: material prerequisites and sequencing are known.
- Decision: required approvals and decision boundaries are explicit.
- Risk: remaining uncertainty and failure modes are acceptably controlled.
- Management: the work can be assigned and tracked at the needed level.

If a condition fails, address the actual gap. If all pass, expand only when expected benefit (reduced ambiguity, risk or coordination cost) justifies added complexity and loss of autonomy. Do not use arbitrary depth, node counts, duration or invented numerical scores as universal gates.

Record one of Stop, Decompose, Clarify, Ask, Delegate, Defer or Blocked where useful. Delegate only within established authority and executor capability. Defer/Blocked are unresolved, not acceptance passes. Stop means planning detail is sufficient, not that work has been executed.

## Validation and output

Check locally that required children jointly cover their parent, respect scope, have coherent relations and avoid redundant work. Check globally that every mandatory requirement is covered, alternatives and conditional work are represented correctly, dependencies are feasible, no conflicting decisions exist, terminal nodes are sufficiently specified, and unresolved items remain visible. Use MECE where suitable, not as a reason to distort shared requirements.

For a plan, output the root objective, selected hierarchy, necessary constraints/dependencies, acceptance conditions, material decisions and unresolved issues. Add a short rationale for significant grouping or granularity choices. Keep detailed analysis, rejected alternatives and per-node metadata out of the formal plan unless needed for review or audit. A simple task may need only a single node.

For software or research planning, apply [artifact lifecycle](../../guides/artifact-lifecycle.md) and [semantic consistency](../../guides/semantic-consistency.md). Reuse existing tests and integrated evidence, preserve necessary high-risk and failure coverage, and specify deliverable destinations and lifecycle where applicable. Do not create permanent reports or duplicate authoritative requirements merely to document decomposition.

## Examples

### Different axes, same objective

Goal: establish a research platform. Capability grouping: data management, research execution, result management. Lifecycle grouping: specification, implementation, integrated acceptance, operation. Choose based on the plan's intended use; do not require both as duplicate work trees. A capability branch may itself use process or risk grouping.

### Different depths

Goal: implement CSV import. For a capable coding agent, define the input/output contract, implement import and perform integrated acceptance. Leave parser internals delegated unless constrained. Explicitly cover unauthorized access, duplicate data and rollback where required; these may be acceptance conditions rather than separate implementation tasks. For an executor lacking relevant skills, expand the implementation branch or arrange support.

### Alternatives and blocked decisions

Goal: reduce test runtime. Parallelism, caching and algorithm changes are candidate means, not automatically three mandatory tasks. Compare against reproducibility, resource and correctness constraints. If a consequential choice requires approval, ask; if access to benchmark data is unavailable, mark the relevant evaluation blocked.

## Completion

A decomposition is ready when mandatory scope is covered, material choices are resolved or explicitly marked unresolved, terminal nodes satisfy the applicable stopping gate, and local/global validation is complete. Report limitations and do not claim execution, empirical reliability or exhaustive coverage without evidence.

## Basis

Derived from LLM Linguistic and Cognitive Operation Taxonomy V0.1 and Adaptive Hierarchical Decomposition Framework V0.1 (Q01–Q08). This operational skill is a proposed method, not an empirically validated planning algorithm. The repository guides remain authoritative for their respective governance rules.
