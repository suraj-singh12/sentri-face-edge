import { useCallback, useEffect, useRef, useState } from "react";
import { Button, Center, Checkbox, FileButton, Loader, Stack, Text, TextInput } from "@mantine/core";
import { IconCheck, IconFaceId, IconLock } from "@tabler/icons-react";

import { useApiClient } from "../hooks/useApiClient.js";
import { AdmissionGate, GateActions, SetupSteps } from "./AdmissionGate.jsx";
import { ConfirmDialog } from "./ConfirmDialog.jsx";
import { ModelRecoveryActions } from "./ModelRecoveryActions.jsx";
import { SfNote, SfTag } from "./R4Layout.jsx";

const EMPTY_FORM = {
  detectorUploadId: "",
  detectorSha256: "",
  detectorName: "",
  detectorSize: 0,
  recognizerUploadId: "",
  recognizerSha256: "",
  recognizerName: "",
  recognizerSize: 0,
  calibrationUploadId: "",
  calibrationFailed: false,
  calibrationSha256: "",
  calibrationName: "",
  calibrationSize: 0,
  organization: "",
  licensor: "",
  licenseReference: "",
  licenseName: "",
  accepted: false,
};

// First-run gate: until a verified model is active, signed-in users see the setup screen.
export function ModelGate({ user, logout, children }) {
  const { status, setStatus, loading, refresh, error } = useModelStatus();
  useEffect(() => {
    const requireModels = () => refresh(true);
    window.addEventListener("sentriface-models-required", requireModels);
    return () => window.removeEventListener("sentriface-models-required", requireModels);
  }, [refresh]);
  if (loading) {
    return <Center mih="100vh"><Stack align="center"><Loader /><Text c="dimmed">Preparing face recognition...</Text></Stack></Center>;
  }
  if (status?.ready) return children;
  return <ModelSetup user={user} status={status} statusError={error} onStatus={setStatus} onCancel={logout} cancelLabel="Sign out" />;
}

export function useModelStatus() {
  const { apiGet } = useApiClient();
  const [status, setStatus] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const refresh = useCallback(async (showLoading = false) => {
    if (showLoading) setLoading(true);
    try {
      setStatus(await apiGet("/api/models/status", { silent: true }));
      setError("");
    } catch (requestError) {
      setError(requestError?.message || "Model status is unavailable");
    } finally {
      setLoading(false);
    }
  }, [apiGet]);
  useEffect(() => { refresh(); }, [refresh]);
  return { status, setStatus, loading, refresh, error };
}

