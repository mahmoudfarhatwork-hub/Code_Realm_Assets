#!/usr/bin/env bash
set -euo pipefail
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -e ".[dev,images]"
python -m compileall -q factory tools notebooks scripts
python -m pytest -q
python scripts/validate_manifests.py
python -m factory.cli validate-manifest examples/manifests/demo_prop.json
