import { useCallback, useEffect, useRef, useState } from "react";
import { Button, Center, Checkbox, FileButton, Loader, Stack, Text, TextInput } from "@mantine/core";
import { IconCheck, IconFaceId, IconLock } from "@tabler/icons-react";

import { recognitionGuidance } from "../utils/recognitionCopy.js";
import { useApiClient } from "../hooks/useApiClient.js";
import { AdmissionGate, GateActions, SetupSteps } from "./AdmissionGate.jsx";
import { ConfirmDialog } from "./ConfirmDialog.jsx";
import { ModelRecoveryActions } from "./ModelRecoveryActions.jsx";
import { SfNote, SfTag } from "./R4Layout.jsx";

const EMPTY_FORM = {
  detectorUploadId: "",
  detectorSha256: "",
  recognizerUploadId: "",
  recognizerSha256: "",
  calibrationUploadId: "",
  calibrationFailed: false,
  calibrationSha256: "",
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
  if (status?.ready && !error) return children;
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
    } catch {
      setError("Recognition status is unavailable. Try again or restart SentriFace.");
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
  const [error, setError] = useState("");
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
      }));
    } catch (requestError) {
      setForm((current) => ({
        ...current, ...(kind === "calibration" ? { calibrationFailed: true } : {}),
        [`${kind}UploadId`]: "", [`${kind}Sha256`]: "",
      }));
      setError(recognitionGuidance(requestError?.code, "This file could not be read. Choose it again."));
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
        setError(recognitionGuidance(requestError?.code));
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
        setError(recognitionGuidance(requestError?.code));
        return;
      }
      // Issue #122 A8: a failed check consumes the staged uploads on the server, so a retry with
      // only one new file was refused ("upload reference was already consumed"). Both files are
      // chosen again; the usage choice, licence fields are kept. Confirmation must be made again.
      setForm((current) => ({ ...EMPTY_FORM, organization: current.organization, licensor: current.licensor,
        licenseReference: current.licenseReference, licenseName: current.licenseName, accepted: false, calibrationFailed: Boolean(current.calibrationUploadId) }));
      setError(recognitionGuidance(requestError?.code));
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
      setError(recognitionGuidance(requestError?.code));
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
      if (next.ready) showToast("Face recognition is ready");
      onActivated?.(next);
    } catch (requestError) {
      setPreparation(null);
      setError(recognitionGuidance(requestError?.code));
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
  const title = replacing ? "Replace recognition files" : "Set up face recognition";
  const text = replacing
    ? "Choose files that work with the faces saved in this library. The current pair stays in use until you confirm the change."
    : "Choose two files on this computer. SentriFace checks them before you confirm.";
  const errorNote = error ? (
    <SfNote tone="crit" role="alert"><b>{retryBoth || selected || candidateBundle ? "Setup could not be finished. " : "This file could not be used. "}</b>
      {error}{retryBoth && !/choose both files again/i.test(error) ? " Choose both files again." : ""}</SfNote>
  ) : null;
  const fileStep = usageMode === "commercial" ? 3 : 2;

  if (statusError) {
    return (
      <AdmissionGate icon={IconLock} title="Recognition status is unavailable" text="Sign in again. If this continues, restart SentriFace." steps={steps}>
        <GateActions><Button variant="default" onClick={onCancel}>{cancelLabel}</Button></GateActions>
      </AdmissionGate>
    );
  }
  if (!status?.can_configure) {
    return (
      <AdmissionGate icon={IconLock} title="The owner account is needed" text="Ask an administrator to sign in and check the face recognition files." steps={steps}>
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
        title="Use these recognition files?"
        message="Choose the pair while the library is empty. Once you save faces, you need both original files to use them again. Keep both files for recovery."
        item={{
          name: "Face finder and face matching files",
          detail: preparation?.expires_at ? `Files checked · Confirm before ${new Date(preparation.expires_at).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })}` : "Files checked",
        }}
        actionLabel="Use these files"
        busy={installing}
        onClose={() => setPreparation(null)}
        onConfirm={activate}
      />
      {!replacing && (status?.active_bundle || status?.lineage_required || (status?.error_code && !["models_required", "model_file_missing"].includes(status.error_code))) ? (
        <SfNote tone="warn"><b>Recognition paused. </b>{recognitionGuidance(status.error_code, "Check the original files before continuing.")}</SfNote>
      ) : null}
      {candidateBundle ? (
        <>
          <SfNote tone="info"><b>Recognition files were copied earlier. </b>Check them again to continue, or choose different files.</SfNote>
          <p className="sf-gate-cap sf-cap">Face finder and face matching files</p>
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
            <ChoiceCard disabled={installing || Boolean(uploading)} selected={usageMode === "research"} title="Non-commercial research" description="Your licence permits this research." onClick={() => chooseUse("research")} />
            <ChoiceCard disabled={installing || Boolean(uploading)} selected={usageMode === "commercial"} title="Business or paid use" description="Your licence permits this use." onClick={() => chooseUse("commercial")} />
          </div>

          {usageMode === "commercial" ? (
            <>
              <p className="sf-gate-label">2. Which licence covers these files?</p>
              <div className="sf-model-cards" data-count="2" role="group" aria-label="Which licence covers these files?">
                {(status?.combinations?.commercial || []).map((item) => (
                  <ChoiceCard key={item.id} disabled={installing || Boolean(uploading)} selected={selectedId === item.id} title={item.usage_basis === "commercial-license" ? "Supplier licence" : "Permissive licence"}
                    onClick={() => { setSelectedId(item.id); setForm((current) => ({ ...current, accepted: false })); }} />
                ))}
              </div>
            </>
          ) : null}

          {usageMode ? (
            <>
              <p className="sf-gate-label">{fileStep}. Choose the two files on this computer</p>
              <div className="sf-rows sf-model-files">
                <ModelFileRow title="Face finder file" description="Finds faces in photos." chosen={Boolean(form.detectorUploadId)}
                  loading={uploading === "detector"} disabled={Boolean(uploading) || installing} onSelect={selectModel("detector")} />
                <ModelFileRow title="Face matching file" description="Compares faces across photos." chosen={Boolean(form.recognizerUploadId)}
                  loading={uploading === "recognizer"} disabled={Boolean(uploading) || installing} onSelect={selectModel("recognizer")} />
              </div>
              <div className="sf-rows sf-model-files">
                <ModelFileRow title="Matching settings (optional)" description="Use settings for this face matching file or keep the defaults."
                  chosen={Boolean(form.calibrationUploadId)} accept=".json,application/json"
                  loading={uploading === "calibration"} disabled={Boolean(uploading) || installing} onSelect={selectModel("calibration")} />
                {form.calibrationUploadId || form.calibrationFailed ? (
                  <Button variant="subtle" disabled={Boolean(uploading) || installing} onClick={() => {
                    setForm((current) => ({ ...current, calibrationUploadId: "", calibrationSha256: "", calibrationFailed: false, accepted: false }));
                    setError("");
                  }}>Use default settings</Button>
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

function ModelFileRow({ title, description, chosen, loading, disabled, onSelect, accept = ".onnx,application/octet-stream" }) {
  // The native input is cleared after every choice, so choosing the same file again (for example
  // after a failed check consumed its upload) still uploads it.
  const resetRef = useRef(null);
  return (
    <div className="sf-r">
      <div className="sf-grow">
        <b>{title}</b>
        <div className="sf-cap">{description}</div>
      </div>
      {chosen ? <SfTag tone="pos" icon={IconCheck}>Chosen</SfTag> : null}
      <FileButton resetRef={resetRef} onChange={(file) => { resetRef.current?.(); onSelect(file); }} accept={accept}>
        {(props) => (
          <Button {...props} size="compact-sm" variant="default" loading={loading} disabled={disabled} aria-label={`${chosen ? "Choose a different file" : "Choose file…"} for ${title}`}>
            {chosen ? "Choose a different file" : "Choose file…"}
          </Button>
        )}
      </FileButton>
    </div>
  );
}