// Issue #122 A8: r4 ONB-02 model setup (settings.js modelGate) in the shared admission gate:
// use, source, the two files, licence record, confirmation, then explicit activation. The same
// screen replaces the active files from System details (`replacing`).
export function ModelSetup({ user, status, statusError = "", onStatus, onCancel, cancelLabel = "Cancel", replacing = false, onActivated }) {
  const { apiGet, apiPost, apiUpload, showToast } = useApiClient();
  const [usageMode, setUsageMode] = useState("");
  const [selectedId, setSelectedId] = useState("");
  const [form, setForm] = useState(EMPTY_FORM);
  const [installing, setInstalling] = useState(false);
  const [uploading, setUploading] = useState("");
  const [preparation, setPreparation] = useState(null);
  const [candidateBundle, setCandidateBundle] = useState(() => (replacing ? null : status?.candidate_bundles?.[0] || null));
  const [error, setError] = useState(statusError);
  const [retryBoth, setRetryBoth] = useState(false);
  useEffect(() => {
    if (!replacing && status?.candidate_bundles?.[0]) setCandidateBundle((current) => current || status.candidate_bundles[0]);
  }, [replacing, status]);

  const selected = [...(status?.combinations?.research || []), ...(status?.combinations?.commercial || [])]
    .find((item) => item.id === selectedId);
  const bothFilesChosen = Boolean(form.detectorUploadId && form.recognizerUploadId);

  const update = (field) => (event) => {
    const value = event?.currentTarget?.type === "checkbox" ? event.currentTarget.checked : event.currentTarget.value;
    setForm((current) => ({ ...current, [field]: value, accepted: field === "accepted" ? value : false }));
  };
  const chooseUse = (mode) => {
    setUsageMode(mode); setSelectedId(mode === "research" ? "noncommercial-research" : "");
    setForm((current) => ({ ...current, accepted: false }));
    setCandidateBundle(null); setError(""); setRetryBoth(false);
  };

  const selectModel = (kind) => async (file) => {
    if (!file) return;
    setUploading(kind);
    setForm((current) => ({ ...current, accepted: false }));
    if (candidateBundle) setForm(EMPTY_FORM);
    setCandidateBundle(null);
    setError("");
    setRetryBoth(false);
    try {
      const uploaded = await apiUpload(
        `/api/models/upload?kind=${kind}&filename=${encodeURIComponent(file.name)}`,
        file,
        { silent: true, timeoutMs: 30 * 60 * 1000 },
      );
      setForm((current) => ({
        ...current,
        ...(kind === "calibration" ? { calibrationFailed: false } : {}),
        [`${kind}UploadId`]: uploaded.upload_id,
        [`${kind}Sha256`]: uploaded.sha256,
        [`${kind}Name`]: uploaded.filename,
        [`${kind}Size`]: uploaded.size,
      }));
    } catch (requestError) {
      setForm((current) => ({
        ...current, ...(kind === "calibration" ? { calibrationFailed: true } : {}),
        [`${kind}UploadId`]: "", [`${kind}Sha256`]: "",
        [`${kind}Name`]: "", [`${kind}Size`]: 0,
      }));
      setError(setupErrorText(requestError, `The ${kind} file could not be read`));
    } finally {
      setUploading("");
    }
  };

  const install = async () => {
    if (!required) return;
    setInstalling(true);
    setError("");
    try {
      const next = await apiPost("/api/models/install", {
        combination_id: selected.id,
        detector_upload_id: form.detectorUploadId,
        recognizer_upload_id: form.recognizerUploadId,
        ...(form.calibrationUploadId ? { calibration_upload_id: form.calibrationUploadId } : {}),
        organization: form.organization,
        licensor: form.licensor,
        license_reference: form.licenseReference,
        license_name: form.licenseName,
        accept_responsibility: form.accepted,
      }, { silent: true, timeoutMs: 10 * 60 * 1000 });
      setPreparation(next.preparation);
      setCandidateBundle(next.bundle);
    } catch (requestError) {
      if (requestError?.code === "model_already_active") {
        setForm((current) => ({ ...current, accepted: false }));
        setError(setupErrorText(requestError, "These files are the ones already in use."));
        setRetryBoth(false);
        return;
      }
      // The same two files and licence record were already copied (for example a replacement that
      // was prepared and then cancelled). Issue #122 A12: the server returns that copy as a
      // structured candidate, so Check again prepares it without parsing any message text.
      const existing = requestError?.code === "model_bundle_exists" ? requestError.payload?.candidate_bundle : null;
      if (existing?.bundle_id) {
        setCandidateBundle(existing);
        setError("");
        setRetryBoth(false);
        return;
      }
      if (!replacing && requestError?.code === "model_library_incompatible") {
        const next = await apiGet("/api/models/status", { silent: true }).catch(() => null);
        if (next) onStatus?.(next);
        setError(setupErrorText(requestError, "These files could not be used with the saved face data."));
        return;
      }
      // Issue #122 A8: a failed check consumes the staged uploads on the server, so a retry with
      // only one new file was refused ("upload reference was already consumed"). Both files are
      // chosen again; the usage choice, licence fields are kept. Confirmation must be made again.
      setForm((current) => ({ ...EMPTY_FORM, organization: current.organization, licensor: current.licensor,
        licenseReference: current.licenseReference, licenseName: current.licenseName, accepted: false, calibrationFailed: Boolean(current.calibrationUploadId) }));
      setError(setupErrorText(requestError, "The model bundle could not be activated"));
      setRetryBoth(true);
    } finally {
      setInstalling(false);
    }
  };

  const prepareCandidate = async () => {
    if (!candidateBundle?.bundle_id) return;
    setInstalling(true);
    setError("");
    try {
      const next = await apiPost("/api/models/activation/prepare", {
        bundle_id: candidateBundle.bundle_id,
      }, { silent: true, timeoutMs: 10 * 60 * 1000 });
      setPreparation(next.preparation);
    } catch (requestError) {
      // A copy that is no longer available cannot be checked again; both files are chosen again.
      if (requestError?.payload?.retry === "choose_both_files") {
        setCandidateBundle(null);
        setForm(EMPTY_FORM);
        setRetryBoth(true);
      }
      setError(setupErrorText(requestError, "The model bundle could not be prepared again"));
    } finally {
      setInstalling(false);
    }
  };

  const activate = async () => {
    if (!preparation?.token) return;
    setInstalling(true);
    setError("");
    try {
      const next = await apiPost("/api/models/activation/execute", {
        token: preparation.token,
        operation_id: crypto.randomUUID(),
        reason: replacing ? "Administrator replaced the model files" : "Administrator confirmed model activation",
      }, { silent: true, timeoutMs: 10 * 60 * 1000 });
      setPreparation(null);
      setCandidateBundle(null);
      onStatus?.(next);
      showToast("Face recognition is ready");
      onActivated?.(next);
    } catch (requestError) {
      setPreparation(null);
      setError(setupErrorText(requestError, "The prepared model activation was refused"));
    } finally {
      setInstalling(false);
    }
  };

  const required = Boolean(selected) && !uploading && !installing && !form.calibrationFailed
    && (!form.calibrationUploadId || /^[a-f0-9]{64}$/i.test(form.calibrationSha256))
    && form.detectorUploadId && /^[a-f0-9]{64}$/i.test(form.detectorSha256)
    && form.recognizerUploadId && /^[a-f0-9]{64}$/i.test(form.recognizerSha256)
    && form.accepted
    && (selected.usage_basis !== "commercial-license" || (form.licensor && form.licenseReference))
    && (selected.usage_basis !== "permissive-license" || form.licenseName);
  const steps = replacing ? null : <SetupSteps current={1} />;
  const repairing = status?.protected;
  const title = repairing ? "Repair face recognition" : replacing ? "Replace model files" : "Set up face recognition";
  const text = repairing
    ? "Choose the original files, matching settings and usage details. Recognition stays paused until they match."
    : status?.edition === "edge"
      ? "Choose two files on this computer. Once you confirm, this library will always use these files and settings. Keep them for recovery."
      : replacing
    ? "Choose the two new model files. The current files stay active until you confirm a checked pair. Use a recognizer compatible with the saved face data."
    : "Choose the two model files on this computer. SentriFace checks, copies, and configures them for you.";
  const errorNote = error ? (
    <SfNote tone="crit" role="alert"><b>{retryBoth || selected || candidateBundle ? "Setup could not be finished. " : "This file could not be used. "}</b>
      {friendlySetupError(error)}{retryBoth && !/choose both files again/i.test(friendlySetupError(error)) ? " Choose both files again." : ""}</SfNote>
  ) : null;
  const fileStep = usageMode === "commercial" ? 3 : 2;

  if (!status?.can_configure) {
    return (
      <AdmissionGate icon={IconLock} title="The owner account is needed" text="Ask the person who set up SentriFace to sign in and choose the two model files." steps={steps}>
        <GateActions><Button variant="default" onClick={onCancel}>{cancelLabel}</Button></GateActions>
      </AdmissionGate>
    );
  }

  return (
    <AdmissionGate icon={IconFaceId} title={title} text={text} wide steps={steps} label={title}>
      {!replacing ? <ModelRecoveryActions user={user} status={status} candidateBundle={candidateBundle} onStatus={onStatus} /> : null}
      <ConfirmDialog
        opened={Boolean(preparation)}
        tone="safe"
        title="Activate this model?"
        message={repairing
          ? "Recognition will resume with the original files and settings."
          : status?.edition === "edge"
            ? "This choice is permanent for this library. Keep the original files and matching settings for recovery."
            : "Choose your model files while the library is empty. Once face embeddings are saved, this library requires the original detector and recognizer in the same embedding space. Keep both files for recovery."}
        item={{
          name: form.detectorName && form.recognizerName ? `${form.detectorName} and ${form.recognizerName}` : componentSummary(preparation?.bundle),
          detail: preparation?.expires_at ? `All checks passed · Confirm before ${new Date(preparation.expires_at).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })}` : "All checks passed",
        }}
        actionLabel="Activate model"
        busy={installing}
        onClose={() => setPreparation(null)}
        onConfirm={activate}
      />
      {!repairing && !replacing && status?.active_bundle ? (
        <SfNote tone="warn"><b>Recognition paused. </b>{status.error || "Check the model files before using recognition again."}</SfNote>
      ) : null}
      {!repairing && candidateBundle ? (
        <>
          <SfNote tone="info"><b>Model files were copied earlier. </b>They have not been activated. Check them again to continue, or choose different files.</SfNote>
          <p className="sf-gate-cap sf-cap">{componentSummary(candidateBundle)}</p>
          {errorNote}
          <GateActions align="between">
            <Button variant="default" onClick={() => { setCandidateBundle(null); setForm(EMPTY_FORM); setError(""); }}>Choose different files</Button>
            <Button loading={installing} onClick={prepareCandidate}>Check again</Button>
          </GateActions>
        </>
      ) : (
        <>
          <p className="sf-gate-label">1. How will you use SentriFace?</p>
          <div className="sf-model-cards" role="group" aria-label="How will you use SentriFace?">
            <ChoiceCard disabled={installing || Boolean(uploading)} selected={usageMode === "research"} title="Non-commercial research" description="Your model licence permits your research use." onClick={() => chooseUse("research")} />
            <ChoiceCard disabled={installing || Boolean(uploading)} selected={usageMode === "commercial"} title="Business or paid use" description="You have model files whose licence allows this use." onClick={() => chooseUse("commercial")} />
          </div>

          {usageMode === "commercial" ? (
            <>
              <p className="sf-gate-label">2. Which licence covers your model files?</p>
              <div className="sf-model-cards" data-count="2" role="group" aria-label="Which licence covers your model files?">
                {(status?.combinations?.commercial || []).map((item) => (
                  <ChoiceCard key={item.id} disabled={installing || Boolean(uploading)} selected={selectedId === item.id} title={item.name} description={item.note}
                    onClick={() => { setSelectedId(item.id); setForm((current) => ({ ...current, accepted: false })); }} />
                ))}
              </div>
            </>
          ) : null}

          {usageMode ? (
            <>
              <p className="sf-gate-label">{fileStep}. Choose the two model files on this computer</p>
              <div className="sf-rows sf-model-files">
                <ModelFileRow title="Face finder file" description="Choose a compatible ONNX detector." filename={form.detectorName} size={form.detectorSize}
                  loading={uploading === "detector"} disabled={Boolean(uploading) || installing} onSelect={selectModel("detector")} />
                <ModelFileRow title="Face matching file" description="Choose a compatible 512-dimensional ONNX recognizer." filename={form.recognizerName} size={form.recognizerSize}
                  loading={uploading === "recognizer"} disabled={Boolean(uploading) || installing} onSelect={selectModel("recognizer")} />
              </div>
              <div className="sf-rows sf-model-files">
                <ModelFileRow title="Calibration file (optional)" description="Choose a calibration JSON for this recognizer. Otherwise setup uses built-in thresholds."
                  filename={form.calibrationName} size={form.calibrationSize} accept=".json,application/json"
                  loading={uploading === "calibration"} disabled={Boolean(uploading) || installing} onSelect={selectModel("calibration")} />
                {form.calibrationName || form.calibrationFailed ? (
                  <Button variant="subtle" disabled={Boolean(uploading) || installing} onClick={() => {
                    setForm((current) => ({ ...current, calibrationUploadId: "", calibrationSha256: "", calibrationName: "", calibrationSize: 0, calibrationFailed: false, accepted: false }));
                    setError("");
                  }}>Use built-in thresholds</Button>
                ) : null}
              </div>

              {selected ? (
                <>
                  <p className="sf-gate-label">{fileStep + 1}. Licence record</p>
                  <div className="sf-model-licence">
                    <TextInput disabled={installing || Boolean(uploading)} label="Organization or owner (optional)" value={form.organization} onChange={update("organization")} placeholder="Your name or organization" />
                    {selected.usage_basis === "commercial-license" ? <TextInput disabled={installing || Boolean(uploading)} required label="Model supplier" value={form.licensor} onChange={update("licensor")} placeholder="Name on your model licence" /> : null}
                    {selected.usage_basis === "commercial-license" ? <TextInput disabled={installing || Boolean(uploading)} required label="Licence or invoice number" value={form.licenseReference} onChange={update("licenseReference")} placeholder="Your agreement, invoice, or entitlement ID" /> : null}
                    {selected.usage_basis === "permissive-license" ? <TextInput disabled={installing || Boolean(uploading)} required label="Model licence" value={form.licenseName} onChange={update("licenseName")} placeholder="For example, Apache-2.0" /> : null}
                  </div>
                  <Checkbox className="sf-model-confirm" disabled={!bothFilesChosen || Boolean(uploading) || installing || form.calibrationFailed} checked={form.accepted} onChange={update("accepted")} label="I confirm that I am allowed to use these model files and process face data for the purpose selected above." />
                </>
              ) : null}
            </>
          ) : null}
          {errorNote}
          <p className="sf-gate-cap sf-cap">Your model supplier’s licence still applies. SentriFace does not provide rights to third-party model files.</p>
          <GateActions align="between">
            <Button variant="default" onClick={onCancel} disabled={installing}>{cancelLabel}</Button>
            {selected ? <Button loading={installing} disabled={!required} onClick={install}>Prepare setup</Button> : null}
          </GateActions>
          {user?.display_name && !replacing ? <p className="sf-gate-cap sf-cap sf-model-user">Signed in as {user.display_name}</p> : null}
        </>
      )}
    </AdmissionGate>
  );
}

