# Code Realm Asset Factory

A free-first, auditable asset-intake, inspection, review, and release foundation for the **Code Realm** Godot game.

> **Scope:** this package is an operational foundation and asset pipeline. It does not contain a production 3D generator, AI model, permanent remote storage, or a hosted worker. Generation adapters remain disabled until their exact model/code/data licenses and compute requirements have been reviewed.

## What is implemented

- Strict asset manifests, category-specific quality profiles, and source/license provenance.
- Immutable raw/failed/rejected/revision/capture archive paths, SHA-256 verification, and an append-only local JSON registry.
- A working intake → inspect → human review → approved ZIP export flow.
- Structural GLB v2 inspection, safe repository path resolution, and failed-output preservation.
- A persistent file-per-job queue with explicit transitions, checkpoints, and a bounded retry count.
- Blender headless utilities for scene checks, GLB export, standardized four-view evidence captures, and version/exporter diagnosis.
- A manual Kaggle environment probe that does not require a GPU and does not run an unreviewed generator.
- GitHub Actions CI for Python tests, linting, manifest checks, Blender checks, and the Kaggle worker contract.

## Verified target versions

| Component | Configured target | Notes |
|---|---|---|
| Python | 3.12 for CI/dev container; package supports 3.11–3.13 | See `pyproject.toml`. |
| Blender | 5.2.5 LTS | Pinned LTS baseline; the official release archive lists this build. |
| Godot | 4.8 stable | Matches the current Code Realm project target. |
| Interchange | glTF 2.0 / GLB | Primary format for 3D runtime assets. |
| GPU worker | Kaggle, manual and optional | No quota or accelerator availability is guaranteed. |

The Blender pin is intentionally the 5.2 LTS line, not the newest non-LTS series. Re-check the official release references in `docs/FREE_RESOURCE_RESEARCH.md` before changing it.

## Install and verify

```bash
python -m venv .venv
# Windows PowerShell: .venv\\Scripts\\Activate.ps1
# Linux/macOS: source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -e ".[dev,images]"
python -m compileall -q factory tools notebooks
python -m pytest -q
ruff check factory tests tools notebooks
```

PowerShell setup: `scripts/setup_dev.ps1`

Linux/macOS setup: `bash scripts/setup_dev.sh`

## Asset lifecycle

### 1. Prepare a manifest

Start from `examples/manifests/demo_prop.json`. Create a unique `asset_id` and revision. Use a precise source URL or `internal://...` reference. A `verified` third-party license must document evidence and explicitly allow commercial use, redistribution, and modifications. Unclear or incompatible records remain blocked.

### 2. Intake an output (raw is preserved first)

From the repository root:

```bash
python -m factory.cli intake \
  --manifest /path/to/asset-manifest.json \
  --source /path/to/exported-asset.glb
```

Use `--no-capture` only when capture is intentionally disabled; the default intake attempts it automatically.

The file is copied to `archive/raw/<asset_id>/r0001/`, hashed, and the manifest is stored under `manifests/<asset_id>/`. The intake also attempts a visual capture: 3D files use Blender, textures use Pillow, and audio uses FFmpeg when available. A missing backend leaves a recorded `pending` capture state; a capture error never deletes or invalidates the preserved source. If a supplied hash disagrees with the file, the revision is registered as failed and an additional copy is kept in `archive/failed/`.

### 3. Run automated inspection

```bash
python -m factory.cli inspect manifests/<asset_id>/r0001.json
```

The current checks include strict manifest validation, file existence/readability, SHA-256 parity, allowed runtime extension, license eligibility, and GLB container structure where applicable. A pass means **eligible for human review**, not approved or confirmed in Godot. A failure is recorded and the available file is copied to the failed archive.

### 4. Record a human decision

```bash
python -m factory.cli set-status <asset_id> 1 review_required --note "Ready for visual review"
python -m factory.cli set-status <asset_id> 1 approved --note "Visual review and game-fit review passed"
# Or reject with a reason; the source revision is also copied to archive/rejected/.
python -m factory.cli set-status <asset_id> 1 rejected --note "Rejected: failed visual review"
```

The registry enforces state transitions. Approval/rejection requires a review note. CI never approves or merges assets.

