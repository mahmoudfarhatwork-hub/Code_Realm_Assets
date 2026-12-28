#!/usr/bin/env python3
"""Import only the allowlisted CC0 assets already present in Asharaya."""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import subprocess
from pathlib import Path
from typing import Any

SOURCE_COMMIT = "a15820917983ec94b426051e3178f097212af1b7"
SOURCE_REPOSITORY = "mahmoudfarhatwork-hub/Asharaya"
QUATERNIUS_PAGE = "https://quaternius.itch.io/universal-base-characters"
QUATERNIUS_FILES = {
    "Superhero_Male_FullBody.gltf", "Superhero_Male_FullBody.bin",
    "Superhero_Female_FullBody.gltf", "Superhero_Female_FullBody.bin",
    "T_Eye_Brown.png", "T_Eye_Normal_png.png",
    "T_Hair_1_BaseColor.png", "T_Hair_1_Normal_png.png",
    "T_Hair_2_BaseColor.png", "T_Hair_2_Normal.png",
    "T_Superhero_Male_Dark.png", "T_Superhero_Male_Normal.png",
    "T_Superhero_Male_Roughness.png",
    "T_Superhero_Female_Dark_BaseColor.png",
    "T_Superhero_Female_Normal.png", "T_Superhero_Female_Roughness.png",
}
KENNEY_LICENSE = "godot_project_FINAL/assets/sounds/ui/LICENSE.txt"
KENNEY_AUDIO_DIR = "godot_project_FINAL/assets/sounds/ui"
KENNEY_LICENSE_URL = (
    "https://github.com/mahmoudfarhatwork-hub/Asharaya/blob/"
    + SOURCE_COMMIT + "/" + KENNEY_LICENSE
)

def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()

def copy_verified(source: Path, destination: Path, workspace: Path) -> dict[str, Any]:
    if not source.is_file():
        raise FileNotFoundError(f"Required source file is missing: {source}")
    destination.parent.mkdir(parents=True, exist_ok=True)
    expected = sha256(source)
    if destination.exists():
        if sha256(destination) != expected:
            raise RuntimeError(f"Refusing to overwrite a different file: {destination}")
    else:
        shutil.copy2(source, destination)
    return {
        "path": destination.relative_to(workspace).as_posix(),
        "size_bytes": destination.stat().st_size,
        "sha256": expected,
    }

