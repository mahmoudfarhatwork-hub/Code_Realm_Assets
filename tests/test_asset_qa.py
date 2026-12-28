import json
import struct

from factory.asset_qa import inspect_glb_geometry
from factory.glb import BIN_CHUNK, GLB_MAGIC, JSON_CHUNK


def _write_glb(path, document, binary):
    payload = json.dumps(document, separators=(",", ":")).encode("utf-8")
    payload += b" " * ((4 - len(payload) % 4) % 4)
    padded_binary = binary + b"\\x00" * ((4 - len(binary) % 4) % 4)
    chunks = (
        struct.pack("<II", len(payload), JSON_CHUNK) + payload
        + struct.pack("<II", len(padded_binary), BIN_CHUNK) + padded_binary
    )
    path.write_bytes(struct.pack("<III", GLB_MAGIC, 2, 12 + len(chunks)) + chunks)


def _document(*, normals=True, uv=True, material=True, indices=None, mode=4):
    binary = bytearray(96)
    buffer_views = [
        {"buffer": 0, "byteOffset": 0, "byteLength": 36},
        {"buffer": 0, "byteOffset": 36, "byteLength": 36},
        {"buffer": 0, "byteOffset": 72, "byteLength": 24},
    ]
    accessors = [
        {"bufferView": 0, "componentType": 5126, "count": 3, "type": "VEC3",
         "min": [0, 0, 0], "max": [1, 1, 0]},
        {"bufferView": 1, "componentType": 5126, "count": 3, "type": "VEC3"},
        {"bufferView": 2, "componentType": 5126, "count": 3, "type": "VEC2"},
    ]
    attributes = {"POSITION": 0}
    if normals:
        attributes["NORMAL"] = 1
    if uv:
        attributes["TEXCOORD_0"] = 2
    primitive = {"attributes": attributes, "mode": mode}
    if material:
        primitive["material"] = 0
    if indices is not None:
        primitive["indices"] = indices
    return {
        "asset": {"version": "2.0"},
        "buffers": [{"byteLength": len(binary)}],
        "bufferViews": buffer_views,
        "accessors": accessors,
        "materials": [{}] if material else [],
        "meshes": [{"primitives": [primitive]}],
        "nodes": [{"mesh": 0}],
        "scenes": [{"nodes": [0]}],
    }, bytes(binary)


def test_geometry_report_measures_meshes_vertices_and_triangles(tmp_path):
    path = tmp_path / "valid.glb"
    document, binary = _document()
    _write_glb(path, document, binary)

    report = inspect_glb_geometry(path)

    assert report["passed"] is True
    assert report["mesh_count"] == 1
    assert report["primitive_count"] == 1
    assert report["vertex_count"] == 3
    assert report["triangle_count"] == 1
    assert report["normals_coverage_percent"] == 100
    assert report["uv_coverage_percent"] == 100
    assert report["material_coverage_percent"] == 100
    assert report["bounds"]["span"] == [1.0, 1.0, 0.0]


def test_missing_optional_surface_data_is_reported_without_fake_failure(tmp_path):
    path = tmp_path / "blockout.glb"
    document, binary = _document(normals=False, uv=False, material=False)
    _write_glb(path, document, binary)

    report = inspect_glb_geometry(path)

    assert report["passed"] is True
    assert report["normals_coverage_percent"] == 0
    assert report["uv_coverage_percent"] == 0
    assert report["material_coverage_percent"] == 0
    assert report["warnings"]


def test_empty_mesh_is_not_eligible_for_geometry_review(tmp_path):
    path = tmp_path / "empty.glb"
    document, binary = _document()
    document["meshes"] = [{"primitives": []}]
    _write_glb(path, document, binary)

    report = inspect_glb_geometry(path)

    assert report["passed"] is False
    assert any("no primitives" in error for error in report["errors"])
    assert any("no triangle geometry" in error for error in report["errors"])


def test_primitive_requires_position_attribute(tmp_path):
    path = tmp_path / "no-position.glb"
    document, binary = _document()
    document["meshes"][0]["primitives"][0]["attributes"].pop("POSITION")
    _write_glb(path, document, binary)

    report = inspect_glb_geometry(path)

    assert report["passed"] is False
    assert any("POSITION" in error for error in report["errors"])


def test_invalid_index_reference_is_rejected(tmp_path):
    path = tmp_path / "bad-index.glb"
    document, binary = _document(indices=99)
    _write_glb(path, document, binary)

    report = inspect_glb_geometry(path)

    assert report["passed"] is False
    assert any("indices references an invalid accessor" in error for error in report["errors"])


def test_indexed_triangle_count_is_checked(tmp_path):
    path = tmp_path / "bad-triangle-count.glb"
    document, binary = _document()
    document["accessors"].append({
        "bufferView": 0, "componentType": 5123, "count": 4, "type": "SCALAR",
    })
    document["meshes"][0]["primitives"][0]["indices"] = 3
    _write_glb(path, document, binary)

    report = inspect_glb_geometry(path)

    assert report["passed"] is False
    assert any("not divisible by three" in error for error in report["errors"])


def test_invalid_material_reference_is_rejected(tmp_path):
    path = tmp_path / "bad-material.glb"
    document, binary = _document()
    document["meshes"][0]["primitives"][0]["material"] = 8
    _write_glb(path, document, binary)

    report = inspect_glb_geometry(path)

    assert report["passed"] is False
    assert any("invalid material" in error for error in report["errors"])


def test_accessor_bytes_must_fit_inside_the_referenced_buffer_view(tmp_path):
    path = tmp_path / "accessor-overflow.glb"
    document, binary = _document()
    document["accessors"][0]["count"] = 10
    _write_glb(path, document, binary)

    report = inspect_glb_geometry(path)

    assert report["passed"] is False
    assert any("exceeds its bufferView" in error for error in report["errors"])
