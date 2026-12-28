# Code Realm GLB ingestion and validation — 28 December 2026

## Transfer

- 92 GLB files copied from `mahmoudfarhatwork-hub/Code_Realm/assets/models/` to `assets/proprietary/code_realm/models/` in this shared library branch.
- Total size: 3,052,684 bytes.
- Unique Git blob objects: 91. Two player-model paths intentionally remain for compatibility and point to the same byte-identical Git blob.
- Every destination Git blob object ID matched the source Git blob object ID.

## Shared-library CI

- Workflow run: https://github.com/mahmoudfarhatwork-hub/Code_Realm_Assets/actions/runs/52357178790
- Python 3.11, 3.12, and 3.13: all passed.
- Pytest: 81 passed.
- Ruff lint: passed.
- Tests include file count/size, Git blob SHA-256 parity, GLB v2 container and JSON parsing, mesh presence, and duplicate-path documentation.

## Consumer-project validation

- Workflow run: https://github.com/mahmoudfarhatwork-hub/Code_Realm/actions/runs/52237113130
- Consumer commit: `23efaa7db2338427272e3e079431be3244a452bfbdb8c41c7fbf3ba1e6401fd5`.
- Godot 4.8 stable asset import: 92 files, 92 loaded, 2,215 MeshInstance3D nodes, 2,215 surfaces, 0 failures.
- Game logic regression tests: 567 passed, 0 failed.

## Status

- Central assets and manifests are on PR #2's feature branch; PR remains open and `main` has not been changed.
- The consuming Code Realm project already contained the same 92 runtime models and passed its actual-project GLB import test. Runtime paths were not changed.
- The assets are owner-asserted proprietary, All Rights Reserved, and excluded from CC0/open-license export batches. Repository visibility is public, so the raw files are publicly downloadable even though no reuse license is granted.
- Original authorship and embedded third-party components have not been independently verified.