def write_json(path: Path, value: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

def make_manifest(
    *, asset_id: str, name: str, kind: str, file_record: dict[str, Any],
    source_name: str, source_url: str, author: str, license_url: str,
    evidence: str, metadata: dict[str, Any], generator_version: str,
) -> dict[str, Any]:
    return {
        "asset_id": asset_id,
        "name": name,
        "kind": kind,
        "revision": 1,
        "primary_file": file_record["path"],
        "source_name": source_name,
        "source_url": source_url,
        "generator_name": source_name,
        "generator_version": generator_version,
        "content_sha256": file_record["sha256"],
        "parent_asset_id": "",
        "tags": ["third-party", "CC0-1.0", kind],
        "intended_use": "Approved reusable portfolio asset; preserve its provenance and licence evidence.",
        "godot_target": "4.8",
        "metadata": metadata,
        "license": {
            "name": "CC0-1.0",
            "status": "verified",
            "source_url": license_url,
            "author": author,
            "evidence": evidence,
            "commercial_use": True,
            "redistribution": True,
            "modifications": True,
        },
    }

def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=Path, required=True)
    args = parser.parse_args()
    source_root = args.source.resolve()
    workspace = Path.cwd().resolve()
    if not (source_root / ".git").exists():
        raise RuntimeError("Source checkout is not a Git repository")
    actual_commit = subprocess.check_output(
        ["git", "-C", str(source_root), "rev-parse", "HEAD"], text=True
    ).strip()
    if actual_commit != SOURCE_COMMIT:
        raise RuntimeError(f"Unexpected Asharaya commit: {actual_commit}")

    # Quaternius: copy only the two character bases and all referenced dependencies.
    quaternius_source = source_root / "godot_project_FINAL/assets/characters/quaternius"
    quaternius_dest = workspace / "assets/third_party/quaternius_universal_base_characters"
    quaternius_records: dict[str, dict[str, Any]] = {}
    for filename in sorted(QUATERNIUS_FILES):
        quaternius_records[filename] = copy_verified(
            quaternius_source / filename, quaternius_dest / filename, workspace
        )

    model_dependencies: dict[str, list[str]] = {}
    for model_name in ("Superhero_Male_FullBody.gltf", "Superhero_Female_FullBody.gltf"):
        document = json.loads((quaternius_dest / model_name).read_text(encoding="utf-8"))
        references: list[str] = []
        for section in ("buffers", "images"):
            for entry in document.get(section, []):
                uri = entry.get("uri")
                if uri:
                    references.append(uri)
        missing = sorted(set(references) - QUATERNIUS_FILES)
        if missing:
            raise RuntimeError(f"Uncopied dependencies in {model_name}: {missing}")
        for uri in references:
            if not (quaternius_dest / uri).is_file():
                raise RuntimeError(f"Missing copied dependency: {model_name} -> {uri}")
        model_dependencies[model_name] = sorted(set(references))

    (quaternius_dest / "PROVENANCE.md").write_text(
        "# Quaternius Universal Base Characters — source and licence\n\n"
        "- Creator: Quaternius.\n"
        f"- Official pack page: {QUATERNIUS_PAGE}\n"
        "- The official pack page identifies the asset licence as CC0 1.0 Universal "
        "and permits commercial use.\n"
        "- This intake contains only the two humanoid base models used by Asharaya "
        "and their referenced mesh/texture dependencies.\n"
        "- Engine-specific import sidecars and unrelated content were not copied.\n"
        "- Source snapshot and per-file hashes are recorded in the manifests.\n"
        "- Licence text: https://creativecommons.org/publicdomain/zero/1.0/.\n",
        encoding="utf-8",
    )

    quaternius_manifests: list[str] = []
    for gender in ("Male", "Female"):
        model_name = f"Superhero_{gender}_FullBody.gltf"
        record = quaternius_records[model_name]
        manifest = make_manifest(
            asset_id=f"quaternius-superhero-{gender.lower()}-base",
            name=f"Quaternius Superhero {gender} Base Character",
            kind="character",
            file_record=record,
            source_name="Quaternius Universal Base Characters",
            source_url=QUATERNIUS_PAGE,
            author="Quaternius",
            license_url=QUATERNIUS_PAGE,
            evidence=(
                "The official Quaternius pack page identifies the assets as CC0 1.0 Universal "
                "and permits personal, educational, and commercial use. Source commit and "
                "file hashes are retained in metadata."
            ),
            metadata={
                "pack": "Universal Base Characters",
                "source_repository": SOURCE_REPOSITORY,
                "source_commit": SOURCE_COMMIT,
                "source_directory": "godot_project_FINAL/assets/characters/quaternius",
                "format": "glTF 2.0",
                "units": "meters",
                "up_axis": "Y",
                "pack_files": quaternius_records,
                "referenced_dependencies": model_dependencies[model_name],
                "engine_sidecars_copied": False,
            },
            generator_version="Official pack page lists August 2025 release",
        )
        manifest_path = (
            workspace / "manifests/third_party/quaternius_universal_base_characters"
            / f"{gender.lower()}.json"
        )
        write_json(manifest_path, manifest)
        quaternius_manifests.append(manifest_path.relative_to(workspace).as_posix())

    # Kenney: the original CC0 notice is required and retained beside the copied files.
    kenney_source = source_root / KENNEY_AUDIO_DIR
    license_source = source_root / KENNEY_LICENSE
    license_text = license_source.read_text(encoding="utf-8")
    if not all(x in license_text for x in ("UI SFX Set", "Kenney Vleugels", "Creative Commons Zero, CC0")):
        raise RuntimeError("Kenney folder licence does not match the expected original CC0 notice")

    kenney_dest = workspace / "assets/third_party/kenney_ui_sfx_set"
    kenney_dest.mkdir(parents=True, exist_ok=True)
    shutil.copy2(license_source, kenney_dest / "LICENSE.txt")
    audio_sources = sorted(
        p for p in kenney_source.iterdir()
        if p.is_file() and p.suffix.lower() in {".ogg", ".wav"}
    )
    if len(audio_sources) != 151:
        raise RuntimeError(f"Expected 151 licensed UI audio files, found {len(audio_sources)}")

    kenney_records: list[dict[str, Any]] = []
    kenney_manifests: list[str] = []
    for source_file in audio_sources:
        record = copy_verified(source_file, kenney_dest / source_file.name, workspace)
        kenney_records.append(record)
        slug = re.sub(r"[^a-z0-9]+", "-", source_file.stem.lower()).strip("-")
        suffix = source_file.suffix.lower().lstrip(".")
        asset_id = f"kenney-ui-sfx-{slug}-{suffix}"
        manifest = make_manifest(
            asset_id=asset_id,
            name=f"Kenney UI SFX — {source_file.name}",
            kind="audio",
            file_record=record,
            source_name="Kenney UI SFX Set",
            source_url=KENNEY_LICENSE_URL,
            author="Kenney Vleugels",
            license_url=KENNEY_LICENSE_URL,
            evidence=(
                "The original LICENSE.txt is copied unchanged beside this asset. "
                "It identifies the pack as UI SFX Set by Kenney Vleugels and states "
                "Creative Commons Zero (CC0)."
            ),
            metadata={
                "pack": "UI SFX Set",
                "source_repository": SOURCE_REPOSITORY,
                "source_commit": SOURCE_COMMIT,
                "source_path": f"{KENNEY_AUDIO_DIR}/{source_file.name}",
                "format": suffix,
                "license_file": "assets/third_party/kenney_ui_sfx_set/LICENSE.txt",
            },
            generator_version="Source project snapshot pinned to 2026-10-12",
        )
        manifest_path = (
            workspace / "manifests/third_party/kenney_ui_sfx_set" / f"{asset_id}.json"
        )
        write_json(manifest_path, manifest)
        kenney_manifests.append(manifest_path.relative_to(workspace).as_posix())

    report = {
        "schema_version": 1,
        "source_repository": SOURCE_REPOSITORY,
        "source_commit": SOURCE_COMMIT,
        "created_at": "2026-12-28",
        "policy": "Only allowlisted character bases and explicitly licensed UI audio were copied.",
        "quaternius": {
            "source_page": QUATERNIUS_PAGE,
            "license": "CC0-1.0",
            "files": quaternius_records,
            "manifests": quaternius_manifests,
        },
        "kenney_ui_sfx": {
            "source_license_file": KENNEY_LICENSE,
            "license": "CC0-1.0",
            "audio_file_count": len(kenney_records),
            "total_bytes": sum(x["size_bytes"] for x in kenney_records),
            "files": kenney_records,
            "manifests": kenney_manifests,
        },
    }
    report_path = workspace / "reports/validation/asharaya_cc0_asset_ingestion_2026-12-28.json"
    write_json(report_path, report)

    from jsonschema import Draft202012Validator
    schema = json.loads(
        (workspace / "schemas/asset-manifest.schema.json").read_text(encoding="utf-8")
    )
    validator = Draft202012Validator(schema)
    for relative_path in quaternius_manifests + kenney_manifests:
        manifest = json.loads((workspace / relative_path).read_text(encoding="utf-8"))
        errors = list(validator.iter_errors(manifest))
        if errors:
            detail = "; ".join(error.message for error in errors)
            raise RuntimeError(f"Invalid manifest {relative_path}: {detail}")

    print(
        "CC0 ASSET INGESTION PASSED: "
        f"{len(quaternius_records)} Quaternius files; "
        f"{len(kenney_records)} Kenney UI audio files; "
        f"{len(quaternius_manifests) + len(kenney_manifests)} manifests."
    )

if __name__ == "__main__":
    main()
