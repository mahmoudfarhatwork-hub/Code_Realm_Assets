$ErrorActionPreference = "Stop"
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -e ".[dev,images]"
.\.venv\Scripts\python.exe -m compileall -q factory tools notebooks
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m factory.cli validate-manifest examples/manifests/demo_prop.json
