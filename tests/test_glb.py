import json
import struct
import pytest
from factory.glb import GLB_MAGIC, JSON_CHUNK, BIN_CHUNK, inspect_glb


def _write_glb(path, document=None, binary=None):
    document = document or {"asset": {"version": "2.0"}, "scenes": [{}], "nodes": []}
    payload = json.dumps(document, separators=(",", ":")).encode()
    payload += b" " * ((4 - len(payload) % 4) % 4)
    chunks = [struct.pack("<II", len(payload), JSON_CHUNK) + payload]
    if binary is not None:
        padded = binary + b"\x00" * ((4 - len(binary) % 4) % 4)
        chunks.append(struct.pack("<II", len(padded), BIN_CHUNK) + padded)
    body = b"".join(chunks)
    path.write_bytes(struct.pack("<III", GLB_MAGIC, 2, 12 + len(body)) + body)


def test_glb_header_and_json_are_checked(tmp_path):
    path = tmp_path / "test.glb"
    _write_glb(path)
    report = inspect_glb(path)
    assert report["valid_container"] is True
    assert report["scene_count"] == 1
    assert report["self_contained_resources"] is True


def test_invalid_magic_is_rejected(tmp_path):
    path = tmp_path / "bad.glb"
    path.write_bytes(b"not a glb file and longer")
    with pytest.raises(ValueError):
        inspect_glb(path)


def test_external_buffer_uri_is_rejected(tmp_path):
    path = tmp_path / "external-buffer.glb"
    _write_glb(path, {
        "asset": {"version": "2.0"},
        "buffers": [{"byteLength": 8, "uri": "https://example.org/mesh.bin"}],
    })
    with pytest.raises(ValueError, match="external buffer URI"):
        inspect_glb(path)


def test_external_image_uri_is_rejected(tmp_path):
    path = tmp_path / "external-image.glb"
    _write_glb(path, {
        "asset": {"version": "2.0"},
        "images": [{"uri": "../textures/albedo.png"}],
    })
    with pytest.raises(ValueError, match="external image URI"):
        inspect_glb(path)


def test_embedded_buffer_must_have_binary_chunk(tmp_path):
    path = tmp_path / "missing-bin.glb"
    _write_glb(path, {
        "asset": {"version": "2.0"},
        "buffers": [{"byteLength": 8}],
    })
    with pytest.raises(ValueError, match="embedded BIN chunk"):
        inspect_glb(path)


def test_buffer_view_must_stay_inside_binary_chunk(tmp_path):
    path = tmp_path / "bad-view.glb"
    _write_glb(path, {
        "asset": {"version": "2.0"},
        "buffers": [{"byteLength": 8}],
        "bufferViews": [{"buffer": 0, "byteOffset": 4, "byteLength": 8}],
    }, binary=b"12345678")
    with pytest.raises(ValueError, match="exceeds the embedded BIN"):
        inspect_glb(path)
