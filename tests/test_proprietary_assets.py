from __future__ import annotations

import hashlib
import json
import struct
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ASSET_ROOT = ROOT / "assets" / "proprietary" / "code_realm"
MANIFEST_PATH = ASSET_ROOT / "manifest.json"


def _git_blob_sha256(payload: bytes) -> str:
    header = f"blob {len(payload)}\\0".encode("ascii")
    return hashlib.sha256(header + payload).hexdigest()


def _read_glb_json(payload: bytes, relative_path: str) -> dict:
    assert len(payload) >= 20, f"{relative_path}: file is too small to be a GLB"
    assert payload[:4] == b"glTF", f"{relative_path}: missing GLB magic"
    version, declared_length = struct.unpack_from("<II", payload, 4)
    assert version == 2, f"{relative_path}: expected GLB v2, got {version}"
    assert declared_length == len(payload), f"{relative_path}: GLB declared length mismatch"

    offset = 12
    json_document = None
    chunk_count = 0
    while offset < len(payload):
        assert offset + 8 <= len(payload), f"{relative_path}: truncated chunk header"
        chunk_length, chunk_type = struct.unpack_from("<II", payload, offset)
        chunk_start = offset + 8
        chunk_end = chunk_start + chunk_length
        assert chunk_end <= len(payload), f"{relative_path}: chunk exceeds file length"
        if chunk_type == 0x4E4F534A:
            assert json_document is None, f"{relative_path}: multiple JSON chunks"
            raw_json = payload[chunk_start:chunk_end].rstrip(b"\\x00 ")
            json_document = json.loads(raw_json.decode("utf-8"))
        offset = chunk_end
        chunk_count += 1

    assert offset == len(payload), f"{relative_path}: trailing or unparsed bytes"
    assert chunk_count >= 1, f"{relative_path}: no GLB chunks"
    assert isinstance(json_document, dict), f"{relative_path}: missing JSON document"
    assert json_document.get("asset", {}).get("version") == "2.0", f"{relative_path}: invalid glTF asset version"
    assert json_document.get("meshes"), f"{relative_path}: no meshes"
    return json_document


def test_owner_proprietary_collection_manifest_and_rights_are_explicit() -> None:
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    assert manifest["asset_set_id"] == "code_realm_owner_proprietary_glb_v1"
    assert manifest["totals"]["files"] == 92
    assert manifest["totals"]["total_bytes"] == 3_052_684
    assert manifest["license"]["open_source_license"] is False
    assert manifest["license"]["public_reuse_granted"] is False
    assert manifest["destination_policy"]["included_in_open_asset_exports"] is False
    assert manifest["repository_visibility"]["visibility"] == "public"


def test_all_92_files_match_source_git_objects_and_parse_as_glb_v2() -> None:
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    assets = manifest["assets"]
    assert len(assets) == 92

    seen_paths: set[str] = set()
    total_bytes = 0
    for asset in assets:
        relative = asset["library_path"]
        assert relative.startswith("assets/proprietary/code_realm/models/")
        assert relative not in seen_paths
        seen_paths.add(relative)
        path = ROOT / relative
        assert path.is_file(), f"missing asset: {relative}"
        payload = path.read_bytes()
        assert len(payload) == asset["size_bytes"], f"size mismatch: {relative}"
        assert _git_blob_sha256(payload) == asset["git_object_sha256"], f"Git object SHA mismatch: {relative}"
        _read_glb_json(payload, relative)
        total_bytes += len(payload)

    assert total_bytes == manifest["totals"]["total_bytes"] == 3_052_684
    assert len({a["git_object_sha256"] for a in assets}) == 91


def test_duplicate_pair_is_documented_without_losing_compatibility_paths() -> None:
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    duplicates = manifest["totals"]["duplicate_groups"]
    assert len(duplicates) == 1
    assert set(duplicates[0]["paths"]) == {
        "assets/models/player/player_character_v1.glb",
        "assets/models/player/player_character_v1_standalone.glb",
    }
