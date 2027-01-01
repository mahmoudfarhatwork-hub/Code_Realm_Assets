#!/usr/bin/env python3
"""Import the free Quaternius Stylized Nature Standard archive after exact CC0 checks.

The ZIP is pinned by SHA-256, CRC-checked, and its own License_Standard.txt is
retained unchanged. Only glTF files and their referenced dependencies are copied.
Paid Pro/Source downloads are never requested.
"""
from __future__ import annotations

import base64
import hashlib
import json
import os
import posixpath
import re
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
import zipfile
from pathlib import PurePosixPath
from typing import Any

TARGET_REPOSITORY = os.environ["TARGET_REPOSITORY"]
TARGET_BRANCH = os.environ["TARGET_BRANCH"]
TOKEN = os.environ["GITHUB_TOKEN"]
API_ROOT = f"https://api.github.com/repos/{TARGET_REPOSITORY}"

ARCHIVE_URL = "https://opengameart.org/sites/default/files/stylized_nature_megakitstandard.zip"
OFFICIAL_PAGE = "https://quaternius.itch.io/stylized-nature-megakit"
EXPECTED_ARCHIVE_SHA256 = "298f6732b872e4cf7b30e6e7abf9641c7f6dc6b326df37ac089533ed7e3d58c9"
EXPECTED_ARCHIVE_BYTES = 104088529
PACK_ID = "quaternius-stylized-nature-standard-v1"
DEST_ROOT = "assets/third_party/quaternius_stylized_nature_standard"
MANIFEST_ROOT = "manifests/third_party/quaternius_stylized_nature_standard"
REPORT_PATH = "reports/validation/quaternius_stylized_nature_standard_ingestion_2027-01-01.json"
ACQUISITION_DATE = "2027-01-01"


def backoff(attempt: int) -> None:
    time.sleep(min(2 ** attempt, 30))


def download_archive(destination: str) -> tuple[int, str]:
    request_headers = {
        "User-Agent": "Code-Realm-Asset-Library/1.0",
        "Accept": "application/zip,application/octet-stream,*/*",
    }
    last_error: Exception | None = None
    for attempt in range(7):
        try:
            request = urllib.request.Request(ARCHIVE_URL, headers=request_headers)
            digest = hashlib.sha256()
            total = 0
            with urllib.request.urlopen(request, timeout=240) as response, open(destination, "wb") as output:
                while True:
                    chunk = response.read(1024 * 1024)
                    if not chunk:
                        break
                    output.write(chunk)
                    digest.update(chunk)
                    total += len(chunk)
            actual_hash = digest.hexdigest()
            if total != EXPECTED_ARCHIVE_BYTES:
                raise RuntimeError(f"Archive size mismatch: expected {EXPECTED_ARCHIVE_BYTES}, got {total}")
            if actual_hash != EXPECTED_ARCHIVE_SHA256:
                raise RuntimeError(f"Archive SHA-256 mismatch: expected {EXPECTED_ARCHIVE_SHA256}, got {actual_hash}")
            return total, actual_hash
        except urllib.error.HTTPError as exc:
            last_error = exc
            if exc.code not in (408, 425, 429, 500, 502, 503, 504) or attempt == 6:
                raise
        except (urllib.error.URLError, TimeoutError, ConnectionError, OSError) as exc:
            last_error = exc
            if attempt == 6:
                raise
        backoff(attempt)
    raise RuntimeError(f"Archive download failed: {last_error}")


def api_request(method: str, path: str, payload: dict[str, Any] | None = None) -> dict[str, Any]:
    url = path if path.startswith("https://api.github.com/") else API_ROOT + path
    body = None if payload is None else json.dumps(payload).encode("utf-8")
    headers = {
        "Accept": "application/vnd.github+json",
        "Authorization": f"Bearer {TOKEN}",
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "verified-cc0-asset-ingestion",
    }
    if body is not None:
        headers["Content-Type"] = "application/json"
    last_error: Exception | None = None
    for attempt in range(7):
        request = urllib.request.Request(url, data=body, headers=headers, method=method)
        try:
            with urllib.request.urlopen(request, timeout=180) as response:
                raw = response.read()
                return {} if not raw else json.loads(raw.decode("utf-8"))
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode("utf-8", errors="replace")[:1200]
            last_error = RuntimeError(f"GitHub API {method} {path} returned {exc.code}: {detail}")
            if exc.code not in (408, 425, 429, 500, 502, 503, 504) or attempt == 6:
                raise last_error from exc
        except (urllib.error.URLError, TimeoutError, ConnectionError, OSError) as exc:
            last_error = exc
            if attempt == 6:
                raise
        backoff(attempt)
    raise RuntimeError(f"GitHub API retry limit reached: {last_error}")


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def git_blob_sha256(data: bytes) -> str:
    return hashlib.sha256(b"blob " + str(len(data)).encode("ascii") + b"\0" + data).hexdigest()


