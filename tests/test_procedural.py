from dataclasses import replace
from pathlib import Path

import pytest

from factory.manifest import load_manifest
from factory.models import AssetKind
from factory.procedural import validate_procedural_spec


def _manifest(metadata, kind=None):
    path = Path(__file__).parents[1] / "examples/manifests/demo_prop.json"
    base = load_manifest(path)
    return replace(base, metadata=metadata, kind=kind or base.kind)


def test_cpu_procedural_prop_spec_is_validated():
    manifest = _manifest({"procedural": {"model": "rock", "seed": 42, "scale": 1.5, "detail": 3}})
    assert validate_procedural_spec(manifest) == {
        "model": "rock", "seed": 42, "scale": 1.5, "detail": 3,
    }


@pytest.mark.parametrize("spec", [
    {"model": "tree"},
    {"model": "rock", "seed": True},
    {"model": "rock", "seed": -1},
    {"model": "rock", "scale": float("nan")},
    {"model": "rock", "scale": 0.01},
    {"model": "rock", "detail": 5},
    {"model": "rock", "unexpected": True},
])
def test_invalid_cpu_procedural_spec_is_rejected(spec):
    with pytest.raises(ValueError):
        validate_procedural_spec(_manifest({"procedural": spec}))


def test_model_must_match_asset_category():
    manifest = _manifest({"procedural": {"model": "tree"}}, AssetKind.PROP)
    with pytest.raises(ValueError, match="no CPU procedural model"):
        validate_procedural_spec(manifest)


def test_cpu_generator_supports_static_categories_only():
    manifest = _manifest({"procedural": {"model": "tree"}}, AssetKind.CHARACTER)
    with pytest.raises(ValueError, match="no CPU procedural model"):
        validate_procedural_spec(manifest)


def test_all_cpu_demo_manifests_match_supported_model_contract():
    root = Path(__file__).parents[1]
    paths = sorted((root / "examples/manifests").glob("cpu_*.json"))
    assert len(paths) == 7
    for path in paths:
        manifest = load_manifest(path)
        spec = validate_procedural_spec(manifest)
        assert spec["model"]