function ChoiceCard({ selected, title, description, disabled, onClick }) {
  return (
    <button type="button" className="sf-model-card" disabled={disabled} aria-pressed={selected} onClick={onClick}>
      <b>{title}</b>{description ? <span className="sf-cap">{description}</span> : null}
    </button>
  );
}

function ModelFileRow({ title, description, filename, size, loading, disabled, onSelect, accept = ".onnx,application/octet-stream" }) {
  // The native input is cleared after every choice, so choosing the same file again (for example
  // after a failed check consumed its upload) still uploads it.
  const resetRef = useRef(null);
  return (
    <div className="sf-r">
      <div className="sf-grow">
        <b>{title}</b>
        <div className="sf-cap">{filename ? `${filename} · ${formatBytes(size)}` : description}</div>
      </div>
      {filename ? <SfTag tone="pos" icon={IconCheck}>Chosen</SfTag> : null}
      <FileButton resetRef={resetRef} onChange={(file) => { resetRef.current?.(); onSelect(file); }} accept={accept}>
        {(props) => (
          <Button {...props} size="compact-sm" variant="default" loading={loading} disabled={disabled} aria-label={`${filename ? "Choose a different file" : "Choose file…"} for ${title}`}>
            {filename ? "Choose a different file" : "Choose file…"}
          </Button>
        )}
      </FileButton>
    </div>
  );
}

