# Asset Source Candidates — 2026-12-28

This register records source-level licence checks only. It does not mean any archive has been downloaded, inspected, or imported. Before accepting an individual asset, retain its original licence/readme, source URL, download date, creator, and SHA-256.

## Public shared-library candidates (CC0 evidence found)

| Source | Verified scope | Licence evidence | Intake status |
|---|---|---|---|
| Quaternius Universal Animation Library | 120+ humanoid animations; GLB/FBX/Blend; assess only neutral locomotion, traversal, swimming, sitting, and interaction tracks | CC0 stated on official pack page | Candidate; validate exact downloaded archive and contents |
| Quaternius Universal Animation Library 2 | 130+ animations; GLB/FBX/Blend; only non-combat locomotion, traversal, farming, fishing, and interaction tracks are in scope | CC0 stated on official pack page | Candidate; validate exact downloaded archive and contents |
| KayKit Character Animations | Official page currently states 133 humanoid animations; FBX/GLTF; Rig_Medium and Rig_Large | CC0 stated on creator page | Candidate; use verified count 133, not 150–161 |
| KayKit Dungeon Remastered | 200+ modular dungeon assets; FBX/GLTF/OBJ | CC0 stated in project repository | Candidate; validate archive and licence file |
| MPFB2 / MakeHuman bundled assets | Base meshes, proxies, targets, textures, clothing, rigs, poses and expressions | Bundled assets CC0; MPFB code GPLv3 (separate licence) | Candidate; keep code and assets licence records separate |
| Poly Haven | HDRIs, textures and 3D models | CC0 stated by provider; redistribution explicitly allowed | Candidate; record individual asset metadata |
| ambientCG | Textures, HDRIs and models | CC0 stated by provider; raw files may be redistributed and used commercially | Candidate; record individual asset metadata |
| Polygonal Mind 100 Avatars | VRM and FBX avatar releases | CC0 stated in project releases | Candidate; verify each release/archive and included files |
| 3D Valley Library | Aggregated models, textures, HDRIs, skyboxes, animations, audio and music | Library page labels listed catalogue CC0 | Conditional candidate; verify per-item creator/source/licence metadata because this is an aggregator |
| Mint free Godot models | Provider page currently advertises 2,181 free CC0 models | CC0 1.0 stated on provider page | Conditional candidate; only individually identified free CC0 downloads; exclude paid ZIPs and subscriptions |

## Commercial-use candidates — do not place raw files in public shared repo yet

| Source | Verified scope | Current finding | Intake status |
|---|---|---|---|
| Rokoko Magic Mocap | Provider advertises 263 FBX animations, 30 FPS, Mixamo/UE skeleton exports, commercial use | Commercial use is stated; public redistribution rights for raw files were not established by the reviewed page | External-only pending full terms/archive licence |
| Anderson Rohr free mocap packs | Several $0+ FBX packs; pack pages state commercial use and no attribution | Pack terms prohibit redistribution, resale, or repackaging as a standalone product | External-only; never commit raw packs to public shared repo |
| Mixamo | Animation library and auto-rigging service | Exact current licence terms for redistribution and this use were not established in this review | External-only pending official terms review |
| Kevin Iglesias free packs | Free pack variants named in the user-provided source list | Exact pack-specific terms and redistribution rights not yet verified | Pending pack-by-pack review |
| Polygonal Mind / Shapeweld VRM collections beyond 100 Avatars | User-provided claim of 1,500+ VRM models | Not verified in this review; do not generalize the 100 Avatars CC0 status to other collections | Pending collection-by-collection review |

## Excluded or not yet verified

- Do not assume all assets surfaced by an aggregator share one licence; the individual source and asset licence must be captured.
- Do not infer CC0 from “free”, “free for commercial use”, or “no attribution”.
- Do not infer permission to redistribute raw files from permission to include them in a shipped game.
- Do not train AI models on assets unless the specific licence and applicable terms explicitly permit that use.
- Do not import any candidate until the archive is inspected for embedded third-party content and its original licence files are preserved.

## Godot integration policy

The consumer project uses the latest stable Godot release as its default compatibility target. Asset intake must test GLB/GLTF import, materials, skeleton mapping, animation tracks, root motion, scale, and runtime performance in the consumer project. Keep engine-specific import sidecars in the consumer project rather than treating them as universal source assets.

## Sources reviewed

- 3D Valley Library: https://3dvalley.com/library
- Quaternius UAL: https://quaternius.com/packs/universalanimationlibrary.html
- Quaternius UAL 2: https://quaternius.com/packs/universalanimationlibrary2.html
- KayKit Character Animations: https://kaylousberg.itch.io/kaykit-character-animations
- KayKit Dungeon Remastered: https://github.com/KayKit-Game-Assets/KayKit-Dungeon-Remastered-1.0
- MPFB2 licence: https://github.com/makehumancommunity/mpfb2/blob/master/LICENSE.md
- Poly Haven licence: https://polyhaven.com/en/license
- ambientCG licence: https://docs.ambientcg.com/license/
- Polygonal Mind 100 Avatars: https://github.com/polygonalmind/100Avatars/releases
- Mint free Godot models: https://mint.gg/free-3d-models/for/godot
- Rokoko free resources: https://www.rokoko.com/free-resources
- Anderson Rohr free mocap: https://andersonrohr.gumroad.com/l/mocap_pack1


## Content-safety filter

Only non-combat, non-weapon animation tracks are eligible for review and import. Combat, firearm, and weapon-use tracks are excluded from this project's acquisition scope.
