# Security baseline

- This repository is public temporarily. Treat every committed file as publicly readable. Do not include credentials, personal data, private client data, unreleased confidential assets, or source files that are not licensed for public redistribution.
- Keep GitHub permissions least-privilege. Current workflows use `contents: read`; no workflow writes to `main`, opens PRs, or uses a secret.
- Pin third-party GitHub Actions to full commit SHAs and review updates. `persist-credentials` is disabled on checkout steps.
- Never grant PR code access to secrets. Do not use `pull_request_target` for a workflow that checks out or executes untrusted PR code.
- Treat `.blend`, textures, archives, models, notebooks, and project files from external sources as untrusted input. Process them on disposable, low-privilege workers.
- Do not execute scripts embedded in downloaded assets as part of inspection. Blender is launched with `--disable-autoexec`; process untrusted files on disposable, low-privilege workers and do not enable auto-run scripts.
- Keep model/download credentials out of notebook files, manifests, outputs, and logs. No credentials are required by the included Kaggle probe.
- Record tool versions, source evidence, and output hashes. Isolate checkpoints by job ID.
- Before enabling any remote worker, add an explicit trust boundary, input-size limits, timeout/resource limits, and a recovery plan.
- Configure repository rulesets in GitHub settings: require PRs and CI, block force pushes, and prevent `main` deletion. Require an eligible reviewer other than the PR author where a second reviewer exists; a solo owner must retain a documented manual review before merge rather than enable a rule that permanently blocks their own PRs. The local bundle cannot prove these settings are active.

## Public-repository safeguards

The repository's temporary public visibility is a deliberate user decision. Keep `.gitignore` rules for raw/failed/rejected/revision/capture archives, but do not assume `.gitignore` is a security boundary; inspect the final staged diff before each push. Git history is difficult to clean after a secret or restricted file is committed.
