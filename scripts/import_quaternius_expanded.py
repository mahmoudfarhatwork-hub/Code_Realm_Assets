"""Import a pinned allow-list of safe static Quaternius CC0 GLBs as review-only candidates.

Only verified static environment/building/vegetation/furnishing/transport/food assets
are selected. Animated and combat/hazard-themed catalog entries are excluded.
Downloaded GLB files are treated as data and are never executed.
"""
from __future__ import annotations

import hashlib
import json
import re
import sys
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator

from factory.asset_qa import inspect_glb_geometry
from factory.glb import inspect_glb
from factory.models import AssetManifest

ROOT = Path(__file__).resolve().parents[1]
HF_DATASET = "codepawl/quaternius-glb"
HF_API = f"https://huggingface.co/api/datasets/{HF_DATASET}"
ROWS_API = "https://datasets-server.huggingface.co/rows"
DATASET_SHA = "4f4ad38960aafc5918fd039e32b081953d956dcd"
DATASET_URL = "https://huggingface.co/datasets/codepawl/quaternius-glb"
CC0_URL = "https://creativecommons.org/publicdomain/zero/1.0/"
BATCH_ID = "quaternius-safe-static-expanded-2026-12-28"
CANDIDATE_ROOT = ROOT / "assets/candidates/quaternius/expanded"
MANIFEST_ROOT = ROOT / "manifests/imported/quaternius/expanded"
REPORT_PATH = ROOT / "reports/imports/quaternius-safe-static-expanded.json"
MAX_ASSET_BYTES = 10 * 1024 * 1024
MAX_BATCH_BYTES = 100 * 1024 * 1024
PAGE_SIZE = 100
EXPECTED_ROW_COUNT = 797

ALLOWED_PACKS = {
    "buildings", "cars", "farmbuildings", "furniture", "junkfood",
    "modularstreets", "modulartrain", "publictransport", "ships",
    "simplenature", "spaceships", "ultimatecrops",
}
EXCLUDED_CATALOG_IDS = {
    "buildings/Building1_Small", "buildings/Building2_Small",
    "buildings/Building3_Small", "buildings/House1",
    "simplenature/Rock3",
    "ultimatecrops/PalmTree_2", "ultimatecrops/Grass_2",
    "ultimatecrops/Flower_1", "ultimatecrops/BushBerries_1",
    "furniture/BookCaseBooks", "furniture/Chair", "furniture/Table",
}
EXCLUDED_TERMS = re.compile(
    r"(weapon|gun|rifle|shotgun|pistol|sword|dagger|knife|axe|bow|arrow|bomb|"
    r"grenade|missile|turret|cannon|bullet|ammo|shield|armor|zombie|monster|"
    r"enemy|dinosaur|tank|battle|combat|attack|death|hit|punch|bite|slash|"
    r"kill|warrior|fighter|guard|soldier|police|cop|sniper|spike|trap|hazard)",
    re.IGNORECASE,
)


def get_json(url: str, max_bytes: int = 16 * 1024 * 1024) -> dict[str, Any]:
    request = urllib.request.Request(
        url,
        headers={"User-Agent": "CodeRealm-Quaternius-CC0-Importer/2.0", "Accept": "application/json"},
    )
    with urllib.request.urlopen(request, timeout=60) as response:
        raw = response.read(max_bytes + 1)
    if len(raw) > max_bytes:
        raise ValueError(f"JSON response exceeded {max_bytes} bytes")
    value = json.loads(raw)
    if not isinstance(value, dict):
        raise ValueError("Expected a JSON object")
    return value


def verify_dataset_revision() -> dict[str, Any]:
    info = get_json(HF_API)
    if info.get("sha") != DATASET_SHA:
        raise ValueError(
            "Quaternius catalog revision changed; refusing an unpinned import. "
            f"Expected {DATASET_SHA}, received {info.get('sha')!r}"
        )
    return {"sha": info["sha"], "last_modified": info.get("lastModified")}


