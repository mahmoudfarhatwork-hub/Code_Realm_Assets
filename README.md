# Universal Game Asset Library & Asset Factory

A free-first, project-agnostic, auditable asset library and production pipeline. This repository is the canonical shared source for reusable assets consumed by **all current and future projects** under the owner's portfolio; individual games keep their own integration manifests and runtime copies.

> **Scope:** this package includes a deterministic CPU-only Blender generator for a small set of original static starter assets. It is not a production AI generator, character/creature rigging system, animation generator, permanent remote archive, or hosted distributed worker. GPU/model adapters remain disabled until their exact model/code/data licenses and compute requirements have been reviewed.

## What is implemented

- Strict asset manifests, category-specific quality profiles, and source/license provenance.
- Immutable raw/failed/rejected/revision/capture archive paths, SHA-256 verification, and an append-only local JSON registry.
- A working intake → inspect → human review → approved ZIP export flow.
- Structural GLB v2 inspection plus geometry QA (mesh/primitive counts, vertices, triangles, attribute coverage, material references, and accessor bounds), safe repository path resolution, and failed-output preservation.
- A persistent file-per-job queue with explicit transitions, checkpoints, and a bounded retry count.
- CPU-only procedural Blender geometry for nine static starter models: rock, crate, marker, tree, bush, grass clump, building module, and terrain chunk.
- Blender headless diagnostics, GLB export, scene checks, and standardized four-view evidence capture using Cycles CPU.
- An automated Kaggle T4 x2 smoke-test notebook: verifies both NVIDIA devices, executes CUDA work on each, and tests a Cycles CUDA render in Blender. Production asset-generation adapters remain gated for separate license and quality review.
- GitHub Actions CI for Python tests, linting, manifest checks, Blender CPU generation/capture, Godot 4.8 headless GLB import, and the Kaggle worker contract.

## Verified target versions

| Component | Configured target | Notes |
|---|---|---|
| Python | 3.12 for CI/dev container; package supports 3.11–3.13 | See `pyproject.toml`. |
| Blender | 5.2.5 LTS | Pinned and checksum-verified in the CPU smoke workflow. |
| Godot | 4.8 stable | Matches the current Code Realm project target. |
| Interchange | glTF 2.0 / GLB | Primary format for 3D runtime assets. |
| GPU smoke worker | T4 x2 validation enabled | Optional smoke test requests Kaggle's `NvidiaTeslaT4`; runtime availability and account quota are controlled by Kaggle. Production generation remains gated. |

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

## CPU procedural generation

The generator creates project-authored starter geometry without AI inference or GPU use. Supported model/category pairs:

| Category | Models |
|---|---|
| Prop | rock, crate, marker |
| Vegetation | tree, bush, grass |
| Building | building_module |
| Environment | terrain_chunk |

Run the sample rock:

```bash
python -m factory.cli generate-procedural examples/manifests/demo_rock.json --blender /path/to/blender
```

A manifest selects its model, seed, scale, and detail under metadata.procedural. Generated GLBs pass through raw preservation, SHA-256 registration, automatic inspection, and evidence capture. A successful inspection moves the asset only to passed; it never auto-approves. Human visual review and Godot import remain mandatory.

The automatic Blender/Godot workflow generates every supported starter model, validates the GLBs, renders four evidence views with Cycles CPU, and imports all nine generated GLBs in a clean Godot 4.8 headless project. This smoke test verifies basic engine importability; it does not certify that blockout geometry is final game art or that the assets work in the each consuming project's actual scenes.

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

## Run a complete CPU batch

The batch runner continues through every manifest, even when one candidate fails. It records the result for each candidate and can create a non-overwriting snapshot under `archive/packages/` containing available raw, failed, rejected, capture, manifest, registry, and report data.

```bash
python tools/run_cpu_batch.py --blender /path/to/blender
```

To defer the snapshot until preview captures have finished:

```bash
python tools/run_cpu_batch.py --blender /path/to/blender --no-capture --no-archive
python -m factory.cli archive-snapshot --output archive/packages/first-batch.zip --label first-batch
```

The snapshot is local. GitHub Actions may upload a temporary handoff copy, but that is not permanent remote retention or a backup.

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
- No Hugging Face, paid service, trial, or card is required by the CPU pipeline. The optional Kaggle T4 x2 smoke test uses Kaggle's account-level free GPU availability/quota and may queue or fail when capacity is unavailable.

