# Free-resource and version research snapshot

**Checked:** 2026-12-25. Re-check these pages before upgrading or enabling a provider; free-tier terms and availability can change.

## Production software baseline

- **Blender:** the project pins the Blender **5.2 LTS** line. The Foundation announced Blender 5.2 LTS on July 14, 2026, with support through July 2028. The official download index lists the 5.2.5 build dated November 24, 2026. Blender 5.3.0 is also listed in the release index, but it is not the selected LTS production baseline. The CI smoke workflow downloads 5.2.5 and validates its SHA-256 against the official sidecar file.
- **Godot:** the Code Realm project targets **Godot 4.8**. Godot's official archive records 4.8 stable on December 10, 2026. The asset factory does not install Godot or claim that a GLB structure check equals a successful engine import.
- **Python:** Python 3.11–3.13 is supported by this package; CI tests the three minor versions. Python 3.12 is the configured dev-container baseline.

## Free-only compute policy

- **GitHub Actions:** the repository uses standard hosted Linux runners only. This package does not request larger runners, paid add-ons, or increased limits. Check account billing/usage and repository plan details before running longer jobs.
- **Codespaces:** optional for editing and small development tasks only. Do not assume an account has free hours or storage available. Stop if the interface indicates paid use.
- **Kaggle:** an optional manually started worker. GPU availability and quotas are not guaranteed and are not encoded as a hard capacity promise. The included contract test runs on CPU without requiring PyTorch or CUDA.
- **Blender:** local/headless utility only in this package. CI downloads a specific official Blender archive only when the manual workflow is started.

No paid service, trial conversion, card, or automatic purchase is permitted by the configuration. If free compute is unavailable, queue or defer the workload; do not silently switch to paid capacity.

## Official references

- Blender 5.2 LTS announcement: https://www.blender.org/press/blender-5-2-lts-release/
- Blender 5.2.5 official release archive: https://download.blender.org/release/Blender5.2/
- Blender all releases: https://www.blender.org/releases/
- Godot 4.8 official archive: https://godotengine.org/download/archive/4.8-stable/
- Godot release support policy: https://docs.godotengine.org/en/stable/about/release_policy.html
- GitHub Actions billing and usage: https://docs.github.com/en/actions/concepts/billing-and-usage
- Kaggle efficient GPU usage: https://www.kaggle.com/docs/efficient-gpu-usage
