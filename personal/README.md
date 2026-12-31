# Personal Store

This is the owner-approved personal data store (not Plugin source or a generic template).
The canonical Rules and Preference Knowledge were migrated without changing their content from `ochowei/my-ai-preferences` commit `dcf497be29e542f2035d4b501b4e8a819677f24f`. The old repository is retained until the user verifies cutover.

Configure the exact public repository `ochowei/my-ai-harness`, ref `main`, and Store root `personal` in the host's user-owned configuration. Read the Store at one independently resolved immutable commit per invocation. Do not infer authorization from this directory or from the installed Plugin. This directory is excluded from Plugin resource packaging; data changes do not require a new Plugin release.

The [Personal Rules contract](../shared/personal-rules/contract.md), [Bootstrap](../shared/personal-rules/bootstrap.md), and [Preference Knowledge contract](../shared/preference-knowledge/contract.md) define authority, reads, and scoped writes. Index paths are relative to this Store root. Rules need explicit reviewed approval; Preference Learning and Consolidation cannot write Rules or Harness code. Publish only authorized, publication-safe data.
