"""Import a reviewed allow-list of Quaternius CC0 engine GLBs as pending candidates."""
from __future__ import annotations

import hashlib
import json
import sys
import urllib.parse
import urllib.request
from pathlib import Path

from jsonschema import Draft202012Validator

from factory.asset_qa import inspect_glb_geometry
from factory.glb import inspect_glb
from factory.models import AssetManifest

ROOT = Path(__file__).resolve().parents[1]
API = "https://datasets-server.huggingface.co/rows"
DATASET_URL = "https://huggingface.co/datasets/codepawl/quaternius-glb"
CC0_URL = "https://creativecommons.org/publicdomain/zero/1.0/"
BATCH_ID = "quaternius-cc0-starter-2026-12-28"
MANIFEST_DIR = ROOT / "manifests/imported/quaternius"
REPORT_PATH = ROOT / "reports/imports/quaternius-cc0-starter.json"
MAX_BYTES = 10 * 1024 * 1024

ASSETS = (
    ("buildings/Building1_Small", "quaternius.building1-small", "building", "buildings", "building1-small.glb", "Small modular building."),
    ("buildings/Building2_Small", "quaternius.building2-small", "building", "buildings", "building2-small.glb", "Small modular building."),
    ("buildings/Building3_Small", "quaternius.building3-small", "building", "buildings", "building3-small.glb", "Small modular building."),
    ("buildings/House1", "quaternius.house1", "building", "buildings", "house1.glb", "House/building."),
    ("simplenature/Rock3", "quaternius.rock3", "environment", "environment", "rock3.glb", "Static environment rock."),
    ("ultimatecrops/PalmTree_2", "quaternius.palm-tree-2", "vegetation", "vegetation", "palm-tree-2.glb", "Outdoor vegetation."),
    ("ultimatecrops/Grass_2", "quaternius.grass-2", "vegetation", "vegetation", "grass-2.glb", "Ground vegetation."),
    ("ultimatecrops/Flower_1", "quaternius.flower-1", "vegetation", "vegetation", "flower-1.glb", "Decorative vegetation."),
    ("ultimatecrops/BushBerries_1", "quaternius.bush-berries-1", "vegetation", "vegetation", "bush-berries-1.glb", "Outdoor bush."),
    ("cyberpunkgamekit/Computer", "quaternius.computer", "prop", "props", "computer.glb", "Computer prop for coding scenes."),
    ("furniture/BookCaseBooks", "quaternius.bookcase-books", "prop", "props", "bookcase-books.glb", "Bookshelf for classroom/library scenes."),
    ("furniture/Chair", "quaternius.chair", "prop", "props", "chair.glb", "Chair for classroom/workspace scenes."),
    ("furniture/Table", "quaternius.table", "prop", "props", "table.glb", "Table for classroom/workspace scenes."),
)
EXPECTED = {a[0] for a in ASSETS}


def get_json(url: str) -> dict:
    request = urllib.request.Request(url, headers={"User-Agent": "CodeRealm-CC0-Asset-Importer/1.0"})
    with urllib.request.urlopen(request, timeout=45) as response:
        raw = response.read(8 * 1024 * 1024 + 1)
    if len(raw) > 8 * 1024 * 1024:
        raise ValueError("Catalog response exceeds 8 MiB")
    result = json.loads(raw)
    if not isinstance(result, dict):
        raise ValueError("Catalog response is not an object")
    return result


def find_rows() -> dict[str, dict]:
    found: dict[str, dict] = {}
    offset, total = 0, None
    while total is None or offset < total:
        query = urllib.parse.urlencode({
            "dataset": "codepawl/quaternius-glb", "config": "default",
            "split": "train", "offset": offset, "length": 100,
        })
        page = get_json(f"{API}?{query}")
        total = int(page.get("num_rows_total", 0))
        rows = page.get("rows")
        if not isinstance(rows, list):
            raise ValueError(f"Missing rows at catalog offset {offset}")
        for item in rows:
            row = item.get("row", {})
            if row.get("id") in EXPECTED:
                if row["id"] in found:
                    raise ValueError(f"Duplicate catalog id: {row['id']}")
                found[row["id"]] = row
        if not rows:
            break
        offset += len(rows)
    missing = sorted(EXPECTED - set(found))
    if missing:
        raise ValueError("Missing catalog models: " + ", ".join(missing))
    return found


def download(row: dict, target: Path) -> bytes:
    mesh = row.get("mesh", {})
    url = mesh.get("src")
    parsed = urllib.parse.urlsplit(url or "")
    if (
        parsed.scheme != "https"
        or parsed.netloc != "datasets-server.huggingface.co"
        or not parsed.path.startswith("/cached-assets/codepawl/quaternius-glb/")
    ):
        raise ValueError(f"Refusing untrusted model URL: {url!r}")
    expected = int(mesh.get("size_bytes") or 0)
    if expected <= 0 or expected > MAX_BYTES:
        raise ValueError(f"Unexpected model size: {expected}")
    request = urllib.request.Request(url, headers={"User-Agent": "CodeRealm-CC0-Asset-Importer/1.0"})
    with urllib.request.urlopen(request, timeout=90) as response:
        data = response.read(MAX_BYTES + 1)
    if len(data) != expected or len(data) > MAX_BYTES or data[:4] != b"glTF":
        raise ValueError(f"Invalid GLB or size mismatch for {row.get('id')}")
    target.parent.mkdir(parents=True, exist_ok=True)
    digest = hashlib.sha256(data).hexdigest()
    if target.exists() and hashlib.sha256(target.read_bytes()).hexdigest() != digest:
        raise FileExistsError(f"Refusing to overwrite changed candidate: {target}")
    if not target.exists():
        target.write_bytes(data)
    return data


