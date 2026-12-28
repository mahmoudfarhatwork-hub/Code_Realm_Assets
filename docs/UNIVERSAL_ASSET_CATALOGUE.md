# Universal Asset Acquisition Catalogue

This is the portfolio-wide acquisition scope for the shared asset library. It consolidates the full Asharaya world scope into a reusable, project-agnostic catalogue. The catalogue describes targets; it does **not** claim that the assets are already acquired, licensed, imported, or approved.

## Acceptance rules

Every candidate moves through: `candidate → source_verified → licence_verified → ingested → structurally_validated → engine_imported → runtime_checked → visually_approved → release_accepted`.

For every source and asset revision record: canonical asset ID, exact path, creator, source URL, pack/version, acquisition date, original archive SHA-256, extracted-file SHA-256, original and converted formats, conversion tool/version, exact licence text/evidence, commercial use, modification, redistribution-in-game, attribution and share-alike terms, engine import result, visual evidence, technical metrics, platform profile, reviewer, and decision note.

Do not accept assets based only on a page saying “free”. Review the licence included with the exact downloaded pack. A licence allowing use inside a game does not automatically allow republishing the raw source archive in this public repository. Keep non-commercial or unclear assets out of monetized releases. Preserve source archives outside normal Git history unless redistribution rights and storage policy explicitly allow otherwise.

## 1. Characters and customisation

**Player races:** Human, Elf, Dwarf, Demon, Beast. Target 5 distinct silhouettes × male/female presentation = 10 base presentations; at least 2 compatible build variants per race/gender where rigging permits. Require full humanoid rigs, retargeting profiles, race-specific heads/details, material masks, skin/eye palettes, and customisation previews.

**Hair and faces:** minimum 20 hairstyles, plus suitable facial hair, brows, ears, horns, tusks, tails, eye/face expression sets, and palette variants. Prefer material variants over duplicated meshes.

**Professions:** nine outfit families: warrior, mage, sorcerer, priest, healer, blacksmith, trader, farmer, beast tamer. Target 90 race × gender × profession outfit combinations through modular garments/material variants, not 90 unrelated full-body models. Add civilian, work, travel, ceremonial, cold-weather, and regional clothing plus cosmetic bags, belts, cloaks, hats, jewellery, insignias, and non-weapon profession tools.

**NPCs:** 20–25 role archetypes; 3–5 visual variants per common role; target 60–100 appearance presets. Reuse player rigs and clothing where compatible. Named/story-critical characters should receive original silhouettes and visual identities. Count genuinely distinct silhouettes/clothing, not colour swaps.

**Animation:** locomotion, idle variations, turns, jumps/landings, climbing/swimming/mount transitions where implemented; social emotes; work loops (farming, crafting, smithing, cooking, fishing, mining, woodcutting, carrying); merchant interactions; animal and creature behaviour; facial/lip-sync only if dialogue voice is implemented. Retargeted clips require skeleton mapping, root-motion, foot-contact/slide, and transition checks.

Candidate sources: Quaternius Fantasy Races, Universal Base Characters, RPG Character Pack, Ultimate Animated Character Pack; Kenney only after per-pack licence and format review. Use bundled clips with their matching rigs whenever possible. Important: the official Fantasy Races page currently identifies QAL, not CC0. QAL allows commercial product use but prohibits standalone redistribution of the asset files; therefore it is blocked from this public shared asset repository unless the exact pack's included licence grants broader rights. Keep it as an external-use candidate only, not a centrally stored asset.

## 2. Animals, pets, and mounts

Target 20–30 species and 8–12 mount/companion variants; common species may have 2–4 colour/size variants. Include farm animals, woodland wildlife, water wildlife, pets/companions, and mounts. Each included species needs an appropriate idle, locomotion, feeding/resting behaviour, scale reference, collision, and grouping behaviour (herd/flock) where suitable.

First candidate: Quaternius Farm Animal Pack (7 animated animals, exact pack licence to be checked). Add fish and other species only where art direction, animation coverage, and licence are suitable. Create original Blender models for meaningful gaps; avoid near-duplicate species padding.

## 3. Monsters, creatures, and bosses

Audit and deduplicate existing creature paths before acquisition. Retain existing creatures only after confirming instantiation, scale, textures/materials, animation, and licence. Target +15–25 genuinely distinct creature types and 8–12 unique boss/large-creature silhouettes for major story/region milestones.

Cover forest, cave, undead/haunted, swamp, mountain, desert, snow, and fantasy-realm ecological roles. Every accepted creature needs a model/material set, suitable rig and behaviour clips if animated, collision proxy, scale reference, spawn profile, LOD, and runtime evidence. Bosses must have distinct silhouettes rather than merely scaled-up common creatures.

Candidate source: Quaternius Animated Monster Pack and individually reviewed official catalogue packs; original models for signature story creatures.

