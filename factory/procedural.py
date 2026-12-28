"""Manifest-driven CPU-only procedural asset generation through Blender."""
from __future__ import annotations

from datetime import datetime, timezone
import json
import math
import subprocess
import tempfile
from pathlib import Path
from typing import Any

from .adapters.blender import run_blender
from .manifest import load_manifest, resolve_repo_file
from .models import AssetKind, AssetManifest
from .pipeline import inspect_asset, intake_asset
from .storage import preserve_revision


CPU_MODELS: dict[AssetKind, set[str]] = {
    AssetKind.PROP: {"rock", "crate", "marker", "barrel"},
    AssetKind.VEGETATION: {"tree", "bush", "grass"},
    AssetKind.BUILDING: {"building_module"},
    AssetKind.ENVIRONMENT: {"terrain_chunk"},
}
_ALLOWED_SPEC_FIELDS = {"model", "seed", "scale", "detail"}


def validate_procedural_spec(manifest: AssetManifest) -> dict[str, Any]:
    """Validate the small, deterministic, non-AI CPU generator contract."""
    raw = manifest.metadata.get("procedural")
    if not isinstance(raw, dict):
        raise ValueError("manifest metadata.procedural must be an object")
    unknown = set(raw) - _ALLOWED_SPEC_FIELDS
    if unknown:
        raise ValueError(f"unknown procedural fields: {', '.join(sorted(unknown))}")
    model = raw.get("model")
    if not isinstance(model, str) or model not in CPU_MODELS.get(manifest.kind, set()):
        allowed = sorted(CPU_MODELS.get(manifest.kind, set()))
        raise ValueError(f"no CPU procedural model {model!r} for {manifest.kind.value}; allowed: {allowed}")
    seed = raw.get("seed", 1)
    if isinstance(seed, bool) or not isinstance(seed, int) or not 0 <= seed <= 2_147_483_647:
        raise ValueError("procedural seed must be an integer from 0 to 2147483647")
    scale = raw.get("scale", 1.0)
    if isinstance(scale, bool) or not isinstance(scale, (int, float)):
        raise ValueError("procedural scale must be a finite number between 0.1 and 20")
    if not math.isfinite(float(scale)) or not 0.1 <= float(scale) <= 20:
        raise ValueError("procedural scale must be a finite number between 0.1 and 20")
    detail = raw.get("detail", 2)
    if isinstance(detail, bool) or not isinstance(detail, int) or not 1 <= detail <= 4:
        raise ValueError("procedural detail must be an integer from 1 to 4")
    return {"model": model, "seed": seed, "scale": float(scale), "detail": detail}


def _write_failure_report(root: Path, manifest: AssetManifest, spec: dict[str, Any],
                          error: str, preserved_file: str | None = None) -> str:
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    report_path = resolve_repo_file(root, f"reports/{manifest.asset_id}-r{manifest.revision:04d}-generation-{stamp}.json")
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report = {
        "asset_id": manifest.asset_id,
        "revision": manifest.revision,
        "generator": "CRAF CPU procedural Blender",
        "spec": spec,
        "state": "failed",
        "error": error[-6000:],
        "preserved_file": preserved_file,
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    with report_path.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(report, stream, ensure_ascii=False, indent=2, sort_keys=True)
        stream.write("\n")
    return report_path.relative_to(root).as_posix()


def _preserve_failed_output(root: Path, manifest: AssetManifest, output: Path) -> str | None:
    if not output.is_file() or output.stat().st_size == 0:
        return None
    try:
        failed, _ = preserve_revision(root, output, manifest.asset_id, manifest.revision, "failed")
        return failed.relative_to(root).as_posix()
    except FileExistsError:
        return f"archive/failed/{manifest.asset_id}/r{manifest.revision:04d}/{output.name} (already exists)"


def generate_from_manifest(repo_root: str | Path, manifest_path: str | Path, *,
                           capture: bool = True, blender_executable: str | None = None,
                           registry_path: str = "registry/assets.json") -> dict[str, Any]:
    """Generate one static asset, preserve it through normal intake, and inspect it."""
    root = Path(repo_root).resolve()
    manifest_file = Path(manifest_path)
    if not manifest_file.is_absolute():
        manifest_file = resolve_repo_file(root, manifest_file.as_posix())
    manifest = load_manifest(manifest_file)
    spec = validate_procedural_spec(manifest)
    script = Path(__file__).resolve().parents[1] / "tools/blender/generate_cpu_asset.py"

    with tempfile.TemporaryDirectory(prefix="craf-cpu-generation-") as workspace:
        output = Path(workspace) / f"{manifest.asset_id}.glb"
        command_args = [
            "--model", spec["model"],
            "--seed", str(spec["seed"]),
            "--scale", str(spec["scale"]),
            "--detail", str(spec["detail"]),
            "--name", manifest.name,
            "--output", str(output),
        ]
        process_error = ""
        completed = None
        try:
            completed = run_blender(
                script, executable=blender_executable, extra_args=command_args, timeout=1800
            )
        except (OSError, subprocess.SubprocessError) as exc:
            process_error = str(exc)
        if not output.is_file() or output.stat().st_size == 0:
            report_file = _write_failure_report(
                root, manifest, spec, process_error or "Blender completed without producing a GLB."
            )
            return {
                "success": False,
                "asset_id": manifest.asset_id,
                "revision": manifest.revision,
                "spec": spec,
                "error": process_error or "Blender produced no GLB output.",
                "failure_report": report_file,
            }

        try:
            intake = intake_asset(
                root, manifest_file, output, registry_path, capture=capture,
                blender_executable=blender_executable,
            )
            inspection = inspect_asset(
                root, resolve_repo_file(root, intake["manifest_file"]), registry_path
            )
        except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as exc:
            preserved = _preserve_failed_output(root, manifest, output)
            report_file = _write_failure_report(root, manifest, spec, str(exc), preserved)
            return {
                "success": False,
                "asset_id": manifest.asset_id,
                "revision": manifest.revision,
                "spec": spec,
                "error": str(exc),
                "preserved_file": preserved,
                "failure_report": report_file,
            }

        success = not process_error and inspection["passed"]
        return {
            "success": success,
            "asset_id": manifest.asset_id,
            "revision": manifest.revision,
            "spec": spec,
            "generator_stdout": completed.stdout[-8000:] if completed else "",
            "generator_stderr": completed.stderr[-4000:] if completed else process_error[-4000:],
            "intake": intake,
            "inspection": inspection,
            "next_step": "record human review; this command never approves an asset",
        }
