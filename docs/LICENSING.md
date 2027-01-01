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

## Owner-authorized proprietary assets in the public repository

A narrow exception exists for assets that the repository owner explicitly directs the project to store here and asserts are owner-controlled original work. These files must live in a separate `assets/proprietary/<project>/` namespace with a dedicated All Rights Reserved notice and a machine-readable provenance manifest. This exception is **not** an open-source, CC0, or third-party redistribution approval.

The repository may be public. In that case, the files are publicly downloadable even though no reuse license is granted. The owner must explicitly understand and authorize that exposure before ingestion. Do not treat an All Rights Reserved notice as access control or confidentiality.

Proprietary assets must remain excluded from `package-approved`, public free/open asset exports, redistribution batches, and any generic license-verified status. Record owner assertions as assertions; do not claim independent proof of authorship. If a third-party component is found, stop and resolve its license before further distribution.
