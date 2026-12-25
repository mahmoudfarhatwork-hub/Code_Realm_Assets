import hashlib
import json
from pathlib import Path
import zipfile

import pytest

from factory.archive import build_archive_snapshot


def test_snapshot_includes_raw_failed_rejected_manifests_reports_and_hashes(tmp_path):
    files = {
        "archive/raw/asset-a/r0001/model.glb": b"raw-model",
        "archive/failed/asset-b/r0001/broken.glb": b"failed-model",
        "archive/rejected/asset-c/r0001/rejected.glb": b"rejected-model",
        "archive/revisions/asset-a/r0002/model.glb": b"revised-model",
        "archive/captures/asset-a/r0001/front.png": b"preview",
        "manifests/asset-a/r0001.json": b'{"asset_id":"asset-a"}',
        "registry/assets.json": b'{"assets":{}}',
        "reports/batches/batch-001.json": b'{"failed_count":1}',
        "assets/props/.gitkeep": b"",
        "batches/.gitkeep": b"",
    }
    for relative, content in files.items():
        target = tmp_path / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(content)

    result = build_archive_snapshot(
        tmp_path,
        "archive/packages/batch-001.zip",
        metadata={"batch_id": "batch-001"},
    )

    assert result["file_count"] == len(files)
    assert result["includes_failed_and_rejected"] is True
    archive_path = tmp_path / result["output"]
    with zipfile.ZipFile(archive_path) as archive:
        names = set(archive.namelist())
        for relative, content in files.items():
            assert relative in names
            assert archive.read(relative) == content
        index = json.loads(archive.read("ARCHIVE-INDEX.json"))
        checksums = archive.read("SHA256SUMS.txt").decode()
    assert index["file_count"] == len(files)
    assert index["metadata"]["batch_id"] == "batch-001"
    for relative, content in files.items():
        expected = hashlib.sha256(content).hexdigest()
        assert f"{expected}  {relative}\n" in checksums


def test_snapshot_refuses_to_overwrite_an_existing_archive(tmp_path):
    (tmp_path / "reports").mkdir()
    (tmp_path / "reports" / "ready.json").write_text("{}", encoding="utf-8")
    output = tmp_path / "archive" / "packages" / "duplicate.zip"
    output.parent.mkdir(parents=True)
    output.write_bytes(b"first")
    with pytest.raises(FileExistsError):
        build_archive_snapshot(tmp_path, "archive/packages/duplicate.zip")
    assert output.read_bytes() == b"first"


def test_snapshot_rejects_symlink_sources_that_could_escape_repo(tmp_path):
    source = tmp_path / "external.bin"
    source.write_bytes(b"private")
    raw = tmp_path / "archive" / "raw"
    raw.mkdir(parents=True)
    link = raw / "escape.bin"
    try:
        link.symlink_to(source)
    except (OSError, NotImplementedError):
        pytest.skip("symlinks are not supported on this runner")
    with pytest.raises(ValueError, match="symlink"):
        build_archive_snapshot(tmp_path, "archive/packages/safe.zip")