def main() -> int:
    schema = json.loads((ROOT / "schemas/asset-manifest.schema.json").read_text(encoding="utf-8"))
    schema_validator = Draft202012Validator(schema)
    records = find_rows()
    imported, total_bytes = [], 0

    for catalog_id, asset_id, kind, folder, filename, intended_use in ASSETS:
        row = records[catalog_id]
        if row.get("license") != "CC0-1.0" or row.get("authors") != "Quaternius":
            raise ValueError(f"Creator/license mismatch: {catalog_id}")
        engine_file = row.get("files", {}).get("engine")
        if not isinstance(engine_file, str) or not engine_file.startswith("engine/") or not engine_file.endswith(".glb"):
            raise ValueError(f"Unexpected engine asset path: {catalog_id}")
        source_url = str(row.get("source_url") or "")
        if not source_url.startswith("https://quaternius.com/packs/"):
            raise ValueError(f"Unexpected original source URL: {catalog_id}")

        output = ROOT / "assets/candidates/quaternius" / folder / filename
        data = download(row, output)
        container = inspect_glb(output)
        geometry = inspect_glb_geometry(output)
        if not container["valid_container"] or not geometry["passed"]:
            raise ValueError(f"GLB QA failed: {catalog_id}: {geometry['errors']}")

        manifest = {
            "asset_id": asset_id,
            "name": str(row.get("title") or catalog_id),
            "kind": kind,
            "revision": 1,
            "primary_file": output.relative_to(ROOT).as_posix(),
            "source_name": f"Quaternius — {row.get('kit', 'Asset Pack')}",
            "source_url": source_url,
            "generator_name": "Quaternius original model; engine-ready GLB from CodePawl catalog",
            "generator_version": "not-published",
            "content_sha256": hashlib.sha256(data).hexdigest(),
            "tags": ["candidate", "cc0-1.0", "godot-4.8", "quaternius", kind],
            "intended_use": intended_use,
            "godot_target": "4.8",
            "metadata": {
                "batch_id": BATCH_ID,
                "catalog_id": catalog_id,
                "catalog_dataset": "codepawl/quaternius-glb",
                "catalog_url": DATASET_URL,
                "catalog_engine_file": engine_file,
                "catalog_triangle_count": int(row.get("triangles") or 0),
                "catalog_animated": bool(row.get("animated", False)),
                "catalog_rigged": bool(row.get("rigged", False)),
                "catalog_animation_clips": row.get("clips") or [],
                "file_size_bytes": len(data),
                "review_status": "pending_human_review",
                "release_status": "blocked_until_human_approval",
                "godot_import_test": "pending",
            },
            "license": {
                "name": "CC0-1.0",
                "status": "verified",
                "source_url": CC0_URL,
                "author": str(row.get("authors") or "Quaternius"),
                "evidence": (
                    f"Official Quaternius pack page marks the pack CC0 and says free for personal/"
                    f"commercial use: {source_url}. Catalog record identifies the author as "
                    f"Quaternius and the item license as CC0-1.0. CC0 deed: {CC0_URL}. "
                    f"Catalog: {DATASET_URL}. Rights checked for modification and redistribution."
                ),
                "commercial_use": True,
                "redistribution": True,
                "modifications": True,
            },
        }
        errors = list(schema_validator.iter_errors(manifest))
        if errors:
            raise ValueError(f"Manifest schema failed for {catalog_id}: " + "; ".join(e.message for e in errors))
        AssetManifest.from_dict(manifest)

        manifest_path = MANIFEST_DIR / f"{asset_id}.json"
        manifest_path.parent.mkdir(parents=True, exist_ok=True)
        text = json.dumps(manifest, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
        if manifest_path.exists() and manifest_path.read_text(encoding="utf-8") != text:
            raise FileExistsError(f"Refusing to overwrite changed manifest: {manifest_path}")
        manifest_path.write_text(text, encoding="utf-8")

        total_bytes += len(data)
        imported.append({
            "asset_id": asset_id, "catalog_id": catalog_id, "title": manifest["name"],
            "kind": kind, "path": output.relative_to(ROOT).as_posix(),
            "size_bytes": len(data), "sha256": manifest["content_sha256"],
            "triangle_count": geometry["triangle_count"], "mesh_count": geometry["mesh_count"],
            "primitive_count": geometry["primitive_count"], "source_url": source_url,
        })
        print(
            f"ASSET_IMPORTED | {asset_id} | bytes={len(data)} | "
            f"triangles={geometry['triangle_count']} | sha256={manifest['content_sha256']}"
        )

    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    report = {
        "batch_id": BATCH_ID,
        "status": "imported_pending_godot_and_human_review",
        "dataset": DATASET_URL,
        "license": "CC0-1.0",
        "target_engine": "Godot 4.8",
        "asset_count": len(imported),
        "total_bytes": total_bytes,
        "assets": imported,
        "note": "Candidates are not release-approved; engine and human visual/gameplay reviews are separate.",
    }
    REPORT_PATH.write_text(json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"QUATERNIUS_IMPORT_COMPLETE | assets={len(imported)} | total_bytes={total_bytes}")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:
        print(f"QUATERNIUS_IMPORT_FAILED: {exc}", file=sys.stderr)
        raise
