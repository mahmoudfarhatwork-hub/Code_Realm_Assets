#!/usr/bin/env python3
"""Import a pinned, allowlisted batch of CC0 character and UI-audio assets via GitHub REST.

No Git checkout is used because the destination repository uses Git SHA-256 objects.
Only the two project-used Quaternius character bases and their dependencies, plus the
explicitly licensed Kenney UI SFX folder, are eligible for this batch.
"""
from __future__ import annotations

import base64
import hashlib
import json
import os
import re
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Any

TARGET_REPOSITORY = os.environ["TARGET_REPOSITORY"]
TARGET_BRANCH = os.environ["TARGET_BRANCH"]
TOKEN = os.environ["GITHUB_TOKEN"]
SOURCE_COMMIT = os.environ["SOURCE_COMMIT"]
SOURCE_REPOSITORY = "mahmoudfarhatwork-hub/Asharaya"
SOURCE_OWNER, SOURCE_NAME = SOURCE_REPOSITORY.split("/", 1)
API_ROOT = f"https://api.github.com/repos/{TARGET_REPOSITORY}"
QUATERNIUS_PAGE = "https://quaternius.itch.io/universal-base-characters"
KENNEY_LICENSE_PATH = "godot_project_FINAL/assets/sounds/ui/LICENSE.txt"
KENNEY_AUDIO_DIRECTORY = "godot_project_FINAL/assets/sounds/ui"
KENNEY_LICENSE_URL = (
    f"https://github.com/{SOURCE_REPOSITORY}/blob/{SOURCE_COMMIT}/{KENNEY_LICENSE_PATH}"
)
QUATERNIUS_FILES = {
    "Superhero_Male_FullBody.gltf",
    "Superhero_Male_FullBody.bin",
    "Superhero_Female_FullBody.gltf",
    "Superhero_Female_FullBody.bin",
    "T_Eye_Brown.png",
    "T_Eye_Normal_png.png",
    "T_Hair_1_BaseColor.png",
    "T_Hair_1_Normal_png.png",
    "T_Hair_2_BaseColor.png",
    "T_Hair_2_Normal.png",
    "T_Superhero_Male_Dark.png",
    "T_Superhero_Male_Normal.png",
    "T_Superhero_Male_Roughness.png",
    "T_Superhero_Female_Dark_BaseColor.png",
    "T_Superhero_Female_Normal.png",
    "T_Superhero_Female_Roughness.png",
}

def api_request(method: str, path: str, payload: dict[str, Any] | None = None) -> dict[str, Any]:
    url = path if path.startswith("https://api.github.com/") else API_ROOT + path
    body = None if payload is None else json.dumps(payload).encode("utf-8")
    headers = {
        "Accept": "application/vnd.github+json",
        "Authorization": f"Bearer {TOKEN}",
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "approved-cc0-asset-ingestion",
    }
    if body is not None:
        headers["Content-Type"] = "application/json"
    request = urllib.request.Request(url, data=body, headers=headers, method=method)
    for attempt in range(5):
        try:
            with urllib.request.urlopen(request, timeout=120) as response:
                raw = response.read()
                return {} if not raw else json.loads(raw.decode("utf-8"))
        except urllib.error.HTTPError as error:
            detail = error.read().decode("utf-8", errors="replace")[:1200]
            if error.code in (429, 500, 502, 503, 504) and attempt < 4:
                import time
                time.sleep(2 ** attempt)
                continue
            raise RuntimeError(f"GitHub API {method} {path} returned {error.code}: {detail}") from error
    raise RuntimeError(f"GitHub API request exhausted retries: {method} {path}")

def source_bytes(path: str) -> bytes:
    quoted = urllib.parse.quote(path, safe="/")
    url = (
        f"https://raw.githubusercontent.com/{SOURCE_REPOSITORY}/"
        f"{SOURCE_COMMIT}/{quoted}"
    )
    request = urllib.request.Request(url, headers={"User-Agent": "approved-cc0-asset-ingestion"})
    with urllib.request.urlopen(request, timeout=120) as response:
        return response.read()

def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()

def create_blob(data: bytes) -> str:
    result = api_request(
        "POST",
        "/git/blobs",
        {"content": base64.b64encode(data).decode("ascii"), "encoding": "base64"},
    )
    return result["sha"]

def upload_source_file(source_path: str, destination_path: str) -> tuple[str, dict[str, Any]]:
    data = source_bytes(source_path)
    blob_sha = create_blob(data)
    return destination_path, {
        "path": destination_path,
        "size_bytes": len(data),
        "sha256": sha256_bytes(data),
        "blob_sha": blob_sha,
        "source_path": source_path,
    }