### 5. Export only approved revisions

```bash
python -m factory.cli package-approved --output batches/approved-batch.zip
```

The ZIP includes only the **latest revision** of each asset whose registry status is `approved`, and re-verifies its license state and SHA-256. Failed, raw, rejected, superseded, and unreviewed files are excluded.

## Other useful commands

Validate a manifest:

```bash
python -m factory.cli validate-manifest examples/manifests/demo_prop.json
```

Inspect a GLB:

```bash
python -m factory.cli verify-glb path/to/asset.glb
```

Capture a four-view Blender evidence set (Blender must already be installed):

```bash
python -m factory.cli capture-blender --input assets/props/example.glb --output-dir archive/captures/example
```

Create and update a local job record:

```bash
python -m factory.cli job-create job-001 inspect manifests/example/r0001.json
python -m factory.cli job-transition job-001 running
python -m factory.cli job-transition job-001 paused --checkpoint checkpoints/job-001/step-1.json
python -m factory.cli job-transition job-001 queued
python -m factory.cli job-list
```

The current JSON registry and file queue are single-coordinator tools. They are **not** a distributed lock/transaction service and must not be shared as a concurrent multi-worker database.

## Storage and Git rules

- Code, workflows, schemas, profiles, manifests, metadata, and small reports belong in Git.
- Approved runtime binaries may live under `assets/` when their size and license have been reviewed.
- Large `.blend`, GLB, texture, render, and video files should not be placed in ordinary Git history. The current package does not select a permanent remote storage provider; do not pretend Actions artifacts are permanent storage.
- Raw, failed, rejected, revision, and capture archives are ignored by Git by default. They remain in the working storage location until an external archive provider is selected and verified.
- CI artifacts are temporary handoff/debugging outputs only.
- No Hugging Face, paid service, trial, card, or GPU quota is required by this package.

## Important limitations — not yet production generation

1. No model/generator is bundled or enabled. Adapter interfaces and license gates exist, but actual character, creature, environment, animation, VFX, and audio generation still needs a separately reviewed implementation.
2. Blender capture/export/validation tools are real, but weighted character auto-rigging, skinning, retargeting, and animation synthesis are not implemented.
3. Godot 4.8 import/runtime checks are not executed by the Python inspection command. They require the game engine and representative scenes, and remain a separate release gate.
4. Non-GLB extensions are checked against a category allowlist; their full native file semantics are not yet deeply validated by the Python inspector.
5. No permanent remote archive is configured. A hosted/distributed production run must wait for a verified storage choice and recovery test.
6. The numeric quality profiles define review dimensions and weights, but scores must be entered from real inspections; the system does not invent quality scores.
7. This environment does not include Blender or Godot, so their binaries and actual renders/import tests have not been executed as part of this local package build.

## Repository policy

- `main` is the release/integration branch. Do not push batch outputs directly to it.
- Each approved batch gets its own branch and PR. Merge remains a manual decision by the repository owner.
- The repository is public temporarily. Never include private, confidential, personally identifying, or unlicensed material.
- Never put credentials in code, manifests, notebook outputs, issues, or logs.
- Review `docs/` before turning on any generator, remote storage, or GPU worker.

## Documentation map

- `docs/ARCHITECTURE.md` — control plane, workers, and lifecycle.
- `docs/ROADMAP.md` — implemented foundation vs remaining production phases.
- `docs/QUALITY_GATES.md` — mandatory checks and quality profiles.
- `docs/STORAGE_POLICY.md` — storage boundaries and retention.
- `docs/LICENSING.md` — source/model/data provenance requirements.
- `docs/WORKFLOWS.md` — CI, batch, and review flow.
- `docs/SECURITY.md` — repository and worker security rules.
- `docs/RESOURCE_POLICY.md` — free-only compute boundaries.
- `docs/GODOT_INTEGRATION.md` — game import/runtime contract.
- `docs/KAGGLE_WORKER.md` — optional GPU worker contract.
- `docs/FREE_RESOURCE_RESEARCH.md` — official version/resource links and verification date.
- `docs/UPLOAD_AND_REVIEW.md` — initial upload, repository protection, first-run, and later audit checklist.
