import json
from pathlib import Path

import pytest

from factory.manifest import resolve_repo_file
from factory.models import AssetManifest, LicenseRecord, LicenseStatus
from factory.storage import preserve_revision


def _raw_manifest():
    path = Path(__file__).parents[1] / "examples/manifests/demo_prop.json"
    return json.loads(path.read_text(encoding="utf-8"))


def test_manifest_rejects_backslash_and_drive_paths():
    for unsafe in (r"archive\\..\\secret.glb", "C:/temp/asset.glb", "/tmp/asset.glb"):
        raw = _raw_manifest()
        raw["primary_file"] = unsafe
        with pytest.raises(ValueError):
            AssetManifest.from_dict(raw)


def test_manifest_rejects_unknown_fields():
    raw = _raw_manifest()
    raw["admin_override"] = True
    with pytest.raises(ValueError, match="unknown manifest fields"):
        AssetManifest.from_dict(raw)


def test_verified_license_requires_all_intended_rights():
    record = LicenseRecord(
        name="Sample permissive license", status=LicenseStatus.VERIFIED,
        source_url="https://example.org/license", author="Creator", evidence="Reviewed text",
        commercial_use=True, redistribution=False, modifications=True,
    )
    with pytest.raises(ValueError, match="redistribution"):
        record.validate()


def test_release_ready_manifest_requires_hash():
    from factory.manifest import load_manifest
    manifest = load_manifest(Path(__file__).parents[1] / "examples/manifests/demo_prop.json")
    with pytest.raises(ValueError, match="content_sha256"):
        manifest.validate(release_ready=True)


def test_repository_resolver_blocks_symlink_escape(tmp_path):
    root = tmp_path / "repo"
    root.mkdir()
    outside = tmp_path / "outside"
    outside.mkdir()
    (root / "external").symlink_to(outside, target_is_directory=True)
    with pytest.raises(ValueError, match="escapes"):
        resolve_repo_file(root, "external/secret.txt")


def test_storage_rejects_asset_id_path_traversal(tmp_path):
    src = tmp_path / "source.glb"
    src.write_bytes(b"x")
    with pytest.raises(ValueError, match="asset_id"):
        preserve_revision(tmp_path / "repo", src, "../../escape", 1)
