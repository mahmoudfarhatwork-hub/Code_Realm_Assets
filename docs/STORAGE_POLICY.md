# Storage policy — mixed by file type

## Git

Keep code, workflows, schemas, JSON manifests, quality profiles, configuration, small reports, and concise documentation in normal Git history. Approved compact runtime files may be committed under `assets/` after license and size review.

## Local archives

The following are preserved by the pipeline and ignored by Git by default:

- `archive/raw/` — exact incoming/generated file bytes.
- `archive/failed/` — files whose declared hash or mandatory checks failed.
- `archive/rejected/` — human-rejected revisions.
- `archive/revisions/` — immutable correction history as required.
- `archive/captures/` — images, capture metadata, and capture failure/pending state.

Do not delete these directories merely to make a release ZIP smaller. The package command excludes them automatically.

## Immutable local batch snapshots

The factory can create a ZIP snapshot under `archive/packages/`. It includes approved/runtime assets, raw outputs, failed and rejected outputs, revisions, captures, manifests, registry, checkpoints, batch reports, and available job records. The archive index records each included file's byte length and SHA-256; the builder verifies the ZIP and every member before publishing it without overwriting an existing snapshot.

These snapshots are durable on the machine or volume where stored, but a local ZIP alone is not an off-device backup. GitHub Actions may upload a short-lived handoff copy. Permanent remote retention and recovery still require a separate storage decision and restore test.

## Large binaries and permanent retention

Do not put large `.blend`, GLB, FBX, texture, render sequences, or videos into ordinary Git history without an explicit size/storage decision. Git LFS or object storage is not enabled by default. The permanent remote provider is **not selected**. Before production workers are allowed to rely on remote retention, verify free quota, object-size limits, retention, bandwidth, access controls, terms, and a tested restore path.

GitHub Actions artifacts are temporary handoff/debugging outputs only; they are not the permanent asset archive or independent backup. Temporary artifacts must not be treated as the only copy of a failed asset.

## Integrity and backup

Compute SHA-256 before upload and after download. Keep an independent copy and periodically restore-test it. Do not assume any free provider offers unlimited storage, indefinite retention, or guaranteed availability.

## Release packaging

`craf package-approved` packages only the latest `approved` revision for each asset, re-checks SHA-256 and license state, and emits `release-index.json` plus `SHA256SUMS.txt`. It does not include raw, failed, rejected, unreviewed, or superseded revisions.
