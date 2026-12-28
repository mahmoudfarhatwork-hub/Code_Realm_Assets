# Godot integration contract

Target game repository: `mahmoudfarhatwork-hub/Code_Realm`, currently documented as Godot 4.8. The asset factory is separate and must not restructure the game repository as part of initialization.

## Runtime handoff

- Prefer glTF 2.0 / GLB for runtime 3D models.
- Confirm scale, axis orientation, material compatibility, texture paths, animation names, skeleton mapping, collision strategy, and LOD behavior.
- Import each candidate in a disposable Godot test project using the same engine minor version as the game.
- Validate representative assets in the actual Code Realm scenes before batch approval. A valid GLB container is not evidence of a successful Godot import.

## Automated headless smoke test

The public CPU workflow downloads the official Godot 4.8 Linux x86_64 binary, verifies its SHA-256 digest, then creates a disposable clean project. It imports and instantiates all nine generated GLBs and checks for at least one MeshInstance3D in each scene. This confirms basic engine importability only; it is not a substitute for importing into the actual Code Realm project, checking its materials/settings, or testing the assets in gameplay scenes.

## Generated-candidate integration in the actual game

The CPU workflow also creates a disposable checkout of the exact Code Realm commit pinned in
`config/game-integration.json`, installs the checksum-verified Linux LimboAI runtime, copies
the nine generated candidate GLBs under `assets/models/factory_candidates/`, imports the
real game project with the same Godot 4.8 binary, and runs
`tests/asset_import_validation.gd`. This validates engine import and mesh surface presence
inside the actual game project; it does not certify appearance, scale/orientation, materials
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
