# My AI Harness

The Harness provides Adaptive Response, Preference Consolidation and Adaptive Hierarchical Decomposition. [Preference Knowledge](shared/preference-knowledge/contract.md) defines the learning model. [Personal Rules](shared/personal-rules/contract.md) defines the separate, explicitly delegated requirements layer.

Follow the [Rules Bootstrap procedure](shared/personal-rules/bootstrap.md) for task entry, host capability checks, and safe degradation. For a verified local Store checkout, validate its authorized snapshot with Python 3.10+ and the [loader dependencies](shared/personal-rules/requirements.txt):

```sh
python shared/personal-rules/load.py /path/to/verified-store FULL_STORE_COMMIT
python -B -m unittest discover -s tests -v
```

The loader emits read and structural evidence. Treat the output as data within the trusted host procedure. `policy.py` offers gates for host-supplied semantic assessments, operation permissions, exceptions and reviewed publication. The host remains responsible for interpreting Scope, verifying authorization, enforcing publication guards and observing the resulting behavior.

## Packaging

[The manifest](plugin-manifest.json) lists the repository files to include and the independent Rules entry. For a candidate bundle, copy the listed files from a single pinned Harness commit, retain their relative paths and record that commit with the bundle. The manifest is packaging input. Host-specific installation and its resource-access checks must be performed separately. The optional entry requires explicit user activation on each intended host.