def get_catalog_rows() -> dict[str, dict[str, Any]]:
    found: dict[str, dict[str, Any]] = {}
    offset = 0
    total: int | None = None
    while total is None or offset < total:
        query = urllib.parse.urlencode({
            "dataset": HF_DATASET, "config": "default", "split": "train",
            "offset": offset, "length": PAGE_SIZE,
        })
        page = get_json(f"{ROWS_API}?{query}")
        page_total = int(page.get("num_rows_total", 0))
        if total is None:
            total = page_total
        elif total != page_total:
            raise ValueError("Catalog row count changed during pagination")
        if total != EXPECTED_ROW_COUNT:
            raise ValueError(f"Expected {EXPECTED_ROW_COUNT} catalog rows, received {total}")
        rows = page.get("rows")
        if not isinstance(rows, list):
            raise ValueError(f"Catalog page at offset {offset} has no rows array")
        for wrapper in rows:
            row = wrapper.get("row", {})
            catalog_id = row.get("id")
            if isinstance(catalog_id, str):
                if catalog_id in found:
                    raise ValueError(f"Duplicate catalog identifier: {catalog_id}")
                found[catalog_id] = row
        if not rows:
            break
        offset += len(rows)
    if len(found) != EXPECTED_ROW_COUNT:
        raise ValueError(f"Catalog pagination incomplete: got {len(found)} rows")
    return found


def slugify(value: str) -> str:
    value = re.sub(r"[^a-z0-9]+", "-", value.lower().strip())
    value = re.sub(r"-{2,}", "-", value).strip("-")
    if not value:
        raise ValueError("Cannot create a safe identifier from catalog name")
    return value


def kind_for(slug: str) -> str:
    if slug in {"buildings", "farmbuildings"}:
        return "building"
    if slug == "simplenature":
        return "environment"
    if slug == "ultimatecrops":
        return "vegetation"
    if slug in {"modularstreets", "modulartrain"}:
        return "environment"
    if slug in {"cars", "publictransport", "ships", "spaceships", "furniture", "junkfood"}:
        return "prop"
    raise ValueError(f"Unmapped allow-listed pack: {slug}")


def is_eligible(row: dict[str, Any]) -> bool:
    catalog_id = row.get("id")
    slug = row.get("kit_slug")
    if not isinstance(catalog_id, str) or not isinstance(slug, str):
        return False
    if slug not in ALLOWED_PACKS or catalog_id in EXCLUDED_CATALOG_IDS:
        return False
    if row.get("authors") != "Quaternius" or row.get("license") != "CC0-1.0":
        return False
    if row.get("animated") is True or row.get("rigged") is True or row.get("clips"):
        return False
    label = f"{catalog_id} {row.get('title', '')} {row.get('kit', '')}"
    if EXCLUDED_TERMS.search(label):
        return False
    engine_file = row.get("files", {}).get("engine")
    if not isinstance(engine_file, str) or not engine_file.startswith("engine/") or not engine_file.endswith(".glb"):
        return False
    source_url = row.get("source_url")
    if not isinstance(source_url, str) or not source_url.startswith("https://quaternius.com/packs/"):
        return False
    mesh_url = row.get("mesh", {}).get("src")
    if not isinstance(mesh_url, str):
        return False
    parsed = urllib.parse.urlsplit(mesh_url)
    return (
        parsed.scheme == "https"
        and parsed.netloc == "datasets-server.huggingface.co"
        and parsed.path.startswith(f"/cached-assets/{HF_DATASET}/")
    )