// Issue #122 A8: server and runtime messages are turned into plain sentences. Raw ONNX Runtime
// text, which includes internal file locations, is never shown.
// Issue #122 A12: model routes return a stable code with a plain message; that message is shown as
// it is. Text from anything else (a network failure, an older server) still goes through the
// pattern fallback, which never shows a path.
export function setupErrorText(error, fallback) {
  const code = String(error?.code || "");
  if (code.startsWith("model_") || code === "models_required") return { plain: true, message: error.message || fallback };
  return error?.message || fallback;
}

export function friendlySetupError(message) {
  if (message && typeof message === "object") return message.plain ? message.message : friendlySetupError(message.message);
  const text = String(message || "");
  if (/onnxruntime|protobuf|load model|invalid_graph|model file not found/i.test(text)) return "One of the files is not a usable model file. It may be damaged or incomplete.";
  if (/four-dimensional|input shape|output contract|embedding output|512-dimensional|scrfd/i.test(text)) return "These files are not a supported face finder and face matching pair.";
  if (/already consumed|reference expired|unknown or already|upload changed/i.test(text)) return "The chosen files are no longer ready for setup.";
  if (/identical model bundle already exists/i.test(text)) return "These exact files are already copied to this computer. Choose Check again.";
  if (/already active/i.test(text)) return "These files are the ones already in use.";
  if (/upload is empty|ended unexpectedly|invalid model upload length/i.test(text)) return "The file could not be read completely.";
  if (/disk space/i.test(text)) return "There is not enough free disk space to copy these files.";
  if (/must be a \.onnx file|bounded metadata/i.test(text)) return "Choose a model file that ends in .onnx.";
  if (/hash|sha-?256|checksum/i.test(text)) return "One of the files changed while it was being checked. Choose both files again.";
  if (/not found|path|staged/i.test(text)) return "One of the selected files is no longer available. Choose both files again.";
  if (/calibrat/i.test(text)) return "The calibration could not be used. Choose a valid calibration for this recognizer, or use built-in thresholds.";
  return text.replace(/(?:[A-Za-z]:\\|\/)[^\s,;]+/g, "a file on this computer") || "Check the selected files and try again.";
}

export function componentSummary(bundle) {
  const parts = [["detector", "Face finder"], ["recognizer", "Face matching"]]
    .map(([kind, label]) => bundle?.components?.[kind]?.size ? `${label} · ${formatBytes(bundle.components[kind].size)}` : null).filter(Boolean);
  return parts.length ? parts.join(" · ") : "Prepared model files";
}

export function formatBytes(value) {
  if (!Number.isFinite(value) || value <= 0) return "0 B";
  const units = ["B", "KB", "MB", "GB"];
  const exponent = Math.min(Math.floor(Math.log(value) / Math.log(1024)), units.length - 1);
  return `${(value / (1024 ** exponent)).toFixed(exponent ? 1 : 0)} ${units[exponent]}`;
}
