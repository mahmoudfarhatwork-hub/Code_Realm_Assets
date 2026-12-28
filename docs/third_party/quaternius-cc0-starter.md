# Quaternius CC0 starter import

Batch: quaternius-cc0-starter-2026-12-28  
Creator: Quaternius  
License: CC0-1.0  
Target: Godot 4.8 / GLB  
State: imported candidates; not approved for release.

## Provenance and rights

Each imported model is checked against its Quaternius catalog record. The official source pack page identifies the original creator and CC0 license. The CC0 deed permits copying, modification, redistribution, and commercial use without asking permission. The source and catalog URLs are recorded in every asset manifest.

- CC0 deed: https://creativecommons.org/publicdomain/zero/1.0/
- Quaternius asset catalog: https://huggingface.co/datasets/codepawl/quaternius-glb
- Model binaries are engine-ready GLB files from the Quaternius catalog. Creator and original pack page are preserved per manifest.
- Exact pack source URL, catalog identifier, file size, geometry counts, and SHA-256 are recorded in manifests/imported/quaternius/.

## Imported candidates

| Category | Models |
|---|---|
| Buildings | Building1 Small, Building2 Small, Building3 Small, House1 |
| Environment | Rock3 |
| Vegetation | PalmTree 2, Grass 2, Flower 1, BushBerries 1 |
| Coding / workspace props | Computer, BookCaseBooks, Chair, Table |

Candidate files are stored under assets/candidates/quaternius/. They are deliberately separate from approved runtime assets.

## Validation and approval boundary

The import workflow checks catalog identity, Quaternius authorship, CC0-1.0 metadata, approved download host/path, byte count, GLB container integrity, geometry references, manifest schema, and SHA-256. It then imports every model into the pinned Code Realm project, instantiates each scene, and verifies non-empty mesh surfaces.

A successful engine import does not mean the models are approved for release. Human visual review, scale/orientation checks, collision setup, material review, performance checks, and placement in the actual Code Realm world remain separate approval steps. The pipeline does not auto-approve candidates.
