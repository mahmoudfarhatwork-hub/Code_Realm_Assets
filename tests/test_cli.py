from pathlib import Path
from factory.cli import main


def test_cli_manifest_validation_succeeds_from_repo_root(monkeypatch):
    root = Path(__file__).parents[1]
    monkeypatch.chdir(root)
    assert main(["validate-manifest", "examples/manifests/demo_prop.json"]) == 0


def test_rejection_copies_asset_to_rejected_archive(tmp_path):
    import json
    import struct
    from factory.pipeline import intake_asset, inspect_asset
    from factory.models import AssetStatus
    from factory.registry import AssetRegistry

    manifest = Path(__file__).parents[1] / "examples/manifests/demo_prop.json"
    source = tmp_path / "marker.glb"
    binary = bytes(96)
    document = {
        "asset": {"version": "2.0"},
        "buffers": [{"byteLength": len(binary)}],
        "bufferViews": [
            {"buffer": 0, "byteOffset": 0, "byteLength": 36},
            {"buffer": 0, "byteOffset": 36, "byteLength": 36},
            {"buffer": 0, "byteOffset": 72, "byteLength": 24},
        ],
        "accessors": [
            {"bufferView": 0, "componentType": 5126, "count": 3, "type": "VEC3",
             "min": [0, 0, 0], "max": [1, 1, 0]},
            {"bufferView": 1, "componentType": 5126, "count": 3, "type": "VEC3"},
            {"bufferView": 2, "componentType": 5126, "count": 3, "type": "VEC2"},
        ],
        "materials": [{}],
        "meshes": [{"primitives": [{"attributes": {
            "POSITION": 0, "NORMAL": 1, "TEXCOORD_0": 2,
        }, "mode": 4, "material": 0}]}],
        "nodes": [{"mesh": 0}],
        "scenes": [{"nodes": [0]}],
    }
    payload = json.dumps(document, separators=(",", ":")).encode()
    payload += b" " * ((4 - len(payload) % 4) % 4)
    chunks = (
        struct.pack("<II", len(payload), 0x4E4F534A) + payload
        + struct.pack("<II", len(binary), 0x004E4942) + binary
    )
    source.write_bytes(struct.pack("<III", 0x46546C67, 2, 12 + len(chunks)) + chunks)
    repo = tmp_path / "repo"
    intake = intake_asset(repo, manifest, source, capture=False)
    inspect_asset(repo, repo / intake["manifest_file"])
    registry = AssetRegistry(repo / "registry/assets.json")
    registry.update_status("demo-stone-marker", 1, AssetStatus.REVIEW_REQUIRED, "ready")

    assert main([
        "set-status", "--root", str(repo), "demo-stone-marker", "1", "rejected",
        "--note", "Visual review failed",
    ]) == 0
    rejected_file = repo / "archive/rejected/demo-stone-marker/r0001/marker.glb"
    assert rejected_file.is_file()
    assert registry.get_revision("demo-stone-marker", 1)["status"] == "rejected"
