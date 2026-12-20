// Display only trusted copy for recognition failures. Server details may include
// supplier names, local paths or exception text even when the code is familiar.
const guidance = new Map([
  ["models_required", "Ask an administrator to check the face recognition files."],
  ["model_bundle_exists", "These files are already here. Choose Check again."],
  ["model_already_active", "These files are already in use. Choose a different pair to replace them."],
  ["model_rollback_unavailable", "The previous pair is unavailable. Check which files are in use."],
  ["model_preparation_expired", "The check expired before it was confirmed. Check the files again."],
  ["model_preparation_stale", "The files changed after they were checked. Check them again."],
  ["model_activation_unproven", "The change could not be confirmed. Check System details before continuing."],
  ["model_activation_failed", "Recognition could not start with these files. Check the pair again."],
  ["model_upload_unavailable", "The selection expired. Choose both files again."],
  ["model_upload_incomplete", "The file could not be read completely. Choose it again."],
  ["model_storage_full", "Free up space on this computer, then try again."],
  ["model_file_type", "This file type is unsupported. Choose a file for the indicated role."],
  ["model_bundle_unavailable", "The saved copies are unavailable. Choose both files again."],
  ["model_file_changed", "A file changed. Choose both files again."],
  ["model_library_incompatible", "These files do not match this library. Choose the original face finder and face matching files."],
  ["model_lineage_mismatch", "The files or saved faces differ from the verified record. Check both entries."],
  ["model_lineage_unavailable", "This library cannot be checked. Contact support before continuing."],
  ["model_activation_recovery_required", "Restart SentriFace to finish recovering face recognition."],
  ["model_calibration_failed", "Choose settings for this face matching file or use the default settings."],
  ["model_pair_unsupported", "These files cannot work together. Check the face finder and face matching files."],
  ["model_file_unusable", "A file may be damaged or incomplete. Choose both files again."],
  ["model_file_missing", "A file is missing or has changed. Choose both files again."],
  ["model_runtime_unavailable", "Recognition is unavailable. Restart SentriFace. If this continues, contact support."],
  ["model_setup_failed", "Check the selected files and try again."],
  ["request_timeout", "The check took too long. Check the current status before trying again."],
  ["engine_busy", "Recognition is busy. Wait a moment and try again."],
]);

export function recognitionGuidance(code, fallback = "Check the selected files and try again.") {
  return guidance.get(code) || fallback;
}

// Older servers may return an inference failure through a general photo or
// library endpoint. Preserve unrelated validation and user-authored content.
export function hasRecognitionDetails(text) {
  return /onnx|protobuf|scrfd|arcface|insightface|recognizer|detector|embedding|inference|calibrat|model[-_ .]|executionprovider|[a-f0-9]{64}|traceback|\w+(?:error|exception)\b|\d+-dimensional/i.test(text || "");
}

// Attach Media validation and unexpected scan failures share invalid_request.
// Match complete, fixed instructions so a path appended to one stays private.
const attachmentInstructions = new Set([
  "This image is Reference Only biometric material; upload the original occurrence/scene photograph",
  "The photos for this Attach Media draft are no longer available. Cancel it and attach the photos again.",
  "None of the selected photos could be read. Cancel this Attach Media draft or retry it.",
  "Event changed; reload it before correcting or attaching media",
]);

export function requestErrorText(payload, status, url = "") {
  if (payload.code === "models_required") return recognitionGuidance(payload.reason || payload.code);
  if (String(payload.code).startsWith("model_")) return recognitionGuidance(payload.code);
  if (payload.code === "engine_busy") return recognitionGuidance(payload.code);
  if (/\/api\/models\//.test(url)) return recognitionGuidance(payload.reason);
  if (status === 400 && payload.code === "invalid_input" && /\/api\/queue-scan\b/.test(url)
      && attachmentInstructions.has(payload.error)) return payload.error;
  const processing = /\/api\/(recognize|queue-scan|support-package)\b/.test(url);
  if (status === 500 || hasRecognitionDetails(payload.error)
      || (processing && (!payload.code || payload.reason === "invalid_request"))) {
    return "This request could not be completed. Try again. If it continues, contact support.";
  }
  return payload.error || "Request failed";
}
