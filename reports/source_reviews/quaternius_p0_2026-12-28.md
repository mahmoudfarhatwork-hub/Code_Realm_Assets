# Quaternius P0 source review — 2026-12-28

This is a source-page review only. It is not a final per-file licence acceptance. The included licence file from each actual downloaded archive must still be retained and checked before any asset is ingested.

## Public shared-library eligibility

| Pack | Official page evidence | Reported scope | Website licence | Shared-repo status |
|---|---|---:|---|---|
| Medieval Village MegaKit | https://quaternius.com/packs/medievalvillagemegakit.html | 304 modular models; FBX/OBJ/Blend/glTF; Godot implementation described | CC0 | Candidate — archive and included licence file still required |
| Stylized Nature MegaKit | https://quaternius.com/packs/stylizednaturemegakit.html | 116 models including 40 trees, 35 plants/flowers, 27 rocks | CC0 | Candidate — archive and included licence file still required |
| Ultimate Crops Pack | https://quaternius.com/packs/ultimatecrops.html | 102 models; crop growth stages | CC0 | Candidate — archive and included licence file still required |
| Farm Animal Pack | https://quaternius.com/packs/farmanimal | 7 animated farm animals | CC0 | Candidate — archive and included licence file still required |
| Ultimate House Interior Pack | https://quaternius.com/packs/ultimatehomeinterior.html | 123 models; doors, windows, kitchen/bathroom furniture | CC0 | Candidate — archive and included licence file still required |
| Characters — Fantasy Races | https://quaternius.com/packs/charactersfantasyraces.html | 12 humanoid-rigged models; 5 races; male/female presentations; colour variants | QAL | **Blocked from this public shared asset repo** — QAL restricts standalone asset redistribution. May be considered only for game-product use under the exact terms, without republishing the files as an asset library. |

## General licence findings

- Quaternius states that the exact licence is displayed on each pack page and included as a text file in the download.
- Quaternius distinguishes CC0 from QAL; QAL allows commercial product use but does not allow direct resale/redistribution of the asset files themselves.
- Therefore, “commercial use allowed” is not enough for this repository. A pack must also permit the intended redistribution through the shared public library.
- Do not mark any pack `licence_verified` until the exact archive has been acquired, the included licence file retained, and the terms checked against this repository's distribution model.

## Next intake checks

1. Acquire only the CC0 P0 candidates above from their official pack pages.
2. Record acquisition date, archive SHA-256, exact included licence file and its hash, extracted file hashes, and archive version.
3. Deduplicate extracted files by SHA-256 before creating asset IDs.
4. Generate previews and category manifests.
5. Import the candidates using the newest stable Godot release; run category-specific tests and actual project integration tests.
6. Keep all candidates blocked until human visual review and runtime acceptance are recorded.

## Evidence URLs

- Quaternius FAQ: https://quaternius.com/faq
- Quaternius QAL terms: https://quaternius.com/license
- Godot stable archive: https://godotengine.org/download/archive/
