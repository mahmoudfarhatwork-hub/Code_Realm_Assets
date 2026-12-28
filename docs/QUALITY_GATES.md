# Quality gates

A weighted score is informative, not a substitute for mandatory gates. The configured profile for each of the ten asset categories defines the dimensions; weights are checked to total 100.

## Automated mandatory checks

- Manifest identity, field types, relative paths, and JSON Schema.
- Source/generator record and license/provenance. Third-party `verified` licenses must provide evidence and explicitly allow commercial use, redistribution, and modification. `unclear` and `incompatible` are blocked.
- Original file is readable, non-empty, and SHA-256 matches the recorded hash.
- Runtime extension matches the asset category.
- GLB v2 container structure is valid when the primary file is GLB.
- GLB geometry QA validates mesh primitives, POSITION/NORMAL/UV accessor references, triangle counts, material references, and declared bounds. Missing normals, UVs, or materials are reported as coverage warnings rather than silently converted into aesthetic scores.
- Visual evidence capture attempted; capture backend availability and any failure are recorded. A capture failure does not destroy or silently replace the source.
- No script embedded in downloaded asset files is executed as part of inspection.

## Human and engine gates

- Human visual review is mandatory before `approved`.
- Godot import/runtime compatibility remains a separate mandatory release-stage gate; Python inspection cannot claim it passed.
- Character/creature: skeleton profile, skin weights, joint deformation, animation playback, foot sliding, scale, and collision.
- Environment/building: collisions, navigation, occlusion, LOD, draw calls, memory, streaming, and scene load time.
- Props: pivots, dimensions, collision, materials, and interaction anchors.
- Materials/VFX/audio: shader/format compatibility, texture import, transparency/overdraw, normalization, and runtime fit.

## Score bands

| Score | Interpretation |
|---:|---|
| 95–100 | Excellent |
| 90–94 | Very strong |
| 80–89 | Good; review required |
| 70–79 | Needs improvement |
| Below 70 | Not acceptable |

Scores are currently a profile contract: this package does not invent scores or automatically turn them into approval. Human review notes and Godot evidence must be recorded separately.

## Capture evidence

Use a consistent camera/render setup for 3D, original-source previews for textures, and waveform renders for audio. Store capture attempts under `archive/captures/<asset_id>/rNNNN/`. A `capture-status.json` is written even if the required capture backend is missing or fails.
