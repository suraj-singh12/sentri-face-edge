# SentriFace Edge · system map

[Owner guide](README.md) · [Project state](../docs/PROJECT_STATE.md)

```mermaid
flowchart TD
  Files[Authorised photos] --> Review[Local review workspace]
  Models[Separately licensed recognition files] --> CPU[Local CPU suggestions]
  CPU --> Review
  Licence[Offline licence] --> App[Local application]
  Review -->|Confirmed decisions| App
  App --> Library[(Encrypted local library)]
  Library --> Views[People, Events and World]
  Library --> Copy[Verified external Safety Copy]
```

An opt-in desktop window is in engineering review. It shows the same local application in its own window and is not part of any installer yet. [Desktop record](../docs/desktop/README.md)

Website enquiries and licence administration happen separately. Edge verifies the transferred licence locally. Keep the recovery kit and its code apart. [Privacy](../PRIVACY.md)
