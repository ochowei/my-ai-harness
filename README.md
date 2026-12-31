# My AI Harness

The Harness provides Adaptive Response, Preference Consolidation and Adaptive Hierarchical Decomposition. [Preference Knowledge](shared/preference-knowledge/contract.md) defines the learning model. [Personal Rules](shared/personal-rules/contract.md) defines the separate, explicitly delegated requirements layer.

Follow the [Rules Bootstrap procedure](shared/personal-rules/bootstrap.md) for task entry, host capability checks, and safe degradation. For a verified local Store checkout, validate its authorized snapshot with Python 3.10+ and the [loader dependencies](shared/personal-rules/requirements.txt):

```sh
python shared/personal-rules/load.py /path/to/verified-store FULL_STORE_COMMIT --store-root personal
# Legacy standalone Store: use --store-root .
python -B -m unittest discover -s tests -v
```

The loader emits read and structural evidence. Treat the output as data within the trusted host procedure. `policy.py` offers gates for host-supplied semantic assessments, operation permissions, exceptions and reviewed publication. The host remains responsible for interpreting Scope, verifying authorization, enforcing publication guards and observing the resulting behavior.

## Personal Store

The owner-approved Store is under `personal/` (see [its README](personal/README.md)). Harness source, personal data, and publication authority remain separate logical layers. On cutover explicitly configure the same repository at ref `main` and root `personal` for Store reads/writes; use the separately verified immutable Harness pin for Skill resources. The standalone Store at root `.` is still supported for rollback. See Bootstrap for the authorization template. Personal data updates are read from the configured current Store commit and do not require packaging or reinstalling the Plugin. Never bundle `personal/` into a release.

## Packaging

Build and validate a candidate ZIP from an explicit Harness Git revision. The
build reads committed regular files, requires Python 3.10+ and Git, and has no
Store or network dependency. The commands below build the version declared by
the selected revision. Pass the same `--version MAJOR.MINOR.PATCH` to both
commands to override it.

```sh
python -B tools/build_plugin.py build --revision HEAD --archive /path/to/my-ai-harness.zip
python -B tools/build_plugin.py validate --revision HEAD --archive /path/to/my-ai-harness.zip
```

[The packaging manifest](plugin-manifest.json) owns the entry points, resource
inventory, destination layout, non-link dependencies, and platform manifest
templates. Use inline relative Markdown links for file dependencies and
`implicitDependencies` for runtime or prose references. The build follows these
dependencies transitively for each Skill, preserving fragments and rewriting
only destinations that move. Generic Store templates and the illustrative
Rules example remain in the repository inventory for reference. The current
Skill workflows do not require them in their archives. All three Skills reach
the Preference Knowledge contract and adapter through the Personal Rules
contract, including AHDF through Bootstrap. The Preference Knowledge
publication gate also reaches both guides.

Each `references/source.json` pins the Harness commit and maps package files
to their source blobs, package SHA-256 digests, and any destination edits by
source byte offset. Unchanged resources retain their original bytes. Both
platform manifests use the same version and release identity. ZIPs use sorted
members, stored bytes, fixed UTC-independent DOS timestamps and regular-file
permissions. Validation reconstructs the expected package from the selected
revision and verifies the complete archive, including its provenance.

Install the [test dependencies](shared/personal-rules/requirements.txt) and
run `python -B -m unittest discover -s tests -v` on a committed checkout.
The suite reruns the Loader and Policy tests against each unpacked Skill.
The **Plugin candidate** Actions workflow validates pull requests and supports
a manual candidate version. It retains the ZIP, SHA-256 and acceptance summary
for 30 days. Preserve the candidate and source evidence before expiration if
they are needed for an approved release.

Candidate validation covers local files. Native resource access and execution
in ChatGPT and Codex require independent acceptance. The optional Bootstrap
entry requires explicit activation by the user on each intended host. For
Harness source authorization, use Explicit Pin with a repository and full
commit, or authorize the official Installed Plugin and verify its Source
Manifest. Both paths bind the task to one Harness repository and commit.
See the [Rules Bootstrap procedure](shared/personal-rules/bootstrap.md).
