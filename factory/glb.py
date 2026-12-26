"""Dependency-free structural checks for self-contained binary glTF (GLB) containers."""
from __future__ import annotations

import json
import struct
from pathlib import Path
from typing import Any

GLB_MAGIC = 0x46546C67
JSON_CHUNK = 0x4E4F534A
BIN_CHUNK = 0x004E4942


def _positive_int(value: Any, name: str, *, allow_zero: bool = False) -> int:
    minimum = 0 if allow_zero else 1
    if isinstance(value, bool) or not isinstance(value, int) or value < minimum:
        raise ValueError(f"{name} must be an integer >= {minimum}")
    return value


def _validate_embedded_resources(document: dict[str, Any], bin_chunk_length: int) -> tuple[int, int, int]:
    buffers = document.get("buffers", [])
    if not isinstance(buffers, list):
        raise ValueError("glTF buffers must be an array")
    for index, buffer in enumerate(buffers):
        if not isinstance(buffer, dict):
            raise ValueError(f"glTF buffer {index} must be an object")
        byte_length = _positive_int(buffer.get("byteLength"), f"glTF buffer {index}.byteLength")
        uri = buffer.get("uri")
        if uri is None:
            if index != 0 or bin_chunk_length <= 0:
                raise ValueError("a GLB buffer without a URI must use the embedded BIN chunk")
            if byte_length > bin_chunk_length:
                raise ValueError("glTF buffer byteLength exceeds the embedded BIN chunk")
        elif not isinstance(uri, str) or not uri.startswith("data:"):
            raise ValueError(f"external buffer URI is not allowed in a self-contained GLB: buffer {index}")

    buffer_views = document.get("bufferViews", [])
    if not isinstance(buffer_views, list):
        raise ValueError("glTF bufferViews must be an array")
    for index, view in enumerate(buffer_views):
        if not isinstance(view, dict):
            raise ValueError(f"glTF bufferView {index} must be an object")
        buffer_index = _positive_int(view.get("buffer"), f"glTF bufferView {index}.buffer", allow_zero=True)
        if buffer_index >= len(buffers):
            raise ValueError(f"glTF bufferView {index} references a missing buffer")
        byte_offset = _positive_int(view.get("byteOffset", 0), f"glTF bufferView {index}.byteOffset", allow_zero=True)
        byte_length = _positive_int(view.get("byteLength"), f"glTF bufferView {index}.byteLength")
        buffer_uri = buffers[buffer_index].get("uri")
        if buffer_uri is None and byte_offset + byte_length > bin_chunk_length:
            raise ValueError(f"glTF bufferView {index} exceeds the embedded BIN chunk")

    images = document.get("images", [])
    if not isinstance(images, list):
        raise ValueError("glTF images must be an array")
    for index, image in enumerate(images):
        if not isinstance(image, dict):
            raise ValueError(f"glTF image {index} must be an object")
        uri = image.get("uri")
        if uri is not None:
            if not isinstance(uri, str) or not uri.startswith("data:"):
                raise ValueError(f"external image URI is not allowed in a self-contained GLB: image {index}")
            if "bufferView" in image:
                raise ValueError(f"glTF image {index} cannot declare both uri and bufferView")
        else:
            buffer_view = _positive_int(image.get("bufferView"), f"glTF image {index}.bufferView", allow_zero=True)
            if buffer_view >= len(buffer_views):
                raise ValueError(f"glTF image {index} references a missing bufferView")
    return len(buffers), len(buffer_views), len(images)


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
        bin_chunk_length = 0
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
                bin_chunk_length = chunk_size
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

    buffer_count, buffer_view_count, image_count = _validate_embedded_resources(document, bin_chunk_length)
    return {
        "valid_container": True,
        "self_contained_resources": True,
        "glb_version": version,
        "gltf_version": asset["version"],
        "file_size": size,
        "chunk_count": chunk_count,
        "bin_chunk_count": bin_chunk_count,
        "buffer_count": buffer_count,
        "buffer_view_count": buffer_view_count,
        "image_count": image_count,
        "scene_count": len(document.get("scenes", [])),
        "node_count": len(document.get("nodes", [])),
        "mesh_count": len(document.get("meshes", [])),
        "material_count": len(document.get("materials", [])),
        "animation_count": len(document.get("animations", [])),
    }
