# Similarity calibration requirement

Production ONNX startup is fail-closed unless `calibration.json` is stored beside
`recognizer.onnx`. Generate its thresholds from a representative validation set
for the exact recognizer and the deployment's target false-match rate.

```json
{
  "recognizer_sha256": "64 lowercase hex characters",
  "representative_dataset": "name/version and population description",
  "target_false_match_rate": 0.0001,
  "thresholds": {
    "possible": 0.0,
    "likely": 0.0,
    "strong": 0.0
  }
}
```

Do not copy example threshold values into production. Record dataset provenance,
subgroup coverage, evaluation date, score distributions, and the selected operating
point in release evidence. Recalibrate whenever the recognizer or target population
changes.
## Phase 2 evaluation

[The YuNet and AuraFace evaluation profile](../docs/model-neutrality/PHASE2.md#p23--calibration)
is bound to both weights and their pipeline.

The [MAPIR experiment](../docs/model-neutrality/PHASE2.md#mapir-pose-study)
provides a separate evaluation-only profile under QA. Its three cutoffs
apply to the pinned 0.90 detector. The evaluator measures the additional
runner-up gap separately. Owner operating targets and population qualification
remain pending.
