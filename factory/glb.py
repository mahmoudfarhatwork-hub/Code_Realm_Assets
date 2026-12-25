"""Dependency-free structural checks for binary glTF (GLB) containers."""
from __future__ import annotations

import json
import struct
from pathlib import Path

GLB_MAGIC = 0x46546C67
JSON_CHUNK = 0x4E4F534A
BIN_CHUNK = 0x004E4942


def inspect_glb(path: str | Path) -> dict[str, object]:
    target = Path(path)
    if not target.is_file():
        raise FileNotFoundError(target)
    size = target.stat().st_size
    if size < 20:
        raise ValueError("GLB is too small to contain a header and JSON chunk")
    with target.open("rb") as stream:
        header = stream.read(12)
        if len(header) != 12:
            raise ValueError("truncated GLB header")
        magic, version, declared_length = struct.unpack("<III", header)
        if magic != GLB_MAGIC:
            raise ValueError("invalid GLB magic")
        if version != 2:
            raise ValueError(f"unsupported GLB version: {version}; expected 2")
        if declared_length != size:
            raise ValueError(f"GLB declared length {declared_length} differs from file size {size}")

        chunk_header = stream.read(8)
        if len(chunk_header) != 8:
            raise ValueError("missing GLB JSON chunk header")
        json_length, json_type = struct.unpack("<II", chunk_header)
        if json_type != JSON_CHUNK:
            raise ValueError("first GLB chunk must be JSON")
        if json_length == 0 or json_length % 4:
            raise ValueError("GLB JSON chunk length must be positive and 4-byte aligned")
        if 20 + json_length > size:
            raise ValueError("GLB JSON chunk exceeds file length")
        payload = stream.read(json_length)
        if len(payload) != json_length:
            raise ValueError("truncated GLB JSON chunk")
        payload = payload.rstrip(b" \t\r\n\x00")

        remaining = size - (20 + json_length)
        chunk_count = 1
        bin_chunk_count = 0
        while remaining:
            if remaining < 8:
                raise ValueError("trailing bytes are not a complete GLB chunk")
            raw = stream.read(8)
            if len(raw) != 8:
                raise ValueError("truncated GLB chunk header")
            chunk_size, chunk_kind = struct.unpack("<II", raw)
            remaining -= 8
            if chunk_size % 4 or chunk_size > remaining:
                raise ValueError("invalid GLB chunk size")
            if chunk_kind == JSON_CHUNK:
                raise ValueError("GLB must not contain a second JSON chunk")
            if chunk_kind == BIN_CHUNK:
                bin_chunk_count += 1
                if bin_chunk_count > 1:
                    raise ValueError("GLB must not contain multiple BIN chunks")
                if chunk_count != 1:
                    raise ValueError("GLB BIN chunk must directly follow JSON chunk")
            stream.seek(chunk_size, 1)
            remaining -= chunk_size
            chunk_count += 1

    try:
        document = json.loads(payload.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ValueError(f"invalid GLB JSON chunk: {exc}") from exc
    asset = document.get("asset") if isinstance(document, dict) else None
    if not isinstance(asset, dict) or asset.get("version") != "2.0":
        raise ValueError("glTF asset.version must be '2.0'")
    for key in ("scenes", "nodes", "meshes", "materials", "animations"):
        if key in document and not isinstance(document[key], list):
            raise ValueError(f"glTF {key} must be an array")

    return {
        "valid_container": True,
        "glb_version": version,
        "gltf_version": asset["version"],
        "file_size": size,
        "chunk_count": chunk_count,
        "bin_chunk_count": bin_chunk_count,
        "scene_count": len(document.get("scenes", [])),
        "node_count": len(document.get("nodes", [])),
        "mesh_count": len(document.get("meshes", [])),
        "material_count": len(document.get("materials", [])),
        "animation_count": len(document.get("animations", [])),
    }
