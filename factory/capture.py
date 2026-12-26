"""Best-effort visual evidence capture without modifying the source asset."""
from __future__ import annotations

from datetime import datetime, timezone
import json
from pathlib import Path
import shutil
import subprocess
from typing import Any

from .adapters.blender import run_blender
from .manifest import resolve_repo_file
from .models import AssetKind, validate_asset_id


_THREE_D = {".blend", ".glb", ".gltf"}
_IMAGES = {".png", ".jpg", ".jpeg", ".webp"}
_AUDIO = {".wav", ".ogg", ".mp3"}


def capture_asset(repo_root: str | Path, source_file: str | Path, asset_id: str, revision: int,
                  kind: AssetKind | str, *, blender_executable: str | None = None,
                  timeout: int = 1800) -> dict[str, Any]:
    """Attempt an appropriate visual capture and always preserve a status report."""
    root = Path(repo_root).resolve()
    source = Path(source_file).resolve(strict=True)
    asset_kind = AssetKind(kind)
    validate_asset_id(asset_id)
    if isinstance(revision, bool) or not isinstance(revision, int) or revision < 1:
        raise ValueError("revision must be an integer >= 1")
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    output_dir = resolve_repo_file(
        root, f"archive/captures/{asset_id}/r{revision:04d}/attempt-{stamp}"
    )
    output_dir.mkdir(parents=True, exist_ok=False)
    suffix = source.suffix.lower()
    report: dict[str, Any] = {
        "asset_id": asset_id,
        "revision": revision,
        "kind": asset_kind.value,
        "source_name": source.name,
        "state": "pending",
        "capture_files": [],
        "detail": "No compatible capture backend is available for this format.",
        "captured_at": datetime.now(timezone.utc).isoformat(),
    }

    try:
        if suffix in _THREE_D:
            blender = blender_executable or shutil.which("blender")
            if not blender:
                report["detail"] = "Blender executable not found; capture will remain pending until a Blender worker runs."
            else:
                script = root / "tools/blender/capture_asset.py"
                result = run_blender(
                    script, executable=blender,
                    extra_args=["--input", str(source), "--output-dir", str(output_dir), "--resolution", "1024"],
                    timeout=timeout,
                )
                report["state"] = "captured"
                report["detail"] = "Blender rendered standardized front, front-right, right, and back views."
                report["worker"] = "Blender"
                report["worker_stdout"] = result.stdout[-12000:]
                report["worker_stderr"] = result.stderr[-4000:]
                report["capture_files"] = sorted(
                    path.relative_to(root).as_posix() for path in output_dir.iterdir() if path.is_file()
                )
        elif suffix in _IMAGES:
            try:
                from PIL import Image, ImageOps
            except ImportError:
                report["detail"] = "Pillow is not installed; install the optional images extra to capture texture previews."
            else:
                with Image.open(source) as original:
                    original.verify()
                with Image.open(source) as original:
                    image = ImageOps.exif_transpose(original).convert("RGBA")
                    dimensions = list(image.size)
                    image.thumbnail((1600, 1600), Image.Resampling.LANCZOS)
                    image.save(output_dir / "preview.png", format="PNG", optimize=True)
                report["state"] = "captured"
                report["detail"] = "Image preview generated from the source texture; source was not changed."
                report["source_dimensions"] = dimensions
                report["capture_files"] = [(output_dir / "preview.png").relative_to(root).as_posix()]
        elif suffix in _AUDIO:
            ffmpeg = shutil.which("ffmpeg")
            if not ffmpeg:
                report["detail"] = "FFmpeg is not installed; audio waveform capture remains pending."
            else:
                preview = output_dir / "waveform.png"
                command = [ffmpeg, "-hide_banner", "-loglevel", "error", "-y", "-i", str(source),
                           "-filter_complex", "showwavespic=s=1600x600:colors=white", "-frames:v", "1", str(preview)]
                result = subprocess.run(command, check=True, capture_output=True, text=True, timeout=timeout)
                if not preview.is_file() or preview.stat().st_size == 0:
                    raise RuntimeError("FFmpeg did not produce a waveform image")
                report["state"] = "captured"
                report["detail"] = "Audio waveform preview generated; audio source was not modified."
                report["worker"] = "FFmpeg"
                report["worker_stderr"] = result.stderr[-4000:]
                report["capture_files"] = [preview.relative_to(root).as_posix()]
        else:
            report["detail"] = f"No visual capture backend is configured for {suffix or 'extensionless'} files."
    except (OSError, RuntimeError, ValueError, subprocess.SubprocessError) as exc:
        report["state"] = "capture_failed"
        report["detail"] = f"Capture failed; the source asset remains preserved: {exc}"

    status_file = output_dir / "capture-status.json"
    status_file.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    report["status_file"] = status_file.relative_to(root).as_posix()
    return report
