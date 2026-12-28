"""Command-line interface for intake, validation, review state, and release packaging."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
import subprocess

from .archive import build_archive_snapshot
from .glb import inspect_glb
from .hashing import sha256_file
from .manifest import load_manifest, resolve_repo_file
from .models import AssetManifest, AssetStatus
from .pipeline import intake_asset, inspect_asset
from .registry import AssetRegistry
from .release import build_approved_package
from .jobs import Job, JobQueue, JobStatus
from .storage import preserve_revision
from .adapters.blender import run_blender
from .procedural import generate_from_manifest


def _add_root(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--root", default=".", help="repository root (default: current directory)")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="craf", description="Code Realm Asset Factory tools")
    sub = parser.add_subparsers(dest="command", required=True)

    manifest_cmd = sub.add_parser("validate-manifest", help="validate one JSON asset manifest")
    manifest_cmd.add_argument("path")
    _add_root(manifest_cmd)

    hash_cmd = sub.add_parser("hash", help="print SHA-256 of a repository file")
    hash_cmd.add_argument("path")
    _add_root(hash_cmd)

    glb_cmd = sub.add_parser("verify-glb", help="inspect a self-contained GLB v2 container")
    glb_cmd.add_argument("path")
    _add_root(glb_cmd)

    intake_cmd = sub.add_parser("intake", help="preserve an incoming asset and register its revision")
    intake_cmd.add_argument("--manifest", required=True, help="source manifest JSON; may be outside the repo")
    intake_cmd.add_argument("--source", required=True, help="incoming asset file; may be outside the repo")
    intake_cmd.add_argument("--registry", default="registry/assets.json")
    intake_cmd.add_argument("--no-capture", action="store_true", help="skip best-effort visual evidence capture")
    intake_cmd.add_argument("--blender", default=None, help="optional Blender executable path")
    _add_root(intake_cmd)

    generate_cmd = sub.add_parser(
        "generate-procedural", help="generate a supported static asset using CPU-only Blender geometry"
    )
    generate_cmd.add_argument("manifest", help="repository-relative manifest with metadata.procedural")
    generate_cmd.add_argument("--registry", default="registry/assets.json")
    generate_cmd.add_argument("--no-capture", action="store_true", help="skip four-view evidence capture")
    generate_cmd.add_argument("--blender", default=None, help="optional Blender executable path")
    _add_root(generate_cmd)

    inspect_cmd = sub.add_parser("inspect", help="run mandatory automated checks on an ingested revision")
    inspect_cmd.add_argument("manifest", help="repository-relative manifest path")
    inspect_cmd.add_argument("--registry", default="registry/assets.json")
    _add_root(inspect_cmd)

    status_cmd = sub.add_parser("set-status", help="record a review state transition")
    status_cmd.add_argument("asset_id")
    status_cmd.add_argument("revision", type=int)
    status_cmd.add_argument("status", choices=[s.value for s in AssetStatus])
    status_cmd.add_argument("--note", required=True, help="audit note; required for human decisions")
    status_cmd.add_argument("--registry", default="registry/assets.json")
    _add_root(status_cmd)

    list_cmd = sub.add_parser("list-assets", help="list registered asset revisions")
    list_cmd.add_argument("--registry", default="registry/assets.json")
    _add_root(list_cmd)

    package_cmd = sub.add_parser("package-approved", help="zip latest approved revisions only")
    package_cmd.add_argument("--output", required=True, help="new repository-relative ZIP path")
    package_cmd.add_argument("--registry", default="registry/assets.json")
    _add_root(package_cmd)

    archive_cmd = sub.add_parser("archive-snapshot", help="create an immutable checksum-verified snapshot of batch data")
    archive_cmd.add_argument("--output", required=True, help="new ZIP path under archive/packages/")
    archive_cmd.add_argument("--label", default="", help="optional batch/release label recorded in the archive index")
    _add_root(archive_cmd)

    job_create = sub.add_parser("job-create", help="add one resumable job to the local queue")
    job_create.add_argument("job_id")
    job_create.add_argument("task_type")
    job_create.add_argument("input_manifest")
    job_create.add_argument("--max-attempts", type=int, default=3)
    job_create.add_argument("--queue-dir", default="queue/jobs")
    _add_root(job_create)

    job_list = sub.add_parser("job-list", help="list local queued/running/finished jobs")
    job_list.add_argument("--queue-dir", default="queue/jobs")
    _add_root(job_list)

    job_transition = sub.add_parser("job-transition", help="update a local job state")
    job_transition.add_argument("job_id")
    job_transition.add_argument("status", choices=[s.value for s in JobStatus])
    job_transition.add_argument("--checkpoint", default=None)
    job_transition.add_argument("--error", default="")
    job_transition.add_argument("--queue-dir", default="queue/jobs")
    _add_root(job_transition)

    capture = sub.add_parser("capture-blender", help="render standardized evidence views using Blender")
    capture.add_argument("--input", required=True, help="repository-relative .blend/.glb/.gltf file")
    capture.add_argument("--output-dir", required=True, help="repository-relative output directory")
    capture.add_argument("--blender", default=None, help="optional Blender executable path")
    capture.add_argument("--resolution", type=int, default=1024)
    _add_root(capture)

    args = parser.parse_args(argv)
    root = Path(getattr(args, "root", ".")).resolve()

    try:
        if args.command == "validate-manifest":
            manifest = load_manifest(resolve_repo_file(root, args.path))
            print(json.dumps({"valid": True, "asset_id": manifest.asset_id,
                              "revision": manifest.revision, "kind": manifest.kind.value}, indent=2))
        elif args.command == "hash":
            print(sha256_file(resolve_repo_file(root, args.path)))
        elif args.command == "verify-glb":
            print(json.dumps(inspect_glb(resolve_repo_file(root, args.path)), indent=2))
        elif args.command == "intake":
            result = intake_asset(root, args.manifest, args.source, args.registry,
                                  capture=not args.no_capture, blender_executable=args.blender)
            print(json.dumps(result, ensure_ascii=False, indent=2))
            return 0 if result["declared_hash_match"] else 2
        elif args.command == "generate-procedural":
            result = generate_from_manifest(
                root, resolve_repo_file(root, args.manifest),
                capture=not args.no_capture, blender_executable=args.blender,
                registry_path=args.registry,
            )
            print(json.dumps(result, ensure_ascii=False, indent=2))
            return 0 if result["success"] else 2
        elif args.command == "inspect":
            result = inspect_asset(root, resolve_repo_file(root, args.manifest), args.registry)
            print(json.dumps(result, ensure_ascii=False, indent=2))
            return 0 if result["passed"] else 2
        elif args.command == "set-status":
            registry = AssetRegistry(resolve_repo_file(root, args.registry))
            new_status = AssetStatus(args.status)
            rejection_archive = None
            if new_status == AssetStatus.REJECTED:
                entry = registry.get_revision(args.asset_id, args.revision)
                if AssetStatus(entry["status"]) != AssetStatus.REVIEW_REQUIRED:
                    raise ValueError("only a revision awaiting human review can be rejected")
                rejected_manifest = AssetManifest.from_dict(entry["manifest"])
                rejected_source = resolve_repo_file(root, rejected_manifest.primary_file)
                if not rejected_source.is_file():
                    raise FileNotFoundError("cannot archive rejected asset: source file is missing")
                try:
                    rejected_file, _ = preserve_revision(
                        root, rejected_source, args.asset_id, args.revision, "rejected"
                    )
                except FileExistsError:
                    rejected_file = resolve_repo_file(
                        root, f"archive/rejected/{args.asset_id}/r{args.revision:04d}/{rejected_source.name}"
                    )
                    if not rejected_file.is_file() or sha256_file(rejected_file) != sha256_file(rejected_source):
                        raise ValueError("existing rejected archive does not match the source revision")
                rejection_archive = rejected_file.relative_to(root).as_posix()
            registry.update_status(args.asset_id, args.revision, new_status, args.note)
            print(json.dumps({"updated": True, "asset_id": args.asset_id,
                              "revision": args.revision, "status": args.status,
                              "rejection_archive": rejection_archive}, indent=2))
        elif args.command == "list-assets":
            registry = AssetRegistry(resolve_repo_file(root, args.registry))
            print(json.dumps(registry.list_assets(), ensure_ascii=False, indent=2))
        elif args.command == "package-approved":
            print(json.dumps(build_approved_package(root, args.output, args.registry),
                             ensure_ascii=False, indent=2))
        elif args.command == "archive-snapshot":
            metadata = {"label": args.label} if args.label else {}
            print(json.dumps(build_archive_snapshot(root, args.output, metadata=metadata),
                             ensure_ascii=False, indent=2))
        elif args.command == "job-create":
            manifest_path = resolve_repo_file(root, args.input_manifest)
            if not manifest_path.is_file():
                raise FileNotFoundError(manifest_path)
            queue_dir = args.queue_dir.rstrip("/")
            queue = JobQueue(resolve_repo_file(root, queue_dir + "/placeholder.json").parent)
            job = Job(args.job_id, args.task_type, args.input_manifest, max_attempts=args.max_attempts)
            created = queue.enqueue(job)
            print(json.dumps({"created": True, "job_id": job.job_id,
                              "queue_file": created.relative_to(root).as_posix()}, indent=2))
        elif args.command == "job-list":
            queue_dir = args.queue_dir.rstrip("/")
            queue = JobQueue(resolve_repo_file(root, queue_dir + "/placeholder.json").parent)
            print(json.dumps([job.to_dict() for job in queue.list_jobs()], indent=2))
        elif args.command == "job-transition":
            queue_dir = args.queue_dir.rstrip("/")
            queue = JobQueue(resolve_repo_file(root, queue_dir + "/placeholder.json").parent)
            job = queue.get(args.job_id)
            job.transition(JobStatus(args.status), checkpoint=args.checkpoint, error=args.error)
            queue.update(job)
            print(json.dumps(job.to_dict(), indent=2))
        elif args.command == "capture-blender":
            if args.resolution < 128 or args.resolution > 4096:
                raise ValueError("resolution must be between 128 and 4096")
            input_path = resolve_repo_file(root, args.input)
            if not input_path.is_file():
                raise FileNotFoundError(input_path)
            output_dir = resolve_repo_file(root, args.output_dir.rstrip("/") + "/capture.json").parent
            script = Path(__file__).resolve().parents[1] / "tools/blender/capture_asset.py"
            completed = run_blender(
                script, executable=args.blender,
                extra_args=["--input", str(input_path), "--output-dir", str(output_dir),
                            "--resolution", str(args.resolution)],
                timeout=1800,
            )
            print(completed.stdout)
        return 0
    except (OSError, ValueError, KeyError, TypeError, json.JSONDecodeError, subprocess.SubprocessError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
