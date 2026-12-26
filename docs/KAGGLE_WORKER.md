# Kaggle GPU worker

## Automated T4 x2 smoke test

GitHub Actions submits the private notebook in `notebooks/kaggle_t4_worker/` to Kaggle using the repository secret `KAGGLE_API_TOKEN`. The workflow discovers the Kaggle account slug from the authenticated account's existing kernel list; it does not need a username hard-coded into Git.

The request uses Kaggle's documented accelerator identifier `NvidiaTeslaT4`, which currently maps to **GPU T4 x2**. The notebook then:

1. Checks `nvidia-smi` and requires two T4 devices.
2. Executes a CUDA matrix operation independently on each GPU.
3. Downloads the official Blender 5.2.5 LTS Linux archive and verifies it against Blender's published SHA-256 file.
4. Starts Blender headlessly, enables both CUDA devices in Cycles, and renders a small test scene.
5. Writes a machine-readable `craf_t4_report.json`, a Blender render, a Blender report, and a log into Kaggle's working output.

GitHub Actions polls the Kaggle kernel status, downloads the kernel output, validates the report and uploads a temporary GitHub Actions artifact. The Kaggle API token is never passed into the notebook, committed to Git, or printed in logs.

## Trigger and operating rules

- The initial bootstrap workflow is pushed from the asset-factory setup branch to perform the first automated test. Later runs can be started from the repository's Actions tab using the workflow-dispatch trigger.
- The workflow requires the GitHub Actions repository secret named exactly `KAGGLE_API_TOKEN`.
- The account must have permission and remaining availability to start a T4 x2 session. A listed accelerator is not a guarantee of immediate capacity or quota.
- The notebook is private. The workflow fails rather than silently falling back to CPU when T4 x2 is unavailable.
- Outputs are temporary smoke-test evidence only. They are not production assets and are not automatically copied to `main`.

## What this does not enable yet

This is a hardware and Blender-render validation, not a production asset generator. It does not import or execute unreviewed generator code, fetch unapproved models/datasets, or approve assets. The existing CPU factory remains the trusted generation path until GPU adapters, licensing, output quality, deterministic packaging, and integration checks are separately reviewed.

## Existing CPU worker contract

`notebooks/kaggle_worker.py` remains the CPU-compatible environment probe for the existing contract CI. It does not require CUDA. Do not upload secrets to a Kaggle notebook, dataset, manifest, output, or log.

## Reliability and storage

Kaggle accelerator availability, quota, session duration, and queueing are controlled by Kaggle. Save outputs under `/kaggle/working` and download them before the session ends. GitHub Actions artifacts are temporary handoff/debugging outputs, not permanent storage or backups.
