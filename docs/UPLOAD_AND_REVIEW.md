# Upload, first-run, and review checklist

This document is for the repository owner who will upload the foundation archive. It does not grant the package permission to change GitHub settings or publish assets.

## Before the first upload

1. Confirm the destination is `mahmoudfarhatwork-hub/Code_Realm_Assets`.
2. Keep the repository public only for the temporary period already chosen by the owner. Public means every committed file is readable by anyone.
3. Extract the ZIP so `.github/`, `factory/`, `config/`, `docs/`, `tests/`, and `pyproject.toml` are at the repository root. Do not upload an extra wrapper folder around them.
4. Inspect the staged file list. Do not add API keys, personal data, private project files, generator weights, or third-party content without redistribution rights.

## First commit only

If the GitHub repository is still empty, the first foundation upload must establish its initial commit on `main`; a branch or PR cannot be based on a branch with no commit. This is a one-time bootstrap exception. Do not use this as permission to push later batches or regular changes directly to `main`.

Immediately after the initial commit:

- Enable a ruleset/branch protection for `main`.
- Require pull requests for all subsequent changes.
- Require the `Asset Factory CI` check before merge.
- Require an approval from an eligible reviewer other than the PR author where a second reviewer is available; dismiss stale approvals after new commits, block force pushes, and prevent branch deletion. If you are the only eligible collaborator, do not enable a required-review rule that makes every PR impossible to merge. Keep the owner’s documented manual review mandatory until a second reviewer is added.
- Keep Actions workflow permissions read-only. The included workflows only need `contents: read`.

The included files cannot verify that these GitHub settings were actually enabled. Confirm them in repository Settings.

## First-run verification

1. Open **Actions → Asset Factory CI** and confirm the Python 3.11/3.12/3.13 matrix passes.
2. Confirm `Manifest Validation` passes for the example manifest.
3. Run **Blender Headless Validation** manually only when ready to download and execute the pinned Blender archive. It checks the Blender version and glTF exporter; optionally pass a harmless test scene.
4. Confirm no workflow has written to `main`, created a PR, approved an asset, or used a paid/larger runner.
5. On a disposable local worker, install the project and run `python -m pytest -q`, `python scripts/validate_manifests.py`, and `python scripts/doctor.py`.

## Every future batch

1. Create a branch such as `batch/first-diverse-assets`.
2. Preserve incoming originals and failed candidates; do not overwrite earlier revisions.
3. Run intake and inspection, then review the asset visually and inside the actual Godot game.
4. Record human approval/rejection with a reason. Automated checks are not human approval.
5. Export only the latest approved revisions, copy only intended deliverables to the batch tree, and open a PR.
6. Review the diff, licenses, file sizes, CI output, and Godot behavior. Merge manually only after review.

## What a later technical audit should inspect

- Repository tree, first commit, branch/ruleset settings, and the Actions run history.
- Python test/lint results and the manifest/quality-profile consistency.
- Blender exporter/capture results on a real sample asset.
- Godot import, materials, scale, axes, rigging, animation, collisions, scene performance, and in-game visual quality.
- Archive retention, restore test, and SHA-256 parity after upload/download.
- Whether any step unexpectedly uses paid capacity or publishes an unapproved output.

A green Python CI run proves the code tests passed; it does not prove that Blender, Godot, the cloud archive, or actual asset generation is production-ready.
