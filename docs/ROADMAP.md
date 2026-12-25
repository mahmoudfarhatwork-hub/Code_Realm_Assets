# Roadmap and exit criteria

## Phase 0 — local pipeline foundation

- [x] Define repository, privacy, and archive policies.
- [x] Strict asset manifest and JSON Schema; profiles for all ten asset categories.
- [x] SHA-256 hashing, safe path resolution, immutable raw/failed archive operations.
- [x] Single-writer asset registry with explicit review-state transitions.
- [x] Intake → inspect → request human review → approve/reject → approved ZIP export.
- [x] GLB v2 structural inspection and per-run JSON reports.
- [x] File-based resumable job state with checkpoint metadata and bounded attempts.
- [x] CPU-only procedural static starter generator for eight model variants.
- [x] Blender headless CPU capture/export/scene-validation scripts.
- [x] Godot 4.8 headless smoke import and instantiation test for all eight generated GLBs.
- [x] CI matrix for Python 3.11/3.12/3.13 and CPU-only Kaggle contract.
- [x] Verify Python 3.11/3.12/3.13, Blender CPU generation/capture, Godot 4.8 headless import, and Kaggle CPU contract workflows on the live PR.
- [ ] Configure repository rulesets/branch protection and verify them in GitHub settings.

## Phase 1 — external environment verification

- Install and run Blender 5.2.5 LTS on a disposable worker; record OS, build hash, exporter status, and capture tests.
- Verify Godot 4.8 import behavior using actual Code Realm scenes and settings; the clean-project headless smoke test is only a basic format/import gate.
- Decide where large raw/failed/capture assets will live; verify free quota, retention, permissions, bandwidth, and restore path before enabling it.
- Exit: tested restore and upload/download SHA-256 parity, no paid resources enabled.

## Phase 2 — reliable worker orchestration

- Replace local JSON state with transactional coordination before parallel workers are introduced.
- Add worker leases, idempotency keys, process-heartbeats, stale-job recovery, concurrency limits, and failure-injection tests.
- Implement adapters only after source/model/data licenses and operating requirements are approved.
- Exit: interrupted jobs resume safely without duplicate publication or overwritten revisions.

## Phase 3 — deterministic static asset production

- Expand original Blender procedural geometry into modular, category-aware static assets and repeatable quality tests.
- Preserve every input/output, render evidence, record hashes, and run structural/visual checks.
- Exit: one complete batch passes capture, review, and Godot import on representative assets.

## Phase 4 — characters and animation (GPU/model work deferred)

- Implement separate humanoid, animal, and creature rig profiles; do not force one skeleton onto every character.
- Add weighted skinning, retargeting, deformation, contact, foot-sliding, and transition tests.
- Exit: a representative character passes Blender and Godot runtime tests.

## Phase 5 — environments and production-scale assets

- Terrain, modular architecture, paths, foliage distribution, materials, lighting, LOD/HLOD, collision, and streaming.
- Profile minimum/recommended target devices for frame time, draw calls, memory, loading, and asset size.
- Exit: representative environments work in the actual Code Realm game without unacceptable performance regressions.

## Phase 6 — diverse batch production

- First real batch includes multiple asset categories.
- Rejected/failed items remain archived and reviewable; only approved latest revisions enter release packages.
- Every batch uses a dedicated branch and PR. No automatic merge.
