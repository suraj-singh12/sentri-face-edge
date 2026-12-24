# SentriFace Edge · development cycle

[Owner guide](README.md) · [Project state](../docs/PROJECT_STATE.md)

```mermaid
flowchart TD
  Issue[Approved issue] --> Topic[Branch from dev]
  Topic --> Work[Change and update affected guides]
  Work --> CI[PR with checks selected by scope]
  CI --> Dev[Authorised merge to dev]
  Dev --> Main[Separately authorised PR to main]
```

The routing check separates documentation, interface, backend and packaging work. An ordinary merge does not start a formal release. Keep evidence on the tested revision. [SOP](../docs/SOP.md)
