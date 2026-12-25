# Architecture

## Control plane

The asset repository is the source of truth for code, configuration, schemas, manifests, small reports, and approved compact runtime files. The current registry and queue are local JSON tools for one coordinator. A remote control service and transactional database are deliberately not assumed or provisioned.

## Execution plane

- **GitHub Actions:** deterministic CPU checks, Python tests/lint, and opt-in Blender smoke validation.
- **Development container:** code editing and CLI checks; not a rendering farm.
- **Blender headless:** deterministic CPU-only static starter geometry, GLB export, scene validation, and Cycles CPU multi-view evidence capture.
- **Pillow:** optional texture preview capture.
- **FFmpeg:** optional waveform image capture for audio.
- **Kaggle:** optional manually started GPU environment; currently deferred. The included script is only a readiness probe and does not run generation.
- **Godot:** separate import/runtime gate against the actual Code Realm game and target device profile.

Compute is distributed by task; CPU, RAM, and GPU from separate services are not pooled into one machine.

## Asset lifecycle

1. A manifest declares asset identity, source, generator, kind, revision, target, and license/provenance.
2. Intake copies original bytes into `archive/raw/`, hashes them, stores a normalized manifest, and registers the revision.
3. Intake attempts a category-appropriate capture. 3D uses Blender, textures use Pillow, and audio uses FFmpeg when installed. Missing tools create an explicit pending state; capture errors do not delete the source or automatically fail an otherwise valid asset.
4. Inspection validates the manifest, file, SHA-256, allowed runtime extension, license state, and GLB structure where applicable.
5. Failed items are copied to `archive/failed/`. A successful automated inspection only moves the item to `passed`.
6. A human explicitly moves it to `review_required`, then `approved` or `rejected` with an audit note.
7. A package contains only the latest approved revision of each asset. It includes manifests and checksums; it does not include rejected/raw/archive data.
8. The batch is placed on its own Git branch and submitted as a PR. Human merge approval remains separate.

## Data identity

- `asset_id` identifies the conceptual asset.
- `revision` identifies an immutable version.
- `content_sha256` identifies exact bytes.
- `parent_asset_id` records an upstream or related parent when applicable.

A correction produces a new revision. The original file, failed version, and review evidence are not silently overwritten.

## Core subsystems

- **Registry:** append-only revisions, recorded state transitions, timestamped history.
- **Storage:** local preservation with hash verification and immutable destination creation. Remote archive adapters remain disabled until free quota, retention, legal terms, and recovery are verified.
- **Queue:** file-per-job state, checkpoint pointer, attempt ceiling, and validated transitions.
- **Procedural generator:** project-authored CPU geometry is enabled for eight static starter models only. It is not an AI generator and does not produce characters, rigged creatures, or finished game environments.
- **Adapters:** provider-neutral model/provider interfaces remain blocked until source/model/data rights are reviewed.
- **Inspection:** strict model/schema checks, structural GLB checks, category extension allowlists, checksums, captures, and human review.
- **Release:** latest approved assets only; generated ZIP includes a release index and SHA256SUMS.

## Known concurrency boundary

The JSON registry and local queue are single-coordinator tools. They do not provide multi-process transactions, distributed locks, worker leases, idempotency, or stale-job recovery. Parallel worker execution must remain disabled until a transactional backend and failure-injection suite exist.
