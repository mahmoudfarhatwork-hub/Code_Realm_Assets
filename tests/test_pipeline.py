import json
from pathlib import Path
import struct
import zipfile

from factory.glb import GLB_MAGIC, JSON_CHUNK
from factory.models import AssetStatus
from factory.pipeline import intake_asset, inspect_asset
from factory.registry import AssetRegistry
from factory.release import build_approved_package


def _write_glb(path: Path):
    document = json.dumps({"asset": {"version": "2.0"}, "scenes": [{}], "nodes": []}).encode()
    document += b" " * ((4 - len(document) % 4) % 4)
    total = 12 + 8 + len(document)
    path.write_bytes(struct.pack("<III", GLB_MAGIC, 2, total) +
                     struct.pack("<II", len(document), JSON_CHUNK) + document)


def _manifest_path():
    return Path(__file__).parents[1] / "examples/manifests/demo_prop.json"


def test_intake_inspection_and_approved_export(tmp_path):
    source = tmp_path / "stone-marker.glb"
    _write_glb(source)
    repo = tmp_path / "repo"
    intake = intake_asset(repo, _manifest_path(), source)
    assert intake["declared_hash_match"] is True
    assert intake["status"] == "generated"
    assert intake["capture"]["state"] in {"pending", "captured", "capture_failed"}
    assert (repo / intake["capture"]["status_file"]).is_file()

    manifest_file = repo / intake["manifest_file"]
    inspected = inspect_asset(repo, manifest_file)
    assert inspected["passed"] is True
    assert inspected["status"] == "passed"

    registry = AssetRegistry(repo / "registry/assets.json")
    registry.update_status("demo-stone-marker", 1, AssetStatus.REVIEW_REQUIRED, "ready for human review")
    registry.update_status("demo-stone-marker", 1, AssetStatus.APPROVED, "visual review passed")

    package = build_approved_package(repo, "batches/approved-demo.zip")
    assert package["asset_count"] == 1
    with zipfile.ZipFile(repo / "batches/approved-demo.zip") as archive:
        names = set(archive.namelist())
    assert "release-index.json" in names
    assert "SHA256SUMS.txt" in names
    assert any(name.endswith("stone-marker.glb") for name in names)


def test_intake_records_hash_mismatch_as_failed(tmp_path):
    source = tmp_path / "changed.glb"
    _write_glb(source)
    raw = json.loads(_manifest_path().read_text(encoding="utf-8"))
    raw["content_sha256"] = "0" * 64
    manifest = tmp_path / "input-manifest.json"
    manifest.write_text(json.dumps(raw), encoding="utf-8")
    repo = tmp_path / "repo"
    result = intake_asset(repo, manifest, source)
    assert result["status"] == "failed"
    assert result["failed_archive_file"] is not None
    entry = AssetRegistry(repo / "registry/assets.json").get_revision("demo-stone-marker", 1)
    assert entry["status"] == "failed"


def test_failed_or_unreviewed_revisions_are_not_exported(tmp_path):
    source = tmp_path / "stone-marker.glb"
    _write_glb(source)
    repo = tmp_path / "repo"
    intake = intake_asset(repo, _manifest_path(), source)
    inspect_asset(repo, repo / intake["manifest_file"])
    try:
        build_approved_package(repo, "batches/not-approved.zip")
    except ValueError as exc:
        assert "no latest approved" in str(exc)
    else:
        raise AssertionError("unapproved asset was packaged")


def test_capture_failure_does_not_block_intake(tmp_path, monkeypatch):
    import factory.pipeline as pipeline

    def broken_capture(*args, **kwargs):
        raise OSError("simulated capture worker failure")

    monkeypatch.setattr(pipeline, "capture_asset", broken_capture)
    source = tmp_path / "stone-marker.glb"
    _write_glb(source)
    repo = tmp_path / "repo"
    result = pipeline.intake_asset(repo, _manifest_path(), source)

    assert result["registered"] is True
    assert result["status"] == "generated"
    assert result["capture"]["state"] == "capture_failed"
    assert (repo / result["raw_file"]).is_file()
    assert AssetRegistry(repo / "registry/assets.json").get_revision(
        "demo-stone-marker", 1
    )["status"] == "generated"
