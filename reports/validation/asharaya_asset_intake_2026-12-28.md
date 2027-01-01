# Asharaya asset inventory and intake audit — 28 December 2026

## Scope and source

- Canonical repository: `mahmoudfarhatwork-hub/Asharaya`.
- Legacy copy: `mahmoudfarhatwork-hub/Asharaya_V1` (not treated as a second active consumer).
- Reviewed source commit: `a15820917983ec94b426051e3178f097212af1b7`, dated 12 October 2026.
- This report records only findings verified from repository files and the linked GitHub Actions run. A script, path reference, or asset placeholder is not evidence that a remote archive was downloaded.

## Verified project-local content

| Content | Verified result | Decision |
|---|---|---|
| Quaternius humanoid base models | 2 GLTF 2.0 files exist and were retrieved from the repository | Keep project-local until the exact original archive and its included licence text are preserved in provenance records |
| Animation bundles | 2 GLB 2.0 files exist; CI reimported them | No raw transfer to the shared library in this batch; content and archive evidence still require review |
| Environment model | 1 GLTF plus a companion binary buffer verified | Hold from redistribution; creator/licence provenance is unknown |
| General project models | Asset-loader logs report 22 loaded models | Technical count only; not proof that all world categories are complete |
| Audio | Asset-loader logs report 519 loaded audio assets | Technical count only; individual pack provenance/licences are not fully audited |
| Music | Asset-loader reports 0 loaded music tracks | Missing from the current project snapshot |

## Automated validation

GitHub Actions run: https://github.com/mahmoudfarhatwork-hub/Asharaya/actions/runs/38304798873

- Character self-test: 60 passed, 0 failed.
- The two animation GLB bundles were reimported in the Godot project.
- Windows export: passed.
- Linux export: passed.
- Android export: failed because a valid Java SDK path was not configured in the runner's editor settings. This is a build-environment blocker, not evidence of a model-import failure.
- Run date: 12 October 2026. This is not a fresh Godot 4.8 validation.
- Visual approval and scene-by-scene aesthetic review: not verified.

## Provenance and acquisition blockers

1. The official Quaternius Universal Base Characters page labels the pack CC0: https://quaternius.com/packs/universalbasecharacters.html. The exact original downloaded archive and included licence file were not located in the tracked repository. Preserve them before raw-file ingestion into the shared library.
2. The two animation bundles are present project-locally. They were not copied to the shared library in this batch; any accepted subset must pass the approved content filter and archive-level provenance check.
3. An external Drive-based outfit-import script exists, but the archive, inventory output, and included licence file were not found in the tracked repository. Download status is unknown, not complete.
4. Kaggle asset-generation scripts exist. The reviewed GitHub Actions run contains game tests/builds, not a completed generator-output archive. The presence of scripts does not prove generated models were created or uploaded.
5. A tree GLTF and binary buffer exist, but no reliable creator/licence record was found. They remain blocked from redistribution.
6. Other third-party animation references were not accepted as downloaded/licensed assets without the actual files and licence evidence.

## Missing or incomplete asset areas

The reviewed runtime log reports no loaded content for several environment-oriented groups, including terrain, plants, village/building pieces, animals, and dungeon pieces. It also reports no music. These remain acquisition and integration work, not completed items.

## Engine and release state

The repository documentation still targets Godot 4.7.2. The shared portfolio library targets the current stable Godot 4.8 line. Asharaya must be upgraded and retested on the current stable version, with Android Java/SDK settings repaired, before this project can be release-accepted.

## Shared-library disposition

- No unverified raw asset archives were copied from Asharaya.
- The two humanoid model files remain project-local until exact archive provenance is preserved.
- Animation bundles remain project-local pending scope filtering and archive evidence.
- Unknown-source models remain held.
- This is an inventory and integration audit, not a claim that the Asharaya asset catalogue is complete.
