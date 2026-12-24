# SentriFace Edge · release cycle

[Owner guide](README.md) · [Project state](../docs/PROJECT_STATE.md)

```mermaid
flowchart TD
  Owner[Explicit release decision] --> Cut[Version commit from qualified main]
  Cut --> Ref[New release branch]
  Ref --> Build[Full checks and paired Windows packages]
  Build --> Test[Independent installed acceptance]
  Test --> Archive[Retain both editions privately]
  Archive --> Approve[Approve public Edge download separately]
```

The [3.2.0 run](../docs/PROJECT_STATE.md) failed. The earlier private pilot cannot qualify it. Keep Flex private. Do not promise an installer based on a branch name. [Release process](../docs/RELEASE_PROCESS.md)