def download_model(row: dict[str, Any], destination: Path) -> bytes:
    mesh = row.get("mesh", {})
    expected_size = int(mesh.get("size_bytes") or 0)
    if expected_size <= 0 or expected_size > MAX_ASSET_BYTES:
        raise ValueError(f"Unexpected model size for {row.get('id')}: {expected_size}")
    request = urllib.request.Request(
        mesh["src"], headers={"User-Agent": "CodeRealm-Quaternius-CC0-Importer/2.0"}
    )
    with urllib.request.urlopen(request, timeout=90) as response:
        data = response.read(MAX_ASSET_BYTES + 1)
    if len(data) > MAX_ASSET_BYTES or len(data) != expected_size:
        raise ValueError(f"Downloaded size mismatch for {row.get('id')}")
    if len(data) < 20 or data[:4] != b"glTF":
        raise ValueError(f"Not a binary GLB: {row.get('id')}")
    destination.parent.mkdir(parents=True, exist_ok=True)
    digest = hashlib.sha256(data).hexdigest()
    if destination.exists():
        if hashlib.sha256(destination.read_bytes()).hexdigest() != digest:
            raise FileExistsError(f"Refusing to overwrite a different model: {destination}")
    else:
        destination.write_bytes(data)
    return data


def build_manifest(
    row: dict[str, Any], catalog_id: str, kind: str, asset_id: str,
    target: Path, data: bytes,
) -> dict[str, Any]:
    slug = str(row["kit_slug"])
    source_url = str(row["source_url"])
    return {
        "asset_id": asset_id,
        "name": str(row.get("title") or catalog_id),
        "kind": kind,
        "revision": 1,
        "primary_file": target.relative_to(ROOT).as_posix(),
        "source_name": f"Quaternius — {row.get('kit', slug)}",
        "source_url": source_url,
        "generator_name": "Quaternius original model; engine-ready GLB from CodePawl catalog",
        "generator_version": DATASET_SHA,
        "content_sha256": hashlib.sha256(data).hexdigest(),
        "tags": ["candidate", "cc0-1.0", "godot-4.8", "quaternius", "expanded", slug, kind],
        "intended_use": f"Static {kind} candidate for Code Realm scenery and educational environments.",
        "godot_target": "4.8",
        "metadata": {
            "batch_id": BATCH_ID,
            "catalog_id": catalog_id,
            "catalog_pack": row.get("kit", ""),
            "catalog_slug": slug,
            "catalog_dataset": HF_DATASET,
            "catalog_dataset_revision": DATASET_SHA,
            "catalog_url": DATASET_URL,
            "catalog_engine_file": row["files"]["engine"],
            "catalog_triangle_count": int(row.get("triangles") or 0),
            "catalog_animated": False,
            "catalog_rigged": False,
            "file_size_bytes": len(data),
            "review_status": "pending_human_review",
            "release_status": "blocked_until_human_approval",
            "godot_import_test": "pending",
        },
        "license": {
            "name": "CC0-1.0",
            "status": "verified",
            "source_url": CC0_URL,
            "author": "Quaternius",
            "evidence": (
                f"Quaternius source pack: {source_url}. Pinned catalog revision {DATASET_SHA} "
                f"identifies this item as authored by Quaternius and licensed CC0-1.0. "
                f"CC0 deed: {CC0_URL}. The catalog row's license field was checked individually."
            ),
            "commercial_use": True,
            "redistribution": True,
            "modifications": True,
        },
    }


