# SentriFace Edge · commands

[Owner guide](README.md) · [Project state](../docs/PROJECT_STATE.md)

| Command from checkout root | Purpose |
|---|---|
| `git status -sb` | Identify branch and local changes |
| `./run.sh` | Start synthetic development on macOS or Linux |
| `.\run.ps1` | Start Windows development in PowerShell |
| `./run.sh dev --profile civilian` or `.\run.ps1 onnx --profile defence` | Simulate an application profile in source development. No licence is issued. [Profiles](../docs/DEVELOPMENT_MODE.md#civilian-and-defence-development-profiles) |
| `./run.sh desktop` or `.\run.ps1 desktop` | Open source development in the opt-in desktop window. Unreleased. Accepts `--profile civilian\|defence`. [Desktop record](../docs/desktop/README.md) |
| `python scripts/desktop_acceptance.py --out DIR` | Real-window desktop acceptance with synthetic data |
| `.\build_release.ps1 -Edition edge\|flex -DesktopExperimental` | Build an unsigned experimental desktop installer on Windows. Never a release. [Packaging](../docs/desktop/PACKAGING.md#on-the-owners-windows-pc-private-delivery) |
| `python -m pytest -q` | Backend tests in the active test environment |
| `npm --prefix frontend test` | Run interface tests |
| `npm --prefix frontend run build` | Regenerate packaged interface assets for UI changes |

Use [development prerequisites](../docs/DEVELOPMENT_MODE.md). Open http://127.0.0.1:8765 for source development. Synthetic recognition cannot establish real model quality. Installed users should follow [Windows setup](../docs/PILOT.md).
