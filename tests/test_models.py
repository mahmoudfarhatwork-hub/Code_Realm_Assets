import json
from pathlib import Path
import pytest
from factory.manifest import load_manifest
from factory.models import AssetManifest, AssetKind, LicenseRecord, LicenseStatus


def test_example_manifest_is_valid():
    path = Path(__file__).parents[1] / "examples/manifests/demo_prop.json"
    manifest = load_manifest(path)
    assert manifest.asset_id == "demo-stone-marker"
    assert manifest.kind == AssetKind.PROP


def test_parent_directory_traversal_is_rejected():
    raw = json.loads((Path(__file__).parents[1] / "examples/manifests/demo_prop.json").read_text())
    raw["primary_file"] = "../../private/file.glb"
    with pytest.raises(ValueError):
        AssetManifest.from_dict(raw)


def test_verified_license_requires_evidence():
    lic = LicenseRecord("CC0", LicenseStatus.VERIFIED, "https://example.com", evidence="")
    with pytest.raises(ValueError):
        lic.validate()