def main() -> int:
    dataset_info = verify_dataset_revision()
    catalog = get_catalog_rows()
    eligible = sorted(
        (row for row in catalog.values() if is_eligible(row)),
        key=lambda row: row["id"],
    )
    if not eligible:
        raise ValueError("No eligible static CC0 models found")

    imported: list[dict[str, Any]] = []
    total_bytes = 0
    seen_asset_ids: set[str] = set()
    skipped_existing: list[str] = []
    pack_counts: dict[str, int] = {}
    schema = json.loads((ROOT / "schemas/asset-manifest.schema.json").read_text(encoding="utf-8"))
    validator = Draft202012Validator(schema)

    for row in eligible:
        catalog_id = row["id"]
        slug, model_name = catalog_id.split("/", 1)
        asset_id = "quaternius." + slugify(slug) + "." + slugify(model_name)
        if asset_id in seen_asset_ids:
            raise ValueError(f"Asset ID collision: {asset_id}")
        seen_asset_ids.add(asset_id)
        kind = kind_for(slug)
        filename = slugify(model_name) + ".glb"
        target = CANDIDATE_ROOT / slug / filename
        manifest_path = MANIFEST_ROOT / f"{asset_id}.json"
        if target.exists() and manifest_path.exists():
            skipped_existing.append(catalog_id)
            continue

        data = download_model(row, target)
        if total_bytes + len(data) > MAX_BATCH_BYTES:
            raise ValueError(f"Expanded batch exceeds {MAX_BATCH_BYTES} byte safety cap")
        total_bytes += len(data)

        container = inspect_glb(target)
        geometry = inspect_glb_geometry(target)
        if not container["valid_container"] or not geometry["passed"]:
            raise ValueError(f"GLB structural QA failed for {catalog_id}: {geometry['errors']}")

        manifest = build_manifest(row, catalog_id, kind, asset_id, target, data)
        errors = list(validator.iter_errors(manifest))
        if errors:
            raise ValueError(
                f"Manifest schema failed for {catalog_id}: "
                + "; ".join(error.message for error in errors)
            )
        AssetManifest.from_dict(manifest)
        manifest_path.parent.mkdir(parents=True, exist_ok=True)
        serialized = json.dumps(manifest, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
        if manifest_path.exists() and manifest_path.read_text(encoding="utf-8") != serialized:
            raise FileExistsError(f"Refusing to overwrite a different manifest: {manifest_path}")
        manifest_path.write_text(serialized, encoding="utf-8")

        imported.append({
            "asset_id": asset_id,
            "catalog_id": catalog_id,
            "title": manifest["name"],
            "kind": kind,
            "pack": row.get("kit", ""),
            "pack_slug": slug,
            "path": target.relative_to(ROOT).as_posix(),
            "size_bytes": len(data),
            "sha256": manifest["content_sha256"],
            "triangle_count": geometry["triangle_count"],
            "mesh_count": geometry["mesh_count"],
            "primitive_count": geometry["primitive_count"],
            "source_url": manifest["source_url"],
            "manifest_path": manifest_path.relative_to(ROOT).as_posix(),
        })
        pack_counts[slug] = pack_counts.get(slug, 0) + 1
        print(
            f"EXPANDED_ASSET_IMPORTED | {asset_id} | bytes={len(data)} | "
            f"triangles={geometry['triangle_count']} | sha256={manifest['content_sha256']}"
        )

    if not imported and not skipped_existing:
        raise ValueError("No models were imported or already present")

    report = {
        "batch_id": BATCH_ID,
        "status": "imported_pending_godot_and_visual_review",
        "source": DATASET_URL,
        "dataset_revision": dataset_info,
        "license": "CC0-1.0",
        "target_engine": "Godot 4.8",
        "selection_policy": {
            "allow_list_packs": sorted(ALLOWED_PACKS),
            "static_only": True,
            "exclude_non_cc0": True,
            "exclude_combat_and_hazard_terms": True,
            "exclude_already_imported_models": True,
        },
        "eligible_catalog_count": len(eligible),
        "asset_count_new": len(imported),
        "asset_count_already_present": len(skipped_existing),
        "pack_counts_new": dict(sorted(pack_counts.items())),
        "total_bytes_new": total_bytes,
        "assets": imported,
        "skipped_existing": sorted(skipped_existing),
        "note": "Candidates are not release-approved; visual/gameplay review is still required.",
    }
    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    REPORT_PATH.write_text(
        json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    print(
        f"QUATERNIUS_EXPANDED_COMPLETE | imported={len(imported)} | "
        f"skipped_existing={len(skipped_existing)} | bytes={total_bytes}"
    )
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:
        print(f"QUATERNIUS_EXPANDED_FAILED: {exc}", file=sys.stderr)
        raise
