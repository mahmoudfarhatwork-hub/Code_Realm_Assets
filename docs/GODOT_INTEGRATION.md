# Godot integration contract — per consuming project

This is a shared asset library, not a game project. Each consumer declares its repository, exact project commit, stable engine version, integration test, and target platforms in `config/projects.json`. The existing `config/game-integration.json` is only the Code Realm consumer pin.

## Runtime handoff

- Prefer glTF 2.0 / GLB for runtime 3D models.
- Confirm scale, axis orientation, material compatibility, texture paths, animation names, skeleton mapping, collision strategy, and LOD behavior.
- Import each candidate in a disposable Godot test project using the same exact stable engine version declared by that consumer.
- Validate representative assets in the actual scenes of the consuming project before batch approval. A valid GLB container is not evidence of a successful Godot import.

## Automated headless smoke test

The public CPU workflow downloads the official Godot 4.8 Linux x86_64 binary, verifies its SHA-256 digest, then creates a disposable clean project. It imports and instantiates all nine generated GLBs and checks for at least one MeshInstance3D in each scene. This confirms basic engine importability only; it is not a substitute for importing into the actual consuming project, checking its materials/settings, or testing the assets in gameplay scenes.

## Generated-candidate integration in the actual game

The CPU workflow also creates a disposable checkout of the exact Code Realm commit pinned in
`config/game-integration.json`, installs the checksum-verified Linux LimboAI runtime, copies
the nine generated candidate GLBs under `assets/models/factory_candidates/`, imports the
real game project with the same Godot 4.8 binary, and runs
`tests/asset_import_validation.gd`. This validates engine import and mesh surface presence
inside the actual Code Realm consumer project; it does not certify appearance, scale/orientation, materials
in live scenes, collisions, navigation, animation, or performance.

The current pin is the merged Code Realm main commit that introduced the actual-project GLB
import audit. Update this pin only when the main-branch audit is intentionally superseded;
do not silently follow a moving branch name in production CI.

## Required checks by category

- Character/creature: skeleton mapping, skin weights, joint deformation, animation playback, foot sliding, collision capsule, and scale.
- Environment/building: collisions, navigation, occlusion, LOD, draw calls, memory, streaming, and scene load time.
- Props: pivots, collision, dimensions, materials, and interaction anchors.
- Materials/VFX: shader compatibility, texture import, transparency, overdraw, and mobile/desktop rendering expectations.
- Audio: import settings, loudness/normalization, loop points, sample rate, and in-game mixing.

## Performance baseline

Do not invent a universal FPS target before the target device profile is selected. Record FPS, frame time, draw calls, visible objects, RAM/VRAM if available, load time, and asset sizes on the agreed minimum and recommended devices. A package is not production-ready until these engine/game acceptance checks are complete.


## Stable engine policy

- The shared library tracks the newest officially released **stable** Godot 4 version for its default compatibility lane.
- Development, beta, and release-candidate builds may be tested in a non-blocking experimental lane only; they never replace the stable release gate.
- As of 28 December 2026, Godot 4.8 is the newest stable release. Godot 4.9-dev1 is a development build, not a production baseline. Re-check the official archive before each engine-baseline update.
- A consumer pinned to an older stable version receives a separate compatibility result. A pass on the newest stable engine does not imply backward compatibility.
- Any engine update requires checksum-pinned binaries, clean import, actual-project import, visual capture, and regression tests before the baseline pin changes.
