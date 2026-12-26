"""Local asset intake and inspection pipeline; generation remains adapter-driven."""
from __future__ import annotations

from dataclasses import replace
from datetime import datetime, timezone
import json
from pathlib import Path
from typing import Any

from .asset_qa import inspect_glb_geometry
from .capture import capture_asset
from .glb import inspect_glb
from .hashing import sha256_file
from .manifest import load_manifest, resolve_repo_file
from .models import AssetKind, AssetStatus, LicenseStatus
from .registry import AssetRegistry
from .storage import preserve_revision


_RUNTIME_EXTENSIONS = {
    AssetKind.CHARACTER: {".glb"},
    AssetKind.CREATURE: {".glb"},
    AssetKind.ENVIRONMENT: {".glb"},
    AssetKind.BUILDING: {".glb"},
    AssetKind.VEGETATION: {".glb"},
    AssetKind.PROP: {".glb"},
    AssetKind.MATERIAL: {".png", ".jpg", ".jpeg", ".webp", ".tres", ".material"},
    AssetKind.ANIMATION: {".glb"},
    AssetKind.VFX: {".glb", ".tscn", ".tres"},
    AssetKind.AUDIO: {".wav", ".ogg", ".mp3"},
}


def _atomic_json(path: Path, data: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        raise FileExistsError(path)
    temp = path.with_suffix(path.suffix + ".tmp")
    with temp.open("w", encoding="utf-8", newline="\n") as stream:
        json.dump(data, stream, ensure_ascii=False, indent=2, sort_keys=True, allow_nan=False)
        stream.write("\n")
        stream.flush()
    temp.replace(path)


def _report_path(root: Path, asset_id: str, revision: int, suffix: str) -> Path:
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    return resolve_repo_file(root, f"reports/{asset_id}-r{revision:04d}-{suffix}-{stamp}.json")


def intake_asset(repo_root: str | Path, manifest_path: str | Path, source_file: str | Path,
                 registry_path: str | Path = "registry/assets.json", *, capture: bool = True,
                 blender_executable: str | None = None) -> dict[str, Any]:
    """Preserve incoming bytes in raw archive, capture evidence, hash, and register the revision."""
    root = Path(repo_root).resolve()
    manifest = load_manifest(manifest_path)
    source = Path(source_file).resolve(strict=True)
    if not source.is_file():
        raise FileNotFoundError(source)
    expected_hash = manifest.content_sha256
    archived_file, actual_hash = preserve_revision(root, source, manifest.asset_id, manifest.revision, "raw")
    mismatch = bool(expected_hash and expected_hash != actual_hash)
    relative_file = archived_file.relative_to(root).as_posix()
    metadata = dict(manifest.metadata)
    if mismatch:
        metadata["declared_content_sha256_mismatch"] = expected_hash
    archived_manifest = replace(
        manifest, primary_file=relative_file, content_sha256=actual_hash, metadata=metadata
    )
    archived_manifest.validate(release_ready=True)
    manifest_file = resolve_repo_file(
        root, f"manifests/{manifest.asset_id}/r{manifest.revision:04d}.json"
    )
    _atomic_json(manifest_file, archived_manifest.to_dict())

    if capture:
        try:
            capture_report = capture_asset(
                root, archived_file, manifest.asset_id, manifest.revision,
                manifest.kind, blender_executable=blender_executable,
            )
        except (OSError, RuntimeError, ValueError) as exc:
            # Evidence capture is best-effort: it must never prevent raw preservation/registration.
            capture_report = {
                "state": "capture_failed",
                "detail": f"Capture could not start; source remains preserved: {exc}",
            }
    else:
        capture_report = {"state": "skipped", "detail": "Capture disabled by caller."}

    registry = AssetRegistry(resolve_repo_file(root, str(registry_path)))
    registry.add_revision(archived_manifest)
    if mismatch:
        registry.update_status(
            manifest.asset_id, manifest.revision, AssetStatus.FAILED,
            "Incoming file SHA-256 did not match the hash declared in the source manifest.",
        )
        failed_file, _ = preserve_revision(root, source, manifest.asset_id, manifest.revision, "failed")
    else:
        failed_file = None

    report = {
        "asset_id": manifest.asset_id,
        "revision": manifest.revision,
        "status": AssetStatus.FAILED.value if mismatch else AssetStatus.GENERATED.value,
        "raw_file": relative_file,
        "manifest_file": manifest_file.relative_to(root).as_posix(),
        "sha256": actual_hash,
        "declared_hash_match": not mismatch,
        "failed_archive_file": failed_file.relative_to(root).as_posix() if failed_file else None,
        "capture": capture_report,
        "registered": True,
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    report_file = _report_path(root, manifest.asset_id, manifest.revision, "intake")
    _atomic_json(report_file, report)
    report["report_file"] = report_file.relative_to(root).as_posix()
    return report


def inspect_asset(repo_root: str | Path, manifest_path: str | Path,
                  registry_path: str | Path = "registry/assets.json") -> dict[str, Any]:
    """Run mandatory intake checks and update only the automated inspection state."""
    root = Path(repo_root).resolve()
    manifest = load_manifest(manifest_path)
    gates: list[dict[str, Any]] = []
    file_path: Path | None = None
    actual_hash = ""
    glb_report: dict[str, Any] | None = None
    glb_geometry_report: dict[str, Any] | None = None

    try:
        manifest.validate(release_ready=True)
        gates.append({"name": "manifest_valid", "passed": True, "mandatory": True, "detail": "schema and identity valid"})
    except (ValueError, TypeError) as exc:
        gates.append({"name": "manifest_valid", "passed": False, "mandatory": True, "detail": str(exc)})

    try:
        file_path = resolve_repo_file(root, manifest.primary_file)
        if not file_path.is_file():
            raise FileNotFoundError(file_path)
        if file_path.stat().st_size == 0:
            raise ValueError("primary file is empty")
        actual_hash = sha256_file(file_path)
        gates.append({"name": "file_exists_and_readable", "passed": True, "mandatory": True,
                      "detail": f"{file_path.stat().st_size} bytes"})
    except (OSError, ValueError) as exc:
        gates.append({"name": "file_exists_and_readable", "passed": False, "mandatory": True, "detail": str(exc)})

    hash_ok = bool(manifest.content_sha256 and actual_hash == manifest.content_sha256)
    gates.append({"name": "sha256_integrity", "passed": hash_ok, "mandatory": True,
                  "detail": "hash matches manifest" if hash_ok else "missing file hash or SHA-256 mismatch"})

    suffix = file_path.suffix.lower() if file_path else Path(manifest.primary_file).suffix.lower()
    supported = suffix in _RUNTIME_EXTENSIONS.get(manifest.kind, set())
    gates.append({"name": "runtime_format_supported", "passed": supported, "mandatory": True,
                  "detail": f"{suffix or 'no extension'} for {manifest.kind.value}"})
    if suffix == ".glb" and file_path and file_path.is_file():
        try:
            glb_report = inspect_glb(file_path)
            gates.append({"name": "glb_container_valid", "passed": True, "mandatory": True,
                          "detail": "GLB v2 container and JSON chunk valid"})
            glb_geometry_report = inspect_glb_geometry(file_path)
            gates.append({
                "name": "glb_geometry_valid",
                "passed": bool(glb_geometry_report["passed"]),
                "mandatory": True,
                "detail": (
                    f"{glb_geometry_report['mesh_count']} meshes, "
                    f"{glb_geometry_report['vertex_count']} vertices, "
                    f"{glb_geometry_report['triangle_count']} triangles"
                ) if glb_geometry_report["passed"] else "; ".join(glb_geometry_report["errors"][:5]),
            })
        except (OSError, ValueError, TypeError) as exc:
            gates.append({"name": "glb_container_valid", "passed": False, "mandatory": True, "detail": str(exc)})

    license_ok = manifest.license.status in {LicenseStatus.VERIFIED, LicenseStatus.ORIGINAL}
    gates.append({"name": "license_eligible", "passed": license_ok, "mandatory": True,
                  "detail": f"license status: {manifest.license.status.value}"})

    failed = [gate["name"] for gate in gates if gate["mandatory"] and not gate["passed"]]
    passed = not failed
    next_status = AssetStatus.PASSED if passed else AssetStatus.FAILED
    registry = AssetRegistry(resolve_repo_file(root, str(registry_path)))
    registry_updated = False
    current_status = None
    try:
        entry = registry.get_revision(manifest.asset_id, manifest.revision)
        current_status = AssetStatus(entry["status"])
        if current_status in {AssetStatus.GENERATED, AssetStatus.REVISED}:
            registry.update_status(manifest.asset_id, manifest.revision, next_status,
                                   "Automated inspection passed." if passed else "Automated inspection failed: " + ", ".join(failed))
            registry_updated = True
        elif current_status != next_status:
            gates.append({"name": "registry_state", "passed": False, "mandatory": True,
                          "detail": f"cannot set {current_status.value} revision to {next_status.value}; create a new revision"})
            failed.append("registry_state")
            passed = False
            next_status = AssetStatus.FAILED
    except KeyError:
        gates.append({"name": "registry_record", "passed": False, "mandatory": True,
                      "detail": "revision is not registered; run intake first"})
        failed.append("registry_record")
        passed = False
        next_status = AssetStatus.FAILED

    failed_archive = None
    if not passed and file_path and file_path.is_file():
        try:
            target, _ = preserve_revision(root, file_path, manifest.asset_id, manifest.revision, "failed")
            failed_archive = target.relative_to(root).as_posix()
        except FileExistsError:
            failed_archive = f"archive/failed/{manifest.asset_id}/r{manifest.revision:04d}/{file_path.name} (already preserved)"

    report = {
        "asset_id": manifest.asset_id,
        "revision": manifest.revision,
        "status": next_status.value,
        "passed": passed,
        "failed_gates": failed,
        "gates": gates,
        "sha256": actual_hash or None,
        "glb": glb_report,
        "glb_geometry": glb_geometry_report,
        "registry_updated": registry_updated,
        "previous_registry_status": current_status.value if current_status else None,
        "failed_archive_file": failed_archive,
        "inspected_at": datetime.now(timezone.utc).isoformat(),
    }
    report_file = _report_path(root, manifest.asset_id, manifest.revision, "inspection")
    _atomic_json(report_file, report)
    report["report_file"] = report_file.relative_to(root).as_posix()
    return report