## 4. Buildings, settlements, and interiors

**Settlement kit:** modular walls, floors, roofs, stairs, doors, windows, arches, bridges, gates, towers, fences, rails, lamps, paving, signs, wells, fountains, carts, market stalls, houses (4+ footprints and 3+ roof styles), shops, inn, storage, stable, barns, workshops, guild hall, healer/clinic, temple, market, civic buildings, and later castle/keep pieces.

**Farm settlement:** barn, stable, coop, animal enclosures/shelters, windmill, well, silo, greenhouse, storage shed, fences/gates, troughs, hay, sacks, baskets, carts, and work tools.

**Interiors:** houses, inn, shops, guild hall, healer, temple, workshop, farm kitchen, stable, warehouse, mine office, and castle rooms. Target 120–180 reusable interior props (beds, tables, chairs, shelves, cupboards, fireplaces, lamps, counters, storage, rugs, curtains, decor, clutter). Interior dimensions and entry/collision paths must agree with exteriors.

Candidate sources: Quaternius Medieval Village MegaKit, Medieval Village, Modular Medieval Building, Buildings, Farm Buildings, Ultimate House Interior, Furniture, Ultimate Furniture. Inspect the exact pack licence and included Godot setup/version.

## 5. Environments, terrain, and biomes

Build each region as a playable kit with unique terrain silhouette, palette, vegetation, ambient audio, inhabitants, points of interest, and navigation paths:

1. Starter Valley (town, farms, woods, roads, river).
2. Deep Forest (dense woods, clearings, groves, ruins, habitats).
3. Grasslands/Plains (fields, hills, scattered trees, roads, settlements).
4. Farmland (crop plots, orchards, irrigation, fences, farmsteads).
5. Mountain Range (peaks, foothills, cliffs, switchbacks, overlooks, ruins).
6. Natural Caves/Mines (entrances, tunnels, chambers, strata, water, mineral nodes).
7. Ruins/Catacombs/Dungeons (corridors, rooms, gates, pillars, stairs, puzzle spaces).
8. Wetlands/Swamp (shallow water, mud, reeds, dead trees, pools, fog).
9. Snow/Ice (snow ground, icy rocks, frozen water, snow pines, shelters).
10. Volcanic/Fantasy Realm (dark rock, ash, glowing cracks, unusual vegetation, landmarks).
11. Rivers/Lakes/Waterways (banks, waterfalls, bridges, shore rocks, wetlands, fishing areas).
12. Ancient Ruins/Haunted Outskirts (broken masonry, overgrowth, old roads, memorial stones, atmospheric foliage).

**Natural asset targets:** 40 tree variants; 35+ bushes/flowers/herbs/fungi/ground plants; 27+ rocks/boulders/cliffs plus 10+ modular cliff/ledge/cave-wall pieces; 10–15 grass/ground-cover variants; terrain materials for soil, mud, grass, dry grass, gravel, sand, cobblestone, dirt path, snow, ice, rock, cave stone, moss, and volcanic ground. Include roots, stumps, fallen logs, dead trees, branches, reeds, mushrooms, harvestable herbs, water surfaces, banks, waterfalls, foam, ripples, underwater/fishing props, skies, clouds, fog, stars, sun/moon, and weather presets.

Candidate sources: Quaternius Stylized Nature MegaKit (116 models), Simple Nature, Stylized Tree, Textured Fantasy Nature, Ultimate Fantasy RTS; Poly Haven for selected CC0 HDRIs/materials/models; ambientCG for CC0 materials. Verify actual contents and licences per download.

## 6. Caves, mines, and dungeons

Require cave mouths, modular walls/floors/ceilings, stalactites/stalagmites, rock piles, underground streams, mineral deposits, mine supports/ladders/rails/carts/storage, dungeon walls/floors/arches/doors/rooms/pillars/stairs/lamps/containers/debris/landmarks. Every large piece needs separate collision and navigation-blocking treatment. Candidate: Quaternius Modular Dungeon Pack plus reviewed nature/material sources; make unique geometry where modular assembly cannot deliver the intended silhouette.

## 7. Farming, crops, harvestables, and resources

Target at least 20 crop species with seed/plant/growth/harvest stages. Soil plots need tilled, watered, dry, planted, growing, and harvested states. Include orchards, fruit trees, vines, grain, roots, vegetables, herbs, mushrooms, resource nodes (wood, stone, ore, clay, herbs, fibres), harvestable variants, icons/thumbnails, pickup feedback, depletion/regrowth states, irrigation, wells, compost, baskets, crates, sacks, and field markers.

Candidate: Quaternius Ultimate Crops Pack (100+ crop models across 5 growth stages) and farm/settlement kits. Create original stage variants where silhouettes are missing.

## 8. Props and interactables

