# Licensing and provenance policy

Every third-party asset, texture, model, dataset, script, generator, model checkpoint, and material source requires its own record.

Record the source URL, creator, exact license name/version, acquisition date, evidence URL or archived text, commercial-use permission, modification permission, redistribution permission, attribution requirements, share-alike obligations, model-weight license, training-data restrictions when known, and component dependencies.

Statuses:

- `verified`: primary evidence has been reviewed and the recorded intended rights are confirmed. The current manifest validator requires evidence plus explicit `true` values for commercial use, redistribution, and modifications.
- `unclear`: blocked pending review; not eligible for approval or release packaging.
- `incompatible`: prohibited for the intended use; not eligible for approval or release packaging.
- `original`: created by the project team; still document authorship/provenance and embedded third-party components.

A site's general terms do not automatically license every asset hosted there. A permissive code license does not automatically license model weights or training data. Never assume open weights means unrestricted commercial use.

Because this repository is a public, reusable asset library, distinguish two rights: (1) permission to include an asset in a finished game/product, and (2) permission to redistribute the asset itself through this shared repository to project collaborators and the public. Both must be explicitly compatible with the intended use. A licence such as Quaternius QAL may permit commercial game use while prohibiting standalone asset redistribution; such files must not be committed to this public shared library. Keep only provenance metadata and a blocked/external-use status here, or use a separately controlled project-local acquisition workflow that complies with the licence.

The repository is public during initial development. Do not upload private or non-redistributable files to it. License approval for use inside the game is distinct from permission to publish raw source files in this public repository. Obtain the separate rights needed for each type of redistribution.