## Important limitations — not yet production generation

1. The procedural generator creates simple static starter geometry for nine model variants, not final high-quality game art. It does not generate humanoids, animals, complex creatures, finished modular worlds, or production-ready environments.
2. Automatic character rigging, skinning, retargeting, animation synthesis, foot-contact correction, and deformation QA are not implemented.
3. CI confirms basic import/instantiation of the generated static GLBs in a clean Godot 4.8 headless project. Import into the actual consuming game project, scene/material compatibility, gameplay behavior, navigation/collision, and performance testing remain mandatory release gates.
4. Non-GLB extensions are checked against a category allowlist; their full native file semantics are not yet deeply validated by the Python inspector.
5. No permanent remote archive is configured. A hosted/distributed production run must wait for a verified storage choice and recovery test.
6. The numeric quality profiles define review dimensions and weights, but scores must be entered from real inspections; the system does not invent quality scores.
7. Blender is exercised by a dedicated public GitHub Actions CPU smoke workflow. This does not replace testing on the actual target workstation or full game-world rendering.

## Repository policy

- `main` is the release/integration branch. Do not push batch outputs directly to it.
- Each approved batch gets its own branch and PR. Merge remains a manual decision by the repository owner.
- The repository is public temporarily. Never include private, confidential, personally identifying, or unlicensed material.
- Never put credentials in code, manifests, notebook outputs, issues, or logs.
- Review `docs/` before turning on any generator, remote storage, or GPU worker.

## Verified third-party packs

- `kenney-ui-sfx-set-v1`: 151 Kenney UI SFX files (OGG/WAV, 3,409,889 bytes), licensed CC0-1.0. The original folder `LICENSE.txt` is preserved at `assets/third_party/kenney_ui_sfx_set/LICENSE.txt`; see `PROVENANCE.md`, `manifests/third_party/kenney_ui_sfx_set/pack.json`, and `reports/validation/kenney_ui_sfx_set_inventory_2026-12-28.json`. The files were present in Asharaya's source UI folder and the original project CI logged 151 loaded UI sounds. Three selected files were re-fetched from source and library and compared byte-for-byte. A fresh Godot 4.8 consumer import is still required before marking each project integrated.
- Code Realm may consume this package through the central library, but its runtime has not yet been updated to use these sounds.

## Shared-library use by projects

- `config/projects.json` is the consumer registry. Each game must declare its repository, engine version policy, integration test, target platforms, and last verified commit.
- `config/game-integration.json` remains the Code Realm-specific integration pin; it is not a global setting for other games.
- Every project imports only approved, versioned packages from this library. Do not copy raw source archives into game repositories.
- Godot baseline: use the newest **stable** Godot 4 release for new compatibility checks; never use a dev/beta/RC build as the release gate. As of 28 Dec 2026, the official latest stable is Godot 4.8; 4.9-dev1 is pre-release. Recheck the official archive when starting a new batch.

## Documentation map

- `docs/ARCHITECTURE.md` — control plane, workers, and lifecycle.
- `docs/ROADMAP.md` — implemented foundation vs remaining production phases.
- `docs/QUALITY_GATES.md` — mandatory checks and quality profiles.
- `docs/STORAGE_POLICY.md` — storage boundaries and retention.
- `docs/LICENSING.md` — source/model/data provenance requirements.
- `docs/WORKFLOWS.md` — CI, batch, and review flow.
- `docs/SECURITY.md` — repository and worker security rules.
- `docs/RESOURCE_POLICY.md` — free-only compute boundaries.
- `docs/GODOT_INTEGRATION.md` — per-project import/runtime contract.
- `docs/UNIVERSAL_ASSET_CATALOGUE.md` — full shared asset scope and acquisition priorities.
- `docs/KAGGLE_WORKER.md` — automated Kaggle T4 x2 smoke test, GPU verification, artifact handoff, and production-worker limitations.
- `docs/FREE_RESOURCE_RESEARCH.md` — official version/resource links and verification date.
- `docs/UPLOAD_AND_REVIEW.md` — initial upload, repository protection, first-run, and later audit checklist.