def create_text_blob(destination_path: str, content: str) -> tuple[str, dict[str, Any]]:
    data = content.encode("utf-8")
    blob_sha = create_blob(data)
    return destination_path, {
        "path": destination_path,
        "size_bytes": len(data),
        "sha256": sha256_bytes(data),
        "blob_sha": blob_sha,
    }

def slugify(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")

def manifest(
    *, asset_id: str, name: str, kind: str, record: dict[str, Any],
    source_name: str, source_url: str, author: str, license_url: str,
    evidence: str, metadata: dict[str, Any], generator_version: str,
) -> dict[str, Any]:
    return {
        "asset_id": asset_id,
        "name": name,
        "kind": kind,
        "revision": 1,
        "primary_file": record["path"],
        "source_name": source_name,
        "source_url": source_url,
        "generator_name": source_name,
        "generator_version": generator_version,
        "content_sha256": record["sha256"],
        "parent_asset_id": "",
        "tags": ["third-party", "CC0-1.0", kind],
        "intended_use": "Reusable portfolio asset; preserve its provenance and licence evidence.",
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
    # Read the destination branch and its current base tree.
    encoded_branch = urllib.parse.quote(TARGET_BRANCH, safe="/")
    branch_info = api_request("GET", f"/git/ref/heads/{encoded_branch}")
    head_sha = branch_info["object"]["sha"]
    head_commit = api_request("GET", f"/git/commits/{head_sha}")
    base_tree_sha = head_commit["tree"]["sha"]
    existing_tree = api_request("GET", f"/git/trees/{base_tree_sha}?recursive=1")
    if existing_tree.get("truncated"):
        raise RuntimeError("Destination tree was truncated; refusing unsafe ingestion")
    existing_paths = {entry["path"] for entry in existing_tree.get("tree", [])}

    # Obtain and validate the exact original Kenney UI-folder licence.
    license_data = source_bytes(KENNEY_LICENSE_PATH)
    license_text = license_data.decode("utf-8-sig")
    expected_license_phrases = (
        "UI SFX Set", "Kenney Vleugels", "Creative Commons Zero, CC0"
    )
    if not all(phrase in license_text for phrase in expected_license_phrases):
        raise RuntimeError("The source UI folder does not contain the expected original CC0 notice")

    # Read the folder listing from the pinned source commit, then keep audio files only.
    encoded_directory = urllib.parse.quote(KENNEY_AUDIO_DIRECTORY, safe="/")
    encoded_commit = urllib.parse.quote(SOURCE_COMMIT, safe="")
    source_listing = api_request(
        "GET",
        f"https://api.github.com/repos/{SOURCE_REPOSITORY}/contents/"
        f"{encoded_directory}?ref={encoded_commit}",
    )
    audio_paths = sorted(
        item["path"] for item in source_listing
        if item.get("type") == "file"
        and item.get("name", "").lower().endswith((".ogg", ".wav"))
    )
    if len(audio_paths) != 151:
        raise RuntimeError(f"Expected 151 UI audio files at the pinned snapshot, found {len(audio_paths)}")

    # Fetch and upload the two Quaternius character bases and their exact dependencies.
    quaternius_source_root = "godot_project_FINAL/assets/characters/quaternius"
    quaternius_records: dict[str, dict[str, Any]] = {}
    paths_to_upload: list[tuple[str, str]] = []
    for filename in sorted(QUATERNIUS_FILES):
        paths_to_upload.append((
            f"{quaternius_source_root}/{filename}",
            f"assets/third_party/quaternius_universal_base_characters/{filename}",
        ))
    for source_path in audio_paths:
        filename = source_path.rsplit("/", 1)[-1]
        paths_to_upload.append((
            source_path,
            f"assets/third_party/kenney_ui_sfx_set/{filename}",
        ))

    uploaded: dict[str, dict[str, Any]] = {}
    with ThreadPoolExecutor(max_workers=6) as executor:
        futures = [
            executor.submit(upload_source_file, source_path, destination_path)
            for source_path, destination_path in paths_to_upload
        ]
        for future in as_completed(futures):
            destination_path, record = future.result()
            uploaded[destination_path] = record

    for filename in sorted(QUATERNIUS_FILES):
        target_path = f"assets/third_party/quaternius_universal_base_characters/{filename}"
        quaternius_records[filename] = uploaded[target_path]

    # Validate all external GLTF dependencies exist in this allowlisted character set.
    model_dependencies: dict[str, list[str]] = {}
    for model_name in ("Superhero_Male_FullBody.gltf", "Superhero_Female_FullBody.gltf"):
        source_model_path = f"{quaternius_source_root}/{model_name}"
        model_data = source_bytes(source_model_path)
        document = json.loads(model_data.decode("utf-8"))
        references: list[str] = []
        for section in ("buffers", "images"):
            for item in document.get(section, []):
                uri = item.get("uri")
                if uri:
                    references.append(uri)
        missing = sorted(set(references) - QUATERNIUS_FILES)
        if missing:
            raise RuntimeError(f"Unapproved dependencies in {model_name}: {missing}")
        model_dependencies[model_name] = sorted(set(references))

    # Prepare every file that will be committed as a Git blob.
    new_records = dict(uploaded)
    def add_text(destination: str, content: str) -> None:
        key, record = create_text_blob(destination, content)
        new_records[key] = record

    quaternius_license_path = "assets/third_party/quaternius_universal_base_characters/PROVENANCE.md"
    add_text(
        quaternius_license_path,
        "# Quaternius Universal Base Characters — source and licence\n\n"
        "- Creator: Quaternius.\n"
        f"- Official pack page: {QUATERNIUS_PAGE}\n"
        "- The official pack page identifies the pack as CC0 1.0 Universal and permits commercial use.\n"
        "- This intake contains only the two Asharaya humanoid base models and the mesh/texture files they reference.\n"
        "- Engine-specific sidecars and animation bundles are not included.\n"
        "- The source commit and per-file hashes are recorded in the manifests.\n"
        "- CC0 text: https://creativecommons.org/publicdomain/zero/1.0/.\n",
    )

    kenney_license_target = "assets/third_party/kenney_ui_sfx_set/LICENSE.txt"
    license_blob = create_blob(license_data)
    new_records[kenney_license_target] = {
        "path": kenney_license_target,
        "size_bytes": len(license_data),
        "sha256": sha256_bytes(license_data),
        "blob_sha": license_blob,
        "source_path": KENNEY_LICENSE_PATH,
    }
    kenney_provenance_path = "assets/third_party/kenney_ui_sfx_set/PROVENANCE.md"
    add_text(
        kenney_provenance_path,
        "# Kenney UI SFX Set — source and licence\n\n"
        "- Creator identified in the original adjacent licence: Kenney Vleugels.\n"
        "- The original LICENSE.txt is preserved unchanged in this directory.\n"
        "- It identifies the pack as UI SFX Set and states Creative Commons Zero (CC0).\n"
        f"- Source snapshot: {SOURCE_REPOSITORY} at {SOURCE_COMMIT}.\n"
        "- Only OGG/WAV files from this UI-only folder were copied; engine import sidecars were omitted.\n",
    )

    quaternius_manifests: list[tuple[str, dict[str, Any]]] = []
    for gender in ("Male", "Female"):
        model_name = f"Superhero_{gender}_FullBody.gltf"
        record = quaternius_records[model_name]
        item = manifest(
            asset_id=f"quaternius-superhero-{gender.lower()}-base",
            name=f"Quaternius Superhero {gender} Base Character",
            kind="character",
            record=record,
            source_name="Quaternius Universal Base Characters",
            source_url=QUATERNIUS_PAGE,
            author="Quaternius",
            license_url=QUATERNIUS_PAGE,
            evidence=(
                "The official Quaternius pack page identifies the assets as CC0 1.0 Universal "
                "and permits personal, educational, and commercial use. The pinned source "
                "commit and content hashes are recorded in metadata."
            ),
            metadata={
                "pack": "Universal Base Characters",
                "source_repository": SOURCE_REPOSITORY,
                "source_commit": SOURCE_COMMIT,
                "source_directory": quaternius_source_root,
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
            "manifests/third_party/quaternius_universal_base_characters/"
            f"{gender.lower()}.json"
        )
        quaternius_manifests.append((manifest_path, item))

    kenney_manifests: list[tuple[str, dict[str, Any]]] = []
    for source_path in audio_paths:
        filename = source_path.rsplit("/", 1)[-1]
        destination_path = f"assets/third_party/kenney_ui_sfx_set/{filename}"
        record = uploaded[destination_path]
        suffix = filename.rsplit(".", 1)[-1].lower()
        stem = filename.rsplit(".", 1)[0]
        asset_id = f"kenney-ui-sfx-{slugify(stem)}-{suffix}"
        item = manifest(
            asset_id=asset_id,
            name=f"Kenney UI SFX — {filename}",
            kind="audio",
            record=record,
            source_name="Kenney UI SFX Set",
            source_url=KENNEY_LICENSE_URL,
            author="Kenney Vleugels",
            license_url=KENNEY_LICENSE_URL,
            evidence=(
                "The original LICENSE.txt was present beside these files in the source folder "
                "and is preserved unchanged. It identifies the set as UI SFX Set by Kenney "
                "Vleugels and states Creative Commons Zero (CC0)."
            ),
            metadata={
                "pack": "UI SFX Set",
                "source_repository": SOURCE_REPOSITORY,
                "source_commit": SOURCE_COMMIT,
                "source_path": source_path,
                "format": suffix,
                "license_file": kenney_license_target,
            },
            generator_version="Source snapshot pinned to 2026-10-12",
        )
        manifest_path = (
            "manifests/third_party/kenney_ui_sfx_set/"
            f"{asset_id}.json"
        )
        kenney_manifests.append((manifest_path, item))

    # Validate manifests with the repository's own JSON Schema before creating the tree.
    schema_encoded_branch = urllib.parse.quote(TARGET_BRANCH, safe="/")
    schema_payload = api_request(
        "GET",
        f"/contents/schemas/asset-manifest.schema.json?ref={schema_encoded_branch}",
    )
    schema_data = base64.b64decode(schema_payload["content"])
    schema = json.loads(schema_data.decode("utf-8"))
    from jsonschema import Draft202012Validator
    validator = Draft202012Validator(schema)

    manifest_items = quaternius_manifests + kenney_manifests
    for path, item in manifest_items:
        validator.validate(item)
        add_text(path, json.dumps(item, ensure_ascii=False, indent=2) + "\n")

    report = {
        "schema_version": 1,
        "source_repository": SOURCE_REPOSITORY,
        "source_commit": SOURCE_COMMIT,
        "created_at": "2026-12-28",
        "policy": "Only explicitly allowlisted character bases and UI SFX with CC0 evidence were ingested.",
        "quaternius": {
            "source_page": QUATERNIUS_PAGE,
            "license": "CC0-1.0",
            "files": quaternius_records,
            "manifests": [path for path, _ in quaternius_manifests],
        },
        "kenney_ui_sfx": {
            "source_license_file": KENNEY_LICENSE_PATH,
            "license": "CC0-1.0",
            "audio_file_count": len(audio_paths),
            "audio_total_bytes": sum(uploaded[
                f"assets/third_party/kenney_ui_sfx_set/{p.rsplit('/', 1)[-1]}"
            ]["size_bytes"] for p in audio_paths),
            "files": [
                uploaded[f"assets/third_party/kenney_ui_sfx_set/{p.rsplit('/', 1)[-1]}"]
                for p in audio_paths
            ],
            "manifests": [path for path, _ in kenney_manifests],
        },
    }
    report_path = "reports/validation/asharaya_cc0_asset_ingestion_2026-12-28.json"
    add_text(report_path, json.dumps(report, ensure_ascii=False, indent=2) + "\n")

    # Refuse to overwrite any path already in the destination repository.
    planned_paths = set(new_records)
    collisions = sorted(planned_paths & existing_paths)
    if collisions:
        raise RuntimeError(f"Destination paths already exist; refusing overwrite: {collisions[:20]}")

    tree_entries = [
        {"path": path, "mode": "100644", "type": "blob", "sha": record["blob_sha"]}
        for path, record in sorted(new_records.items())
    ]
    new_tree = api_request(
        "POST",
        "/git/trees",
        {"base_tree": base_tree_sha, "tree": tree_entries},
    )
    new_commit = api_request(
        "POST",
        "/git/commits",
        {
            "message": "Import verified Quaternius character bases and Kenney UI SFX CC0 assets",
            "tree": new_tree["sha"],
            "parents": [head_sha],
        },
    )

    # Fail rather than overwrite a concurrent update.
    latest_ref = api_request("GET", f"/git/ref/heads/{encoded_branch}")
    if latest_ref["object"]["sha"] != head_sha:
        raise RuntimeError("Destination branch changed during ingestion; no ref update attempted")
    api_request(
        "PATCH",
        f"/git/refs/heads/{encoded_branch}",
        {"sha": new_commit["sha"], "force": False},
    )
    print(
        "CC0 ASSET INGESTION SUCCESS: "
        f"{len(QUATERNIUS_FILES)} Quaternius files; {len(audio_paths)} Kenney UI audio files; "
        f"{len(manifest_items)} validated manifests; commit {new_commit['sha']}"
    )

if __name__ == "__main__":
    main()