def slug(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")


def safe_member_name(name: str) -> str:
    clean = name.replace("\\", "/")
    pure = PurePosixPath(clean)
    if pure.is_absolute() or any(part in ("", ".", "..") for part in pure.parts):
        raise RuntimeError(f"Unsafe ZIP member path: {name}")
    return pure.as_posix()


def model_kind(member: str) -> str:
    stem = PurePosixPath(member).stem.lower()
    if any(word in stem for word in ("tree", "bush", "plant", "flower", "grass", "fern", "mushroom", "leaf", "shrub")):
        return "vegetation"
    return "environment"


def gltf_dependencies(member: str, document: dict[str, Any], names: set[str]) -> set[str]:
    dependencies: set[str] = set()
    parent = posixpath.dirname(member)
    for section in ("buffers", "images"):
        for item in document.get(section, []):
            uri = item.get("uri")
            if not uri or uri.startswith("data:"):
                continue
            parsed = urllib.parse.urlsplit(uri)
            if parsed.scheme or parsed.netloc:
                raise RuntimeError(f"External URI not permitted in {member}: {uri}")
            relative = urllib.parse.unquote(parsed.path).replace("\\", "/")
            resolved = posixpath.normpath(posixpath.join(parent, relative))
            if resolved in ("..", "") or resolved.startswith("../") or resolved not in names:
                raise RuntimeError(f"Missing/unsafe dependency in {member}: {uri} -> {resolved}")
            dependencies.add(resolved)
    return dependencies


def main() -> None:
    tmp = tempfile.NamedTemporaryFile(prefix="quaternius-nature-", suffix=".zip", delete=False)
    archive_path = tmp.name
    tmp.close()
    try:
        archive_bytes, archive_hash = download_archive(archive_path)
        with zipfile.ZipFile(archive_path, "r") as archive:
            corrupted = archive.testzip()
            if corrupted:
                raise RuntimeError(f"ZIP CRC failed for member {corrupted}")
            member_map: dict[str, zipfile.ZipInfo] = {}
            for info in archive.infolist():
                if info.is_dir():
                    continue
                clean = safe_member_name(info.filename)
                if clean in member_map:
                    raise RuntimeError(f"Duplicate ZIP path after normalization: {clean}")
                member_map[clean] = info

            license_members = [
                path for path in member_map
                if PurePosixPath(path).name.lower() == "license_standard.txt"
            ]
            if len(license_members) != 1:
                raise RuntimeError(f"Expected one License_Standard.txt, found {len(license_members)}")
            license_member = license_members[0]
            license_bytes = archive.read(member_map[license_member])
            license_text = license_bytes.decode("utf-8-sig")
            if "CC0" not in license_text.upper() or "1.0" not in license_text:
                raise RuntimeError("The ZIP's own licence file does not state CC0 1.0")

            models = sorted(path for path in member_map if PurePosixPath(path).suffix.lower() == ".gltf")
            if not models:
                raise RuntimeError("No glTF models found in Standard archive")

            names = set(member_map)
            selected: set[str] = {license_member}
            model_deps: dict[str, list[str]] = {}
            for model in models:
                try:
                    document = json.loads(archive.read(member_map[model]).decode("utf-8"))
                except (UnicodeDecodeError, json.JSONDecodeError) as exc:
                    raise RuntimeError(f"Invalid glTF JSON {model}: {exc}") from exc
                deps = gltf_dependencies(model, document, names)
                model_deps[model] = sorted(deps)
                selected.add(model)
                selected.update(deps)

            selected_bytes = {name: archive.read(member_map[name]) for name in sorted(selected)}

        # The archive is validated before any Git object is written.
        branch_ref = urllib.parse.quote(TARGET_BRANCH, safe="/")
        ref = api_request("GET", f"/git/ref/heads/{branch_ref}")
        parent_sha = ref["object"]["sha"]
        parent_commit = api_request("GET", f"/git/commits/{parent_sha}")
        base_tree_sha = parent_commit["tree"]["sha"]
        tree_state = api_request("GET", f"/git/trees/{base_tree_sha}?recursive=1")
        if tree_state.get("truncated"):
            raise RuntimeError("Destination tree truncated; refusing import")
        existing = {
            item["path"]: item["sha"]
            for item in tree_state.get("tree", [])
            if item.get("type") == "blob"
        }

        pending: dict[str, bytes] = {}
        records: dict[str, dict[str, Any]] = {}

        def add(path: str, data: bytes, source_member: str = "") -> None:
            blob_sha = git_blob_sha256(data)
            if path in existing:
                if existing[path] != blob_sha:
                    raise RuntimeError(f"Destination collision with different bytes: {path}")
            else:
                pending[path] = data
            records[path] = {
                "path": path,
                "size_bytes": len(data),
                "sha256": sha256_bytes(data),
                "git_blob_sha256": blob_sha,
                "source_member": source_member,
            }

        for member, data in selected_bytes.items():
            if member == license_member:
                continue
            add(f"{DEST_ROOT}/files/{member}", data, member)

        license_path = f"{DEST_ROOT}/LICENSE_Standard.txt"
        add(license_path, license_bytes, license_member)

        model_manifest_paths: list[str] = []
        asset_rows: list[dict[str, Any]] = []
        for model in models:
            model_path = f"{DEST_ROOT}/files/{model}"
            model_record = records[model_path]
            deps = [
                {
                    "path": f"{DEST_ROOT}/files/{dep}",
                    "sha256": records[f"{DEST_ROOT}/files/{dep}"]["sha256"],
                }
                for dep in model_deps[model]
            ]
            model_slug = slug(PurePosixPath(model).stem)[:36] or "model"
            asset_id = f"quaternius-nature-{model_slug}-{model_record['sha256'][:8]}"
            manifest = {
                "asset_id": asset_id,
                "name": f"Quaternius Stylized Nature — {PurePosixPath(model).stem}",
                "kind": model_kind(model),
                "revision": 1,
                "primary_file": model_path,
                "source_name": "Quaternius — Stylized Nature MegaKit Standard",
                "source_url": OFFICIAL_PAGE,
                "generator_name": "Quaternius",
                "generator_version": "Standard archive; July 2024 pack",
                "content_sha256": model_record["sha256"],
                "parent_asset_id": PACK_ID,
                "tags": ["third-party", "CC0-1.0", "quaternius", "stylized-nature"],
                "intended_use": "Reusable stylized nature/environment asset; preserve CC0 provenance.",
                "godot_target": "4.8",
                "metadata": {
                    "pack_id": PACK_ID,
                    "acquisition_date": ACQUISITION_DATE,
                    "archive_url": ARCHIVE_URL,
                    "archive_sha256": archive_hash,
                    "source_archive_member": model,
                    "dependencies": deps,
                    "license_file": license_path,
                },
                "license": {
                    "name": "CC0 1.0 Universal",
                    "status": "verified",
                    "source_url": OFFICIAL_PAGE,
                    "author": "Quaternius",
                    "evidence": (
                        f"The original {PurePosixPath(license_member).name} was extracted unchanged "
                        f"from archive SHA-256 {archive_hash}; licence SHA-256 {sha256_bytes(license_bytes)}. "
                        "The official creator page identifies this pack as CC0 1.0 Universal."
                    ),
                    "commercial_use": True,
                    "redistribution": True,
                    "modifications": True,
                },
            }
            path = f"{MANIFEST_ROOT}/{asset_id}.json"
            add(path, (json.dumps(manifest, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
            model_manifest_paths.append(path)
            asset_rows.append({
                "asset_id": asset_id,
                "model": model_path,
                "sha256": model_record["sha256"],
                "manifest": path,
                "dependency_count": len(deps),
            })

        pack_manifest = {
            "asset_id": PACK_ID,
            "name": "Quaternius Stylized Nature MegaKit — Standard CC0 Collection",
            "kind": "vegetation",
            "revision": 1,
            "primary_file": f"{DEST_ROOT}/files/{models[0]}",
            "source_name": "Quaternius",
            "source_url": OFFICIAL_PAGE,
            "generator_name": "Quaternius",
            "generator_version": "Standard archive; July 2024 pack",
            "content_sha256": "",
            "parent_asset_id": "",
            "tags": ["third-party", "CC0-1.0", "nature", "vegetation", "standard"],
            "intended_use": "Collection manifest for the free Standard CC0 portion of Stylized Nature MegaKit.",
            "godot_target": "4.8",
            "metadata": {
                "acquisition_date": ACQUISITION_DATE,
                "archive_url": ARCHIVE_URL,
                "archive_sha256": archive_hash,
                "archive_bytes": archive_bytes,
                "archive_license_member": license_member,
                "license_sha256": sha256_bytes(license_bytes),
                "model_count": len(models),
                "ingested_file_count": len(selected_bytes),
                "asset_manifests": model_manifest_paths,
                "assets": asset_rows,
            },
            "license": {
                "name": "CC0 1.0 Universal",
                "status": "verified",
                "source_url": OFFICIAL_PAGE,
                "author": "Quaternius",
                "evidence": (
                    f"Archive SHA-256 {archive_hash}; its original {PurePosixPath(license_member).name} "
                    f"was retained unchanged (SHA-256 {sha256_bytes(license_bytes)}); official creator page "
                    "identifies the pack as CC0."
                ),
                "commercial_use": True,
                "redistribution": True,
                "modifications": True,
            },
        }
        pack_path = f"{MANIFEST_ROOT}/pack.json"
        add(pack_path, (json.dumps(pack_manifest, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))

        provenance = (
            "# Quaternius Stylized Nature MegaKit — Standard intake\n\n"
            f"- Creator: Quaternius.\n- Official pack page: {OFFICIAL_PAGE}\n"
            f"- Download source: {ARCHIVE_URL}\n- Acquisition date: {ACQUISITION_DATE}\n"
            f"- Archive size: {archive_bytes} bytes.\n- Archive SHA-256: {archive_hash}\n"
            f"- Original licence member: {license_member}\n"
            f"- Retained licence SHA-256: {sha256_bytes(license_bytes)} (copied unchanged).\n"
            f"- Models ingested: {len(models)} glTF files. This records the Standard edition actually received, "
            "not the full 116-model marketing count.\n"
            "- Included files are the glTF files and every referenced buffer/image dependency.\n"
            "- No Pro or Source edition was downloaded or included.\n"
        )
        add(f"{DEST_ROOT}/PROVENANCE.md", provenance.encode("utf-8"))

        report = {
            "schema_version": 1,
            "asset_pack_id": PACK_ID,
            "source": {
                "official_page": OFFICIAL_PAGE,
                "archive_url": ARCHIVE_URL,
                "acquisition_date": ACQUISITION_DATE,
                "archive_sha256": archive_hash,
                "archive_bytes": archive_bytes,
                "license_member": license_member,
                "license_sha256": sha256_bytes(license_bytes),
            },
            "validation": {
                "archive_sha256": "matched",
                "zip_crc": "passed",
                "license_file": "retained_unchanged",
                "license_status": "CC0-1.0 verified",
                "gltf_json_count": len(models),
                "gltf_dependencies": "all buffers and image URIs resolved",
                "selected_file_count": len(selected_bytes),
                "new_paths": len(pending),
            },
            "assets": asset_rows,
            "file_inventory": [records[k] for k in sorted(records)],
        }
        add(REPORT_PATH, (json.dumps(report, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))

        # Validate every model manifest and the collection manifest against the live schema.
        schema_ref = urllib.parse.quote(TARGET_BRANCH, safe="/")
        schema_obj = api_request("GET", f"/contents/schemas/asset-manifest.schema.json?ref={schema_ref}")
        schema = json.loads(base64.b64decode(schema_obj["content"]).decode("utf-8"))
        from jsonschema import Draft202012Validator
        validator = Draft202012Validator(schema)
        for path in model_manifest_paths + [pack_path]:
            if path in pending:
                content = pending[path]
            else:
                blob_obj = api_request("GET", f"/git/blobs/{existing[path]}")
                content = base64.b64decode(blob_obj["content"])
            validator.validate(json.loads(content.decode("utf-8")))

        if not pending:
            print(f"ALREADY INGESTED: {len(models)} models and {len(selected_bytes)} files; every Git blob matches.")
            return

        # Serial uploads plus retry/backoff avoid GitHub transient backend connection limits.
        entries: list[dict[str, str]] = []
        for path, data in sorted(pending.items()):
            blob = api_request(
                "POST",
                "/git/blobs",
                {"content": base64.b64encode(data).decode("ascii"), "encoding": "base64"},
            )
            expected = git_blob_sha256(data)
            if blob.get("sha") != expected:
                raise RuntimeError(f"Unexpected Git blob SHA returned for {path}")
            entries.append({"path": path, "mode": "100644", "type": "blob", "sha": blob["sha"]})

        new_tree = api_request("POST", "/git/trees", {"base_tree": base_tree_sha, "tree": entries})
        commit = api_request(
            "POST",
            "/git/commits",
            {
                "message": "Add verified Quaternius Stylized Nature Standard CC0 assets",
                "tree": new_tree["sha"],
                "parents": [parent_sha],
            },
        )
        latest_ref = api_request("GET", f"/git/ref/heads/{branch_ref}")
        if latest_ref["object"]["sha"] != parent_sha:
            raise RuntimeError("Target branch changed during ingestion; refusing to update its ref")
        api_request("PATCH", f"/git/refs/heads/{branch_ref}", {"sha": commit["sha"], "force": False})
        print(
            f"INGESTION SUCCESS: {len(models)} glTF models, {len(selected_bytes)} selected files, "
            f"{len(pending)} new paths; commit {commit['sha']}"
        )
    finally:
        try:
            os.unlink(archive_path)
        except OSError:
            pass


if __name__ == "__main__":
    main()
