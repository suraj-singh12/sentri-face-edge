"""Stable, operator-safe model setup failures (Issue #122 A12).

Model setup, activation and rollback can fail inside ONNX Runtime, protobuf parsing, calibration
or the bundle authority. Their raw text names internal files, runtime classes and sometimes full
paths, so API responses carry only a stable code, a plain message and the retry the operator can
take. A sanitized, bounded technical detail goes to the existing authorized activity log.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

from sentriface.errors import ModelSetupError
from sentriface.logging_config import redact_log_text

RETRY_CHOOSE_BOTH = "choose_both_files"
RETRY_CHOOSE_FILE = "choose_file"
RETRY_CHECK_AGAIN = "check_again"
RETRY_PREPARE_AGAIN = "prepare_again"
RETRY_NONE = "none"


class ModelBundleAlreadyPresent(ModelSetupError):
    """The same files and declaration were already copied; carries that bundle for Check again."""

    def __init__(self, bundle) -> None:
        super().__init__("An identical model bundle already exists")
        self.bundle = bundle


@dataclass(frozen=True)
class ModelFailure:
    code: str
    message: str
    retry: str
    conflict: bool = False
    candidate: dict | None = field(default=None)

    def payload(self) -> dict[str, object]:
        body: dict[str, object] = {"error": self.message, "code": self.code, "retry": self.retry}
        if self.candidate is not None:
            body["candidate_bundle"] = self.candidate
        return body


_FAILURES: dict[str, tuple[str, str, bool]] = {
    "model_duplicate": ("These are two copies of the same file. Choose two different files.", RETRY_CHOOSE_BOTH, False),
    "model_ambiguous": ("The files cannot be told apart. Ask your supplier for a matching pair.", RETRY_CHOOSE_BOTH, False),
    "recognition_protected": ("Choose the original recognition files and use the same usage details.", RETRY_CHOOSE_BOTH, True),
    "model_bundle_exists": ("These exact files are already copied to this computer. Choose Check again.", RETRY_CHECK_AGAIN, False),
    "model_already_active": ("These files are the ones already in use.", RETRY_NONE, True),
    "model_rollback_unavailable": ("No earlier model files are kept on this computer, so there is nothing to go back to.", RETRY_NONE, True),
    "model_preparation_expired": ("The check expired before it was confirmed. Check the files again.", RETRY_PREPARE_AGAIN, True),
    "model_preparation_stale": ("The model files changed after they were checked. Check them again.", RETRY_PREPARE_AGAIN, True),
    "model_activation_unproven": ("The model change could not be confirmed. Check System details before you continue.", RETRY_NONE, True),
    "model_activation_failed": ("Recognition could not start with these files. Check the pair again.", RETRY_PREPARE_AGAIN, True),
    "model_upload_unavailable": ("The chosen files are no longer ready for setup. Choose both files again.", RETRY_CHOOSE_BOTH, False),
    "model_upload_incomplete": ("The file could not be read completely. Choose it again.", RETRY_CHOOSE_FILE, False),
    "model_storage_full": ("There is not enough free disk space to copy these files.", RETRY_CHOOSE_FILE, False),
    "model_file_type": ("Choose the correct file for this step.", RETRY_CHOOSE_FILE, False),
    "model_bundle_unavailable": ("Those copied model files are no longer available. Choose both files again.", RETRY_CHOOSE_BOTH, False),
    "model_file_changed": ("One of the files changed while it was being checked. Choose both files again.", RETRY_CHOOSE_BOTH, False),
    "model_library_incompatible": ("These files do not match the saved faces. Choose the original pair for this library.", RETRY_NONE, True),
    "model_lineage_mismatch": ("The files or saved faces differ from the verified record. Check them again.", RETRY_NONE, True),
    "model_lineage_unavailable": ("This library is unavailable for original model verification.", RETRY_NONE, True),
    "model_activation_recovery_required": ("Restart SentriFace to recover the pending model activation.", RETRY_NONE, True),
    "model_calibration_failed": ("Choose settings for this face matching file or use the default settings.", RETRY_CHOOSE_BOTH, False),
    "model_pair_unsupported": ("These files are not a supported face finder and face matching pair.", RETRY_CHOOSE_BOTH, False),
    "model_file_unusable": ("One of the files is not a usable model file. It may be damaged or incomplete.", RETRY_CHOOSE_BOTH, False),
    "model_file_missing": ("A recognition file is missing or was replaced. Choose both files again.", RETRY_CHOOSE_BOTH, False),
    "model_runtime_unavailable": ("Recognition could not start. Restart SentriFace. If this continues, contact support.", RETRY_NONE, False),
    "model_setup_failed": ("Setup could not finish. Check the files and try again.", RETRY_CHOOSE_BOTH, False),
}

# Ordered: earlier rules win. Patterns match the internal text, never shown to the operator.
_RULES: tuple[tuple[str, re.Pattern[str]], ...] = tuple((code, re.compile(pattern, re.I)) for code, pattern in (
    ("model_duplicate", r"duplicate recognition files"),
    ("model_ambiguous", r"ambiguous recognition file pair"),
    ("model_pair_unsupported", r"unsupported recognition file pair"),
    ("recognition_protected", r"original recognition files|configuration is protected"),
    ("model_bundle_exists", r"identical model bundle already exists"),
    ("model_already_active", r"already active"),
    ("model_rollback_unavailable", r"no previous known-good|rollback target is not the retained"),
    ("model_preparation_expired", r"token expired"),
    ("model_preparation_stale", r"prepared .*(changed|stale)|preparation token|conflicting intent|receipt (conflicts|is malformed)"),
    ("model_activation_unproven", r"rollback could not be proven"),
    ("model_activation_failed", r"activation failed|refused before publication|previous runtime remains|current runtime is unchanged"),
    ("model_upload_unavailable", r"already consumed|reference expired|unknown or already|upload changed|upload reference|cannot be consumed|reuse one upload"),
    ("model_upload_incomplete", r"upload is empty|ended unexpectedly|upload length|upload size"),
    ("model_storage_full", r"disk space|no space left|errno 28"),
    ("model_file_type", r"must be a \.?\w+ file|bounded metadata, not a path"),
    ("model_bundle_unavailable", r"bundle was not found|bundle (contains|manifest|format|identity|components?|fingerprint)|bundle authority"),
    ("model_file_missing", r"missing or unreadable|required model authority file is missing|model setup file|model file not found"),
    ("model_file_changed", r"sha-?256|checksum|verification failed|changed (or was replaced|before|after)"),
    ("model_library_incompatible", r"cannot verify compatibility with saved or staged face embeddings"),
    ("model_lineage_mismatch", r"differs from (the )?verified lineage evidence"),
    ("model_lineage_unavailable", r"can record legacy lineage|embedding space metadata is invalid"),
    ("model_activation_recovery_required", r"activation recovery requires restarting"),
    ("model_calibration_failed", r"similarity calibration|valid calibration\.json|calibration source was not found"),
    ("model_pair_unsupported", r"four-dimensional|input shape|output contract|embedding output|\d+-dimensional|scrfd|arcface|cpuexecutionprovider"),
    ("model_file_unusable", r"onnxruntime|onnx_runtime|protobuf|load model|invalid_?graph|invalid_?protobuf|no_?such_?file|\[onnxruntimeerror\]"),
    ("model_runtime_unavailable", r"is required for onnx|numpy is required|onnx runtime is required"),
))


def _chain(exc: BaseException) -> list[BaseException]:
    seen: list[BaseException] = []
    current: BaseException | None = exc
    while current is not None and current not in seen and len(seen) < 6:
        seen.append(current)
        current = current.__cause__ or current.__context__
    return seen


def _internal_text(exc: BaseException) -> str:
    return " | ".join(f"{type(item).__module__}.{type(item).__name__}: {item}" for item in _chain(exc))


def classify_model_failure(exc: BaseException) -> ModelFailure:
    """Map a model setup exception to a stable code, plain message and retry action."""
    code = "model_setup_failed"
    if isinstance(exc, ModelBundleAlreadyPresent):
        code = "model_bundle_exists"
    else:
        text = _internal_text(exc)
        code = next((name for name, pattern in _RULES if pattern.search(text)), code)
        if code == "model_setup_failed" and any(type(item).__module__.startswith("onnxruntime") for item in _chain(exc)):
            code = "model_file_unusable"
    message, retry, conflict = _FAILURES[code]
    candidate = None
    if isinstance(exc, ModelBundleAlreadyPresent):
        candidate = exc.bundle.dto()
    return ModelFailure(code=code, message=message, retry=retry, conflict=conflict, candidate=candidate)


def plain_model_message(text: str) -> tuple[str, str]:
    """Classify a stored readiness error (already redacted) for status responses."""
    failure = classify_model_failure(ModelSetupError(text or ""))
    if failure.code == "model_setup_failed" and not text:
        return "models_required", "Choose the two model files to set up face recognition."
    return failure.code, failure.message


def sanitized_model_detail(exc: BaseException) -> str:
    """Bounded technical detail for the authorized activity log only; paths and secrets redacted."""
    detail = " <- ".join(f"{type(item).__name__}: {redact_log_text(str(item))[:240]}" for item in _chain(exc))
    return detail[:600]
