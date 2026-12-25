from pathlib import Path
import pytest
from factory.manifest import load_manifest
from factory.models import AssetStatus
from factory.registry import AssetRegistry


def _manifest():
    return load_manifest(Path(__file__).parents[1] / "examples/manifests/demo_prop.json")


def test_registry_adds_revision_and_updates_status(tmp_path):
    registry = AssetRegistry(tmp_path / "assets.json")
    registry.add_revision(_manifest())
    registry.update_status("demo-stone-marker", 1, AssetStatus.PASSED, "initial structural checks")
    entry = registry.list_assets()["demo-stone-marker"][0]
    assert entry["status"] == "passed"
    assert entry["history"][0]["note"] == "revision registered"
    assert entry["history"][1]["note"] == "initial structural checks"


def test_registry_rejects_duplicate_revision(tmp_path):
    registry = AssetRegistry(tmp_path / "assets.json")
    registry.add_revision(_manifest())
    with pytest.raises(ValueError):
        registry.add_revision(_manifest())


def test_approved_revision_is_immutable(tmp_path):
    registry = AssetRegistry(tmp_path / "assets.json")
    registry.add_revision(_manifest())
    registry.update_status("demo-stone-marker", 1, AssetStatus.PASSED)
    registry.update_status("demo-stone-marker", 1, AssetStatus.REVIEW_REQUIRED)
    registry.update_status("demo-stone-marker", 1, AssetStatus.APPROVED, "human visual review passed")
    with pytest.raises(ValueError):
        registry.update_status("demo-stone-marker", 1, AssetStatus.FAILED)
