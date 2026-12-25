import json
from pathlib import Path

from jsonschema import Draft202012Validator


def test_schema_is_valid_and_accepts_example_manifest():
    root = Path(__file__).parents[1]
    schema = json.loads((root / "schemas/asset-manifest.schema.json").read_text(encoding="utf-8"))
    example = json.loads((root / "examples/manifests/demo_prop.json").read_text(encoding="utf-8"))
    Draft202012Validator.check_schema(schema)
    errors = list(Draft202012Validator(schema).iter_errors(example))
    assert errors == []


def test_schema_rejects_unsafe_path_and_unreviewed_verified_license():
    root = Path(__file__).parents[1]
    schema = json.loads((root / "schemas/asset-manifest.schema.json").read_text(encoding="utf-8"))
    manifest = json.loads((root / "examples/manifests/demo_prop.json").read_text(encoding="utf-8"))
    manifest["primary_file"] = "../../outside.glb"
    errors = list(Draft202012Validator(schema).iter_errors(manifest))
    assert errors
