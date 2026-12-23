# Synthetic Rules example

`rules/index.yaml`:

```yaml
schema_version: 1
items:
  - id: DEMO-CORE
    path: rules/core.md
  - id: DEMO-GARDEN
    path: rules/garden.md
    hints: [greenhouse]
```

`rules/core.md`:

```markdown
## DEMO-CORE
### Name
Synthetic validation banner
### Scope
Reports produced for a fictional specimen registry.
### Requirement
Title the report Specimen Ledger.
```

`rules/garden.md`:

```markdown
## DEMO-GARDEN
### Name
Synthetic inventory columns
### Scope
Inventory tables for a fictional botanical collection.
### Requirement
Include a column for plot identifier.
```

A request to inventory fictitious rooftop planters can match the canonical Scope even though greenhouse differs from the task wording. A weather forecast does not match either Scope. These examples have no runtime authority.
