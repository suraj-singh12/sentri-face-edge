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

Website enquiries and licence administration happen separately. Edge verifies the transferred licence locally. Keep the recovery kit and its code apart. [Privacy](../PRIVACY.md)
