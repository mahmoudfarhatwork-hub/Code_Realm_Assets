# Workflow operation

## GitHub Actions workflows

- `ci.yml`: tests Python 3.11, 3.12, and 3.13; runs Ruff, compile checks, tests, and example-manifest validation. It uses standard Linux runners only.
- `manifest-validation.yml`: validates all JSON manifests in `examples/manifests/` and `manifests/` against both the JSON Schema and Python model.
- `blender-headless.yml`: manually downloads the pinned Blender 5.2.5 LTS archive, verifies it against the official SHA-256 sidecar, and checks Blender/glTF exporter availability plus an optional repository `.blend` scene.
- `kaggle-contract.yml`: runs the environment-report contract without GPU access or a generator model.

All jobs are read-only with respect to GitHub repository contents. Workflows do not publish, create branches, open PRs, approve assets, or merge code.

## Local batch flow

1. Create a dedicated branch for one batch or one system change.
2. Generate/export candidate outputs on an approved worker; preserve exact originals.
3. Run `craf intake` for each source. It stores raw files, hashes them, records provenance, and attempts visual capture.
4. Run `craf inspect` for each ingested manifest. Failed files are preserved; passed files are still not approved.
5. Review capture images and the asset in context. Add explicit human notes and move the registry state through `review_required` to `approved` or `rejected`. A rejected revision is copied immutably to `archive/rejected/`; raw originals remain preserved too.
6. Use `craf package-approved` to create a portable ZIP containing only each asset's latest approved revision.
7. Copy only intended approved outputs to the batch's asset folder, run CI, and open a PR. Never push batch outputs directly to `main`.
8. Review the PR and merge manually. Asset approval and merge approval are separate decisions.

## Recovery

The local queue persists states, checkpoints, attempts, and last errors. It is a single-coordinator convenience, not a distributed job scheduler. Do not let multiple workers concurrently write its JSON records or share the JSON registry as a database. Parallel production remains disabled until transactional coordination, leases, idempotency, and restore/failure tests are implemented.

## Security

Third-party GitHub Actions are pinned by immutable commit SHA. Do not expose secrets to untrusted pull requests. Workflows must never run downloaded asset scripts as trusted code. Keep temporary CI artifacts out of the permanent archive policy.
