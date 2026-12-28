"""Manual Kaggle entrypoint contract. No model or external service is bundled.

In a Kaggle Notebook, upload this repository as a dataset or clone the public repo,
then execute this script with an approved adapter and manifest. Checkpoint outputs
must be exported before the session ends. A free GPU is optional and not guaranteed.
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import platform
import sys


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--manifest", required=True)
    parser.add_argument("--checkpoint-dir", default="/kaggle/working/checkpoints")
    parser.add_argument("--output-dir", default="/kaggle/working/output")
    args = parser.parse_args()
    manifest = Path(args.manifest)
    if not manifest.is_file():
        raise FileNotFoundError(manifest)
    Path(args.checkpoint_dir).mkdir(parents=True, exist_ok=True)
    Path(args.output_dir).mkdir(parents=True, exist_ok=True)
    try:
        import torch
        gpu = torch.cuda.is_available()
        device = torch.cuda.get_device_name(0) if gpu else "cpu"
    except ImportError:
        gpu, device = False, "cpu (PyTorch not installed)"
    report = {
        "state": "environment_ready_only",
        "manifest": str(manifest),
        "gpu_available": gpu,
        "device": device,
        "python": sys.version,
        "platform": platform.platform(),
        "kaggle_kernel": bool(os.environ.get("KAGGLE_KERNEL_RUN_TYPE")),
        "checkpoint_dir": args.checkpoint_dir,
        "output_dir": args.output_dir,
        "warning": "No generator is bundled. Run only a reviewed adapter with approved model/data licenses.",
    }
    output = Path(args.output_dir) / "worker-environment.json"
    output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
