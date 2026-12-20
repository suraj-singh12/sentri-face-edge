import { useCallback, useEffect, useRef, useState } from "react";
import { Button, Center, Checkbox, FileButton, Loader, Modal, Stack, Text, TextInput } from "@mantine/core";
import { IconFaceId, IconLock } from "@tabler/icons-react";

import { recognitionGuidance, verifiedRecognitionChange } from "../utils/recognitionCopy.js";
import { useApiClient } from "../hooks/useApiClient.js";
import { AdmissionGate, GateActions, SetupSteps } from "./AdmissionGate.jsx";
import { ConfirmDialog } from "./ConfirmDialog.jsx";
import { ModelRecoveryActions } from "./ModelRecoveryActions.jsx";
import { SfNote } from "./R4Layout.jsx";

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
      const next = await apiGet("/api/models/status", { silent: true, dedupe: false });
      setStatus(next);
      setError("");
      return next;
    } catch {
      setError("Recognition status is unavailable. Try again or restart SentriFace.");
    } finally {
      setLoading(false);
    }
  }, [apiGet]);
  useEffect(() => { refresh(); }, [refresh]);
  return { status, setStatus, loading, refresh, error };
}

const REQUEST = { silent: true, timeoutMs: 10 * 60 * 1000 };
const EMPTY_DETAILS = { organization: "", licensor: "", licenseReference: "", licenseName: "" };

