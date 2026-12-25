# Kaggle GPU worker

The notebook entrypoint is an environment/readiness probe, not a generator. No generator model, weight file, training dataset, Hugging Face dependency, or external download credential is bundled. The CI contract is CPU-only.

## Manual process

1. Confirm the task is genuinely GPU-bound and cannot be handled by a free CPU worker.
2. Review generator code, model weights, datasets, source provenance, and all commercial/redistribution licenses first.
3. Start a Kaggle Notebook manually and select an accelerator only when one is available at no charge.
4. Provide a manifest and isolated input dataset; never upload secrets.
5. Run `notebooks/kaggle_worker.py --manifest ...` to record the worker environment.
6. Run only a separately reviewed adapter. Save resumable checkpoints to the working output directory.
7. Export outputs and checkpoints before the session ends; verify SHA-256 after download.
8. Run normal local intake/inspection. Worker results are raw candidates and are never approved automatically.

Kaggle's published accelerator availability and quotas can vary. The worker must tolerate CPU-only operation and interruptions. Do not assume persistent storage or a long-running session.
