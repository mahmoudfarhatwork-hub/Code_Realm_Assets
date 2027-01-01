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


## Repository audit — Asharaya (28 Dec 2026)

The canonical repository is `mahmoudfarhatwork-hub/Asharaya`; `Asharaya_V1` is treated as a legacy copy. Audit source commit: `a15820917983ec94b426051e3178f097212af1b7` (12 Oct 2026).

| Finding | Evidence | Intake decision |
|---|---|---|
| Two Quaternius humanoid base-model GLTF files are present in the project | Exact files were retrieved from the repository; the official Universal Base Characters page labels the pack CC0 | Project-local; preserve the exact downloaded archive and included licence file before copying raw files into the shared library |
| Two animation GLB bundles are present | Exact binary files were retrieved; Asharaya CI reimported both and the character self-test passed 60/60 | Not copied to the shared repository in this batch; content filtering and exact archive evidence remain required |
| One environment GLTF plus binary buffer was verified | Exact GLTF and companion buffer were retrieved | Hold; no reliable creator/licence provenance was found |
| Character integration test | GitHub Actions run 38304798873: 60 passed, 0 failed | Technical pass only; not visual approval |
| Project asset loader | Same run logged 22 models and 519 audio assets; music count was 0 | Existing content is not a complete world asset set; music and several environment categories remain missing |
| Platform export | Windows and Linux succeeded; Android export failed because a valid Java SDK path was missing | Android packaging blocker is environment configuration, not an asset-import failure |
| Modular outfit archive | A script can obtain an archive from an external Drive location, but no archive, inventory, or licence file was found in tracked repository contents | Acquisition unconfirmed; do not count it as downloaded |
| Kaggle generation | Generation scripts exist, but no corresponding completed generated-asset output was evidenced in the reviewed Actions run | Script-only evidence; do not count outputs as acquired |
| Other legacy animation references | Referenced by scripts, but file presence and current licence were not established in this audit | Blocked from distribution |

Official source evidence: [Quaternius Universal Base Characters](https://quaternius.com/packs/universalbasecharacters.html) labels the pack CC0. The repository does not preserve the exact original archive licence file, so the library's provenance rule still requires it to be retained before a raw-file transfer. The creator's page is not a substitute for retaining the licence supplied with the actual downloaded archive.

The project is still pinned to Godot 4.7.2 in its documentation. The shared library's current stable target is Godot 4.8; Asharaya therefore needs a separate engine-upgrade and revalidation pass before being marked release-ready.


## Completed safe audio intake — Kenney UI SFX Set (28 Dec 2026)

- **Status:** ingested into the shared library feature branch.
- **Pack:** Kenney UI SFX Set, credited to Kenney Vleugels.
- **Licence evidence:** the exact original `LICENSE.txt` from the Asharaya source folder is preserved byte-for-byte beside the ingested files. It explicitly states Creative Commons Zero (CC0).
- **Files:** 151 OGG/WAV UI sound files; 3,409,889 bytes.
- **Source:** `mahmoudfarhatwork-hub/Asharaya`, commit `a15820917983ec94b426051e3178f097212af1b7`.
- **Destination:** `assets/third_party/kenney_ui_sfx_set/`.
- **Provenance:** `assets/third_party/kenney_ui_sfx_set/PROVENANCE.md`; pack manifest `manifests/third_party/kenney_ui_sfx_set/pack.json`; file inventory `reports/validation/kenney_ui_sfx_set_inventory_2026-12-28.json`.
- **Integrity:** the source file bytes were sent directly to destination Git blob creation. Three sampled source/destination files (`back_001.ogg`, `click1.wav`, `switch38.wav`) were re-fetched and their Base64 content matched byte-for-byte. Git object IDs are stored per file; source Git SHA-1 and destination Git SHA-256 are not raw-file SHA-256 values.
- **Engine:** Asharaya's older Godot 4.7.2 CI had loaded the complete 151-file UI folder. Fresh Godot 4.8 reimport in each consuming project remains required.
- **Distribution:** central library PR #2 remains open; do not infer that Code Realm has consumed the pack until its runtime project adds and tests it.
