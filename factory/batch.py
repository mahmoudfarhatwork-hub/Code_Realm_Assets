"""Continue-on-error CPU asset batch execution with an auditable report."""
from __future__ import annotations

from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import zipfile
from typing import Any, Callable

from .archive import build_archive_snapshot
from .manifest import load_manifest, resolve_repo_file


_BATCH_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{2,79}$")


def _text_tail(value: str | bytes | None, limit: int = 8000) -> str:
    if value is None:
        return ""
    if isinstance(value, bytes):
        value = value.decode("utf-8", errors="replace")
    return value[-limit:]


def _write_json_exclusive(path: Path, document: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary_name = tempfile.mkstemp(prefix=f".{path.name}.", suffix=".tmp", dir=path.parent)
    temporary = Path(temporary_name)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as stream:
            json.dump(document, stream, ensure_ascii=False, indent=2, sort_keys=True, allow_nan=False)
            stream.write("\n")
            stream.flush()
            os.fsync(stream.fileno())
        os.link(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


def _write_json_replace(path: Path, document: dict[str, Any]) -> None:
    fd, temporary_name = tempfile.mkstemp(prefix=f".{path.name}.", suffix=".tmp", dir=path.parent)
    temporary = Path(temporary_name)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as stream:
            json.dump(document, stream, ensure_ascii=False, indent=2, sort_keys=True, allow_nan=False)
            stream.write("\n")
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


def run_cpu_batch(
    repo_root: str | Path,
    manifest_paths: list[str],
    blender_executable: str,
    *,
    batch_id: str | None = None,
    capture: bool = True,
    create_archive: bool = True,
    timeout_seconds: int = 1800,
    command_runner: Callable[..., subprocess.CompletedProcess] = subprocess.run,
) -> dict[str, Any]:
    """Run all requested manifests even when one fails; never delete prior output."""
    root = Path(repo_root).resolve(strict=True)
    if not manifest_paths:
        raise ValueError("at least one manifest path is required")
    if not isinstance(blender_executable, str) or not blender_executable.strip():
        raise ValueError("blender_executable is required")
    if isinstance(timeout_seconds, bool) or not isinstance(timeout_seconds, int) or timeout_seconds < 1:
        raise ValueError("timeout_seconds must be a positive integer")

    identifier = batch_id or datetime.now(timezone.utc).strftime("batch-%Y%m%dT%H%M%S%fZ")
    if not isinstance(identifier, str) or not _BATCH_ID.fullmatch(identifier):
        raise ValueError("batch_id must be a safe 3-80 character slug")

    results: list[dict[str, Any]] = []
    for raw_path in manifest_paths:
        result: dict[str, Any] = {
            "manifest": str(raw_path),
            "status": "failed",
            "asset_id": None,
            "revision": None,
            "model": None,
            "returncode": None,
            "stdout_tail": "",
            "stderr_tail": "",
            "error": None,
        }
        try:
            manifest_path = resolve_repo_file(root, str(raw_path))
            manifest = load_manifest(manifest_path)
            result["manifest"] = manifest_path.relative_to(root).as_posix()
            result["asset_id"] = manifest.asset_id
            result["revision"] = manifest.revision
            procedural = manifest.metadata.get("procedural", {})
            result["model"] = procedural.get("model") if isinstance(procedural, dict) else None

            command = [
                sys.executable, "-m", "factory.cli", "generate-procedural",
                result["manifest"], "--blender", blender_executable, "--root", str(root),
            ]
            if not capture:
                command.append("--no-capture")
            try:
                completed = command_runner(
                    command,
                    cwd=str(root),
                    capture_output=True,
                    text=True,
                    timeout=timeout_seconds,
                    check=False,
                )
                result["returncode"] = int(completed.returncode)
                result["stdout_tail"] = _text_tail(completed.stdout)
                result["stderr_tail"] = _text_tail(completed.stderr)
                result["status"] = "passed" if completed.returncode == 0 else "failed"
            except subprocess.TimeoutExpired as exc:
                result["stdout_tail"] = _text_tail(exc.stdout)
                result["stderr_tail"] = _text_tail(exc.stderr)
                result["error"] = f"generator timed out after {timeout_seconds} seconds"
            except (OSError, subprocess.SubprocessError) as exc:
                result["error"] = f"{type(exc).__name__}: {exc}"
        except (OSError, ValueError, TypeError, json.JSONDecodeError) as exc:
            result["error"] = f"{type(exc).__name__}: {exc}"
        results.append(result)

    passed_count = sum(item["status"] == "passed" for item in results)
    failed_count = len(results) - passed_count
    report = {
        "format": "Code Realm CPU asset batch report",
        "schema_version": 1,
        "batch_id": identifier,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "generator": "CPU-only Blender procedural pipeline",
        "capture_enabled_during_intake": capture,
        "continue_after_failure": True,
        "manifest_count": len(results),
        "passed_count": passed_count,
        "failed_count": failed_count,
        "results": results,
        "archive_snapshot_requested": bool(create_archive),
    }
    report_path = resolve_repo_file(root, f"reports/batches/{identifier}.json")
    _write_json_exclusive(report_path, report)

    archive_result = None
    archive_error = None
    if create_archive:
        try:
            archive_result = build_archive_snapshot(
                root,
                f"archive/packages/{identifier}.zip",
                metadata={
                    "batch_id": identifier,
                    "manifest_count": len(results),
                    "passed_count": passed_count,
                    "failed_count": failed_count,
                },
            )
        except (OSError, ValueError, TypeError, zipfile.BadZipFile) as exc:
            archive_error = f"{type(exc).__name__}: {exc}"
            report["archive_error"] = archive_error
            _write_json_replace(report_path, report)

    return {
        "success": failed_count == 0 and archive_error is None,
        "batch_id": identifier,
        "passed_count": passed_count,
        "failed_count": failed_count,
        "report_file": report_path.relative_to(root).as_posix(),
        "archive_snapshot": archive_result,
        "archive_error": archive_error,
        "results": results,
    }