Families: town clutter; profession work props; exploration objects (keys, documents, maps, journals, relics, crystals, containers, doors, switches, bridges, levers, quest markers); and resource collection props. Every interactive object requires collision proxy, interaction anchor, highlight state, sound mapping, and stable save-state identifier. Every inventory item needs a matching icon and pickup representation.

## 9. Water, weather, VFX, and particles

Implement stylised water for rivers/ponds/lakes/waterfalls/shorelines; rain, snow, fog, wind, dust, leaves, pollen, insects, mist, steam, embers, and environmental particles; day/night skies and lighting presets; wet/dry material variants; non-combat magical/environmental feedback (portals, ambient runes, glows, quest highlights, magical plants, region transitions).

Audit existing VFX before adding more. Keep an asset-to-effect mapping. Provide low/medium/high quality settings, with reduced particle counts and overdraw for lower-end mobile devices. Prefer original Godot shaders/particles or clearly licensed textures/flipbooks.

## 10. Audio

Inventory existing audio before acquisition: filename, duration, sample rate, channels, category, loudness, licence, and actual in-game usage. Required categories: UI; player movement/interaction; world ambience by biome and settlement activity; animal calls/movement; creature-specific ambience; doors/containers/stations/resources; and music themes for town, forest, farm, mountain, cave, dungeon, ruins, swamp, snow, and fantasy realm. Voice is optional and requires written scripts and performer releases.

Sources: Sonniss GDC bundles under their exact bundle licence; Freesound only CC0/CC-BY with attribution records; Incompetech under its selected attribution or paid licence; original composition/commissioned voice for signature content. Never infer commercial rights from a sound-page label alone.

## 11. UI, HUD, fonts, and branding

Create clean vector/raster logo masters and variants; app icon, splash, title background, loading art, and store media. Build responsive menus, character creator, settings, pause/confirmation, HUD, inventory, equipment, character sheet, skills, professions, quests, map, journal, codex/bestiary, crafting, trading, chat, party/social screens, icon families, focus/hover/disabled states, touch controls, and safe-area layouts. Support Arabic RTL and English LTR, text expansion, font fallback, and icon labels. Prefer a coherent native Godot Theme/Control system over disconnected UI packs.

Candidate sources: reviewed Kenney generic UI assets; Cairo and Noto Kufi Arabic under SIL Open Font License, retaining the OFL text.

## 12. Materials and surface library

Target 40–60 tileable material families: stone, cobble, brick, wood, planks, roof tile, soil, mud, grass, sand, gravel, rock, cave stone, moss, snow, ice, wet ground, volcanic rock, fabric/leather-like surfaces. Keep suitable Base Color, Normal, Roughness, AO, Height and only-needed metallic maps. Stylised assets should remain visually coherent; use photoreal PBR selectively. Candidate sources: Poly Haven and ambientCG CC0 downloads.

## 13. World-space technical assets

Treat terrain heightmaps/sculpted meshes, splat masks, collision geometry, navigation source geometry, LOD0/1/2, impostors/billboards, occlusion meshes, UV2/lightmap support, mobile material variants, foliage MultiMesh prototypes, wind parameters, biome water materials, and sky/fog presets as production inputs, not decorative extras. Downloaded models do not automatically provide these systems.

## 14. Marketing and production media

Create original game-specific logo/brand guide, key art for major regions, store capsules, mobile store media, trailer shots, feature icons, gameplay overlays, and release graphics. Screenshots labelled gameplay must be captured from the actual running game, never substituted with concept art.

## 15. Priority acquisition sequence

- **P0 — audit and core world:** inventory all existing assets; deduplicate; verify licences; acquire settlement architecture, stylised nature, race bases, farm animals, crops, and interiors.
- **P1 — world completeness:** farm buildings, modular dungeon, additional character bases/hairstyles, missing animals/creatures, Poly Haven/ambientCG materials, Arabic fonts, and biome audio.
- **P2 — gap filling:** selected CC0/CC-BY audio, additional UI, bespoke story characters/bosses, original shaders, terrain, and region-specific props.
- **P3 — polish:** LOD/HLOD, mobile variants, custom animation coverage, marketing media, and visual/performance optimisation.

## 16. Release blockers

Do not ship assets with unknown authorship/licence, missing licence evidence, incompatible non-commercial terms, missing required attribution, unreviewed reciprocal obligations, broken import/runtime behaviour, unresolved duplicate files, or unapproved visual evidence. Do not ship raw source packs as player-downloadable content. Do not bundle editor-only data, unused textures, or oversized textures into mobile builds without a documented reason.

## 17. Project-specific acceptance

The catalogue is shared, but engine/runtime acceptance is per project. Record the exact stable engine version, import settings, target platforms, renderer, scene-level test, visual evidence, performance measurements, and consuming project commit. A library-level structural pass is not proof that an asset works in every game.
