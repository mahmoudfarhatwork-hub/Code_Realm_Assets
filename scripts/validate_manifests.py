"""Validate every repository manifest against both the JSON Schema and Python model."""
from __future__ import annotations

import json
from pathlib import Path
import sys

from jsonschema import Draft202012Validator

from factory.models import AssetManifest


ROOT = Path(__file__).resolve().parents[1]
SCHEMA_PATH = ROOT / "schemas/asset-manifest.schema.json"


def main() -> int:
    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    validator = Draft202012Validator(schema)
    paths = sorted((ROOT / "examples/manifests").glob("**/*.json"))
    manifests_dir = ROOT / "manifests"
    if manifests_dir.exists():
        paths += sorted(manifests_dir.glob("**/*.json"))
    if not paths:
        print("No manifests found.")
        return 0

    failures = []
    for path in paths:
        try:
            raw = json.loads(path.read_text(encoding="utf-8"))
            schema_errors = list(validator.iter_errors(raw))
            if schema_errors:
                raise ValueError("; ".join(error.message for error in schema_errors))
            manifest = AssetManifest.from_dict(raw)
            print(f"PASS {path.relative_to(ROOT).as_posix()} ({manifest.asset_id}@{manifest.revision})")
        except (OSError, ValueError, TypeError, json.JSONDecodeError) as exc:
            failures.append((path, str(exc)))
            print(f"FAIL {path.relative_to(ROOT).as_posix()}: {exc}", file=sys.stderr)

    print(f"\nValidated {len(paths)} manifest(s); failures: {len(failures)}")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
