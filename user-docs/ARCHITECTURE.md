# SentriFace Edge · architecture

[Owner guide](README.md) · [Project state](../docs/PROJECT_STATE.md)

```mermaid
flowchart TD
  Screen[React interface] --> API[Local Python service checks permissions]
  API --> Engine[Review engine]
  Engine --> Runtime[ONNX CPU comparison]
  Runtime --> Operator[Operator reviews or corrects]
  Operator -->|Complete Review| Commit[Save evidence and audit together]
  Commit --> Graph[Build views from stored records]
```

A suggestion is not a saved identity. A visual link can come from an Event, a note or a deliberate association. Keep the supporting records when correcting an identity. [Domain rules](../docs/DOMAIN_MODEL.md)
