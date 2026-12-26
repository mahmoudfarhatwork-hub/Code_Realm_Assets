# Free-only resource policy

## GitHub Actions

The workflows use only standard `ubuntu-24.04` hosted runners. GitHub documents standard hosted runners in public repositories as free; larger runners are billed even for public repositories. This repo is intended to remain public during the initial CI period. If it is made private, check the account's current included compute/storage quota and billing settings before continuing. Do not switch to larger runners or paid add-ons.

The Blender/Godot CPU smoke workflow downloads the official pinned Blender LTS build (approximately 384 MB) and Godot 4.8 Linux binary (approximately 64 MB), verifies both SHA-256 hashes, and runs CPU-only geometry generation, Cycles CPU capture, and headless GLB import. It does not request a GPU and does not upload a persistent asset archive.

## Codespaces

Optional for editing and small development tasks only. Account-specific free allowances are not assumed; stop if the interface indicates paid consumption.

## Kaggle

GPU is optional and manual. Accelerator availability and quotas can change, so no specific GPU, weekly-hours number, or always-on worker is assumed. The included contract check runs on CPU and does not require CUDA.

## Blender

Use the pinned 5.2.5 LTS headless build in the public Actions workflow or a compatible preinstalled worker. Asset generation uses deterministic CPU geometry; evidence rendering explicitly selects Cycles CPU. Do not assume a GPU is available or pool compute across services.

## Hard stop

No service may be enabled if it requires a paid plan, card, trial conversion, larger runner, or charge risk. If a free quota is exhausted, queue or defer work; do not buy resources or automatically fall back to paid capacity.