export function ModelSetup({ user, status, statusError = "", onStatus, onCancel, cancelLabel = "Cancel", replacing = false, onActivated, onBusy }) {
  const { apiGet, apiPost, apiUpload, showToast } = useApiClient();
  const repairing = Boolean(status?.protected);
  const permanent = status?.edition === "edge";
  const [files, setFiles] = useState([]);
  const [settings, setSettings] = useState(null);
  const [advanced, setAdvanced] = useState(false);
  const [help, setHelp] = useState(false);
  const [purpose, setPurpose] = useState("");
  const [licence, setLicence] = useState("");
  const [details, setDetails] = useState(EMPTY_DETAILS);
  const [accepted, setAccepted] = useState(false);
  const [progress, setProgress] = useState("");
  const [error, setError] = useState("");
  const [preparation, setPreparation] = useState(null);
  const [cancelled, setCancelled] = useState(false);
  const [candidate, setCandidate] = useState(() =>
    replacing || repairing ? null : status?.candidate_bundles?.[0] || null);
  const checkButton = useRef(null);
  const busy = Boolean(progress);
  useEffect(() => { onBusy?.(busy); }, [busy, onBusy]);
  const selected = status?.combinations?.[purpose]?.find((choice) => choice.id === licence);
  const supplier = selected?.usage_basis === "commercial-license";
  const permissive = selected?.usage_basis === "permissive-license";
  const canCheck = files.length === 2 && selected && accepted
    && (!supplier || (details.licensor.trim() && details.licenseReference.trim()))
    && (!permissive || details.licenseName.trim());

  function edit() {
    setAccepted(false);
    setCancelled(false);
    setCandidate(null);
    setError("");
  }

  function chooseFiles(selection) {
    if (!selection.length) return;
    edit();
    if (selection.length > 2 || selection.some((file) => !/\.onnx$/i.test(file.name) || !file.size)) {
      setError("Choose the two model files supplied for face recognition. Your previous selection is unchanged.");
      return;
    }
    setFiles(files.length === 1 && selection.length === 1 ? [...files, ...selection] : selection);
  }

  function updateDetail(key) {
    return (event) => {
      edit();
      setDetails({ ...details, [key]: event.currentTarget.value });
    };
  }

  async function upload(file, kind) {
    const response = await apiUpload(
      `/api/models/upload?kind=${kind}&filename=${encodeURIComponent(file.name)}`,
      file, { silent: true, timeoutMs: 30 * 60 * 1000 },
    );
    return response.upload_id;
  }

  async function checkFiles() {
    if (busy || (!candidate && !canCheck)) return;
    setProgress("Checking files…");
    setCancelled(false);
    setError("");
    try {
      if (candidate) {
        const next = await apiPost("/api/models/activation/prepare", { bundle_id: candidate.bundle_id }, REQUEST);
        setPreparation(next.preparation);
        return;
      }
      // Keep the local File objects for retry. Upload references can expire or be
      // consumed by preparation and must never be reused as fresh selections.
      const ids = [];
      for (const file of files) ids.push(await upload(file, "model"));
      const next = await apiPost("/api/models/install", {
        combination_id: selected.id,
        model_upload_ids: ids,
        ...(settings ? { calibration_upload_id: await upload(settings, "calibration") } : {}),
        organization: details.organization,
        ...(supplier ? { licensor: details.licensor, license_reference: details.licenseReference } : {}),
        ...(permissive ? { license_name: details.licenseName } : {}),
        accept_responsibility: accepted,
      }, REQUEST);
      setCandidate(next.bundle);
      setPreparation(next.preparation);
    } catch (failure) {
      const existing = failure.code === "model_bundle_exists" ? failure.payload?.candidate_bundle : null;
      if (existing?.bundle_id) {
        setCandidate(existing);
        setError("These files were copied earlier. Choose Check again to continue.");
        return;
      }
      if (failure.code === "model_duplicate") {
        setFiles(files.slice(0, 1));
        setAccepted(false);
      }
      if (failure.code === "model_calibration_failed") setAdvanced(true);
      if (candidate && failure.payload?.retry === "choose_both_files") setCandidate(null);
      // A recheck must retain the original settings and declaration. Only the
      // install response can identify a newly copied pair for verification.
      if (!replacing && !candidate && failure.code === "model_library_incompatible" && failure.payload?.candidate_bundle?.bundle_id) {
        setCandidate(failure.payload.candidate_bundle);
      }
      setError(recognitionGuidance(failure.code));
    } finally {
      setProgress("");
    }
  }

  function closeConfirmation(wasCancelled = false) {
    setCancelled(wasCancelled);
    setPreparation(null);
    requestAnimationFrame(() => checkButton.current?.focus());
  }

  async function activate() {
    if (!preparation?.token) return;
    setProgress(replacing ? "Changing files…" : "Starting face recognition…");
    const operationId = crypto.randomUUID();
    try {
      const { result } = await apiPost("/api/models/activation/execute", {
        token: preparation.token, operation_id: operationId,
        reason: replacing ? "Administrator replaced the model files" : "Administrator confirmed model activation",
      }, REQUEST);
      const next = await apiGet("/api/models/status", { silent: true, dedupe: false });
      if (!verifiedRecognitionChange(preparation, operationId, result, next)) {
        setError("We couldn’t confirm which files are in use. Restart SentriFace to check.");
        return;
      }
      showToast("Face recognition is ready");
      onStatus?.(next);
      onActivated?.(next);
    } catch (failure) {
      setError(failure.payload?.committed === false
        ? recognitionGuidance(failure.code)
        : "We couldn’t confirm the change. Restart SentriFace to check.");
    } finally {
      setProgress("");
      closeConfirmation();
    }
  }

  const steps = replacing ? null : <SetupSteps current={1} />;
  if (statusError || !status?.can_configure) {
    return (
      <AdmissionGate icon={IconLock} steps={steps}
        title={statusError ? "Recognition status is unavailable" : "The owner account is needed"}
        text={statusError ? "Sign in again. If this continues, restart SentriFace." : "Ask an administrator to sign in and check the face recognition files."}>
        <GateActions><Button variant="default" onClick={onCancel}>{cancelLabel}</Button></GateActions>
      </AdmissionGate>
    );
  }

  const title = repairing ? "Repair face recognition" : replacing ? "Change recognition files" : "Set up face recognition";
  const text = repairing ? "Use the original files, settings and licence details to get recognition working again."
    : replacing ? "Your current files stay in use until you confirm the change."
      : "SentriFace helps you find people in photos. You decide which matches to confirm.";
  const paused = !replacing && !repairing && (status.active_bundle || status.lineage_required
    || (status.error_code && !["models_required", "model_file_missing"].includes(status.error_code)));
  const summary = files.length === 1 ? "1 of 2 files selected" : "2 files selected";
  return (
    <AdmissionGate icon={IconFaceId} title={title} text={text} wide steps={steps}>
      {paused ? <SfNote tone="warn"><b>Recognition paused. </b>{recognitionGuidance(status.error_code)}</SfNote> : null}
      {candidate && !files.length ? (
        <SfNote tone="info">Recognition files were copied earlier. Check them again or choose a different pair.</SfNote>
      ) : (
        <>
          <div className="sf-model-heading">
            <b>{files.length === 2 ? "Selected models" : "What you’ll need"}</b>
            <Button variant="subtle" size="compact-sm" onClick={() => setHelp(true)}>I need help</Button>
          </div>
          {files.length === 0 ? <p className="sf-gate-text">Choose the two model files your provider sent you. You can select both at once.</p> : null}
          <div className="sf-rows sf-model-files">
            <div className="sf-r">
              <div className="sf-grow" role="status">
                <b>{files.length ? summary : "Face recognition models"}</b>
                {files.length === 1 ? <div className="sf-cap">Add the other file to continue.</div> : null}
              </div>
              <FileChoice multiple primary={files.length < 2} accept=".onnx" disabled={busy} onSelect={chooseFiles}
                label={files.length === 2 ? "Change…" : files.length ? "Add file…" : "Choose models…"} />
            </div>
          </div>
          <div className="sf-model-advanced">
            <button type="button" className="sf-model-disclosure" aria-expanded={advanced} disabled={busy}
              onClick={() => setAdvanced(!advanced)}>Advanced options</button>
            {settings && !advanced ? <span className="sf-cap">Matching settings selected</span> : null}
            {advanced ? (
              <div className="sf-r">
                <div className="sf-grow">
                  <b>Matching settings</b>
                  <div className="sf-cap">{settings ? "Settings selected" : "Use the defaults unless your supplier included a settings file."}</div>
                </div>
                {settings ? <Button variant="default" size="compact-sm" disabled={busy} onClick={() => {
                  edit(); setSettings(null);
                }}>Use default settings</Button> : (
                  <FileChoice accept=".json" disabled={busy} label="Choose settings…" onSelect={(file) => {
                    if (file) { edit(); setSettings(file); }
                  }} />
                )}
              </div>
            ) : null}
          </div>
          {files.length === 2 ? (
            <>
              <p className="sf-model-heading"><b>How will you use SentriFace?</b></p>
              <div className="sf-model-cards" role="group" aria-label="How will you use SentriFace?">
                {["research", "commercial"].map((mode) => (
                  <ChoiceCard key={mode} disabled={busy} selected={purpose === mode}
                    title={mode === "research" ? "Non-commercial research" : "Business or paid use"}
                    onClick={() => {
                      edit();
                      setPurpose(mode);
                      setLicence(mode === "research" ? status.combinations.research[0].id : "");
                    }} />
                ))}
              </div>
              {purpose === "commercial" ? (
                <>
                  <p className="sf-model-heading"><b>Which licence covers these files?</b></p>
                  <div className="sf-model-cards" role="group" aria-label="Which licence covers these files?">
                    {status.combinations.commercial.map((item) => (
                      <ChoiceCard key={item.id} disabled={busy} selected={licence === item.id}
                        title={item.usage_basis === "commercial-license" ? "Supplier licence" : "Permissive licence"}
                        onClick={() => { edit(); setLicence(item.id); }} />
                    ))}
                  </div>
                </>
              ) : null}
              {selected ? (
                <>
                  {purpose === "research" ? <SfNote tone="warn">Non-commercial research only. Business or paid use is prohibited.</SfNote> : null}
                  <div className="sf-model-licence">
                    {supplier ? <TextInput disabled={busy} required label="Model supplier" value={details.licensor} onChange={updateDetail("licensor")} /> : null}
                    {supplier ? <TextInput disabled={busy} required label="Licence or invoice number" value={details.licenseReference} onChange={updateDetail("licenseReference")} /> : null}
                    {permissive ? <TextInput disabled={busy} required label="Model licence" value={details.licenseName} onChange={updateDetail("licenseName")} /> : null}
                    <TextInput disabled={busy} label="Organization or owner (optional)" value={details.organization} onChange={updateDetail("organization")} />
                  </div>
                  <Checkbox className="sf-model-confirm" checked={accepted} disabled={busy} onChange={(event) => {
                    setCandidate(null);
                    setAccepted(event.currentTarget.checked);
                  }} label="I confirm that I am allowed to use these model files and process face data for the purpose selected above." />
                  <p className="sf-gate-cap sf-cap">Your model supplier’s licence still applies. SentriFace does not provide rights to third-party model files.</p>
                </>
              ) : null}
            </>
          ) : null}
        </>
      )}
      {permanent && !repairing ? <SfNote tone="warn">This library will always use these files and settings. Keep the originals for recovery.</SfNote> : null}
      {cancelled && candidate ? <SfNote tone="info" role="status">Cancelled. Your files are still selected. Choose Check again to continue.</SfNote> : null}
      {error ? <SfNote tone="crit" role="alert">{error}</SfNote> : null}
      {progress && !preparation ? <Text size="sm" role="status">{progress}</Text> : null}
      <GateActions align="between">
        <Button variant="default" onClick={onCancel} disabled={busy}>{cancelLabel}</Button>
        {candidate && !files.length ? <Button variant="default" disabled={busy} onClick={edit}>Choose different files</Button> : null}
        {files.length === 2 || candidate ? (
          <Button ref={checkButton} loading={busy} disabled={!candidate && !canCheck} onClick={checkFiles}>
            {candidate ? "Check again" : "Check files"}
          </Button>
        ) : null}
      </GateActions>
      {!replacing ? (
        <div className="sf-model-recovery">
          <ModelRecoveryActions user={user} status={status} candidateBundle={candidate} onStatus={onStatus} disabled={busy} />
        </div>
      ) : null}
      <Modal opened={help} onClose={() => setHelp(false)} title="Where do I find the files?" centered size={440}>
        <Stack gap="sm">
          <Text size="sm">Ask the person who provided SentriFace for the two face recognition models and permission to use them.</Text>
          <Text size="sm">Save both files on this computer. Choose both together, or choose one and then add the other.</Text>
          <Text size="sm">If you’re restoring a library, use the original files and settings. For help, email support@sentriface.in.</Text>
          <GateActions><Button onClick={() => setHelp(false)}>Done</Button></GateActions>
        </Stack>
      </Modal>
      <ConfirmDialog opened={Boolean(preparation)} tone="safe" returnFocus={false}
        title={repairing ? "Restore face recognition?" : replacing ? "Change recognition files?" : "Turn on face recognition?"}
        message={repairing ? "Recognition will resume with the original files and settings."
          : permanent ? "These files and settings will be permanent for this library. Keep the originals for recovery."
            : "Once you save faces, you need both original files to use them again. Keep both files for recovery."}
        actionLabel={repairing ? "Restore" : replacing ? "Change files" : "Turn on"}
        onClose={() => closeConfirmation(true)} onConfirm={activate}>
        {progress ? <Text role="status" size="sm">{progress}</Text> : null}
      </ConfirmDialog>
    </AdmissionGate>
  );
}

function ChoiceCard({ selected, title, disabled, onClick }) {
  return (
    <button type="button" className="sf-model-card" disabled={disabled} aria-pressed={selected} onClick={onClick}>
      <b>{title}</b>
    </button>
  );
}

function FileChoice({ label, multiple = false, primary = false, accept, disabled, onSelect }) {
  const resetRef = useRef(null);
  return (
    <FileButton resetRef={resetRef} multiple={multiple} accept={accept} onChange={(selection) => {
      resetRef.current?.();
      onSelect(selection);
    }}>
      {(props) => <Button {...props} size="sm" variant={primary ? "filled" : "default"} disabled={disabled}>{label}</Button>}
    </FileButton>
  );
}
