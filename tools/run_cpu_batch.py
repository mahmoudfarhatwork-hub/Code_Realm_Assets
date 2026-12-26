#!/usr/bin/env python3
"""Run a manifest-driven CPU batch; failed items do not stop later candidates."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys


def main() -> int:
    root = Path(__file__).resolve().parents[1]
    sys.path.insert(0, str(root))
    from factory.batch import run_cpu_batch
    parser = argparse.ArgumentParser(description="Run a continue-on-error CPU Blender asset batch.")
    parser.add_argument("--blender", required=True, help="Blender executable path")
    parser.add_argument("--manifest", action="append", default=[], help="Repository-relative manifest; repeatable")
    parser.add_argument("--manifest-dir", default="examples/manifests", help="Used when no --manifest is provided")
    parser.add_argument("--batch-id", default=None, help="Optional unique batch identifier")
    parser.add_argument("--timeout", type=int, default=1800, help="Per-asset worker timeout in seconds")
    parser.add_argument("--no-capture", action="store_true", help="Defer image capture to a separate batch step")
    parser.add_argument("--no-archive", action="store_true", help="Defer the immutable ZIP snapshot to a later step")
    args = parser.parse_args()

    manifests = list(args.manifest)
    if not manifests:
        manifest_dir = (root / args.manifest_dir).resolve()
        manifests = []
        rock = manifest_dir / "demo_rock.json"
        if rock.is_file():
            manifests.append(rock.relative_to(root).as_posix())
        manifests.extend(path.relative_to(root).as_posix() for path in sorted(manifest_dir.glob("cpu_*.json")))

    result = run_cpu_batch(
        root,
        manifests,
        args.blender,
        batch_id=args.batch_id,
        capture=not args.no_capture,
        create_archive=not args.no_archive,
        timeout_seconds=args.timeout,
    )
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["success"] else 1


if __name__ == "__main__":
    sys.exit(main())
