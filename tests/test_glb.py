import json
import struct
import pytest
from factory.glb import GLB_MAGIC, JSON_CHUNK, inspect_glb


def _write_glb(path):
    document = json.dumps({"asset": {"version": "2.0"}, "scenes": [{}], "nodes": []}).encode()
    document += b" " * ((4 - len(document) % 4) % 4)
    total = 12 + 8 + len(document)
    path.write_bytes(struct.pack("<III", GLB_MAGIC, 2, total) +
                     struct.pack("<II", len(document), JSON_CHUNK) + document)


def test_glb_header_and_json_are_checked(tmp_path):
    path = tmp_path / "test.glb"
    _write_glb(path)
    report = inspect_glb(path)
    assert report["valid_container"] is True
    assert report["scene_count"] == 1


def test_invalid_magic_is_rejected(tmp_path):
    path = tmp_path / "bad.glb"
    path.write_bytes(b"not a glb file and longer")
    with pytest.raises(ValueError):
        inspect_glb(path)
