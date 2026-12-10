import { useEffect, useState } from "react";
import { Button, Center, Loader } from "@mantine/core";
import { IconArchive } from "@tabler/icons-react";

import { useApiClient } from "../hooks/useApiClient.js";
import { useRecoveryVerification } from "../hooks/useRecoveryVerification.js";
import { recoveryAttentionText } from "../recoveryStatus.js";
import { SafetyCopyDriveSelector } from "./SafetyCopyDriveSelector.jsx";
import { AdmissionGate, GateActions, GateNotice, SetupSteps } from "./AdmissionGate.jsx";
import { RecoveryCodeDialog } from "./RecoveryCodeDialog.jsx";
import { SfNote } from "./R4Layout.jsx";

export function RecoveryGate({ user, logout, children }) {
  const { apiGet, apiPost } = useApiClient();
  const [status, setStatus] = useState(null);
  const [error, setError] = useState("");
  const [working, setWorking] = useState(false);
  const [riskAccepted, setRiskAccepted] = useState(false);
  const [recoveryCode, setRecoveryCode] = useState("");
  const [sharesDataDrive, setSharesDataDrive] = useState(false);
  const [configuredReadiness, setConfiguredReadiness] = useState(null);
  const [attempt, setAttempt] = useState(0);
  const canConfigure = (user?.capabilities || []).includes("recovery");

  useEffect(() => {
    let active = true;
    setError("");
    apiGet("/api/recovery/readiness")
      .then((readiness) => {
        if (active) setStatus(readiness);
      })
      .catch((caught) => {
        if (active) setError(caught.message);
      });
    return () => {
      active = false;
    };
  }, [attempt]);

  // #115: the first copy is verified in the background after the code is returned.
  const verification = (configuredReadiness || status)?.automatic_backup_status;
  const checkingCopy = verification === "verification-pending";
  const refreshReadiness = async (active = () => true) => {
    const readiness = await apiGet("/api/recovery/readiness", { silent: true });
    if (active()) {
      setStatus(readiness);
      setConfiguredReadiness(readiness);
    }
  };
  useRecoveryVerification(checkingCopy, refreshReadiness);

  if (!status && !error) {
    return <Center mih="100vh"><Loader /></Center>;
  }
  if (error && !status) {
    return (
      <AdmissionGate icon={IconArchive} title="Could not check your backup" text="SentriFace could not read the safety-copy status on this computer.">
        <GateNotice tone="crit" role="alert">{error}</GateNotice>
        <GateActions>
          <Button variant="default" onClick={logout}>Sign out</Button>
          <Button onClick={() => setAttempt((value) => value + 1)}>Try again</Button>
        </GateActions>
      </AdmissionGate>
    );
  }
  if ((status.ready || status.acknowledged || status.legacy_configuration) && !recoveryCode) return children;

  const onSaved = (result) => {
    setError("");
    setRecoveryCode(result.recovery_code || "");
    setSharesDataDrive(Boolean(result.destination_shares_data_drive));
    setConfiguredReadiness(result.readiness || null);
    if (!result.recovery_code && result.readiness) setStatus(result.readiness);
  };

  // #115: the code stays retrievable by the owner until saving it is confirmed.
  const recoveryCodeAction = async (saved) => {
    setWorking(true);
    setError("");
    try {
      const result = await apiPost("/api/recovery/code", { saved });
      setRecoveryCode(result.recovery_code || "");
      setConfiguredReadiness(result.readiness);
      setStatus(result.readiness);
    } catch (caught) {
      setError(caught.message);
    } finally {
      setWorking(false);
    }
  };

  const continueWithoutRecovery = async () => {
    setError("");
    setWorking(true);
    try {
      const result = await apiPost("/api/recovery/acknowledge", {
        acknowledge_risk: true,
        acknowledgement_version: status.acknowledgement_version,
      });
      setStatus(result.readiness);
    } catch (caught) {
      setError(caught.message);
    } finally {
      setWorking(false);
    }
  };

  const acknowledgeCode = () => recoveryCodeAction(true);

  if (!canConfigure) {
    return (
      <AdmissionGate icon={IconArchive} title="The owner account is needed" text="Ask the person who set up SentriFace to sign in and create a safety copy, or choose to skip it.">
        <GateActions><Button variant="default" onClick={logout}>Sign out</Button></GateActions>
      </AdmissionGate>
    );
  }

  return (
    <AdmissionGate
      wide
      icon={IconArchive}
      title="Set up a safety copy"
      text="Save an encrypted copy on a different drive so your data can be restored if this computer is lost or damaged."
      steps={<SetupSteps current={2} />}
    >
      {error ? <GateNotice tone="crit" title="Backup setup failed" role="alert">{error}</GateNotice> : null}
      {recoveryAttentionText(verification) ? (
        <GateNotice tone={checkingCopy ? "info" : "warn"} role="status">
          {recoveryAttentionText(verification)}{" "}
          {checkingCopy ? <Button size="compact-xs" variant="subtle" onClick={() => refreshReadiness().catch(() => {})}>Check status</Button> : null}
        </GateNotice>
      ) : null}
      {status.recovery_code_pending && !recoveryCode ? (
        <GateNotice tone="warn" role="status">
          You have not confirmed saving the recovery code.{" "}
          <Button size="compact-xs" variant="subtle" loading={working} onClick={() => recoveryCodeAction(false)}>Show recovery code</Button>
        </GateNotice>
      ) : null}
      <div className="sf-gate-label">Choose a connected drive</div>
      <p className="sf-cap sf-gate-cap">SentriFace keeps encrypted automatic backups in a SentriFace Backup folder on the drive you choose. A separate or removable drive is safest.</p>
      <GateActions align="between">
        <SafetyCopyDriveSelector
          onSave={(selection_id) => apiPost("/api/recovery/configure", { selection_id }, { silent: true })}
          onSaved={onSaved}
          disabled={working || checkingCopy}
        />
      </GateActions>
      <hr className="sf-gate-rule" />
      <div className="sf-gate-label">Skip the safety copy</div>
      <p className="sf-cap sf-gate-cap">If this computer is damaged, stolen, or infected, your SentriFace data may be lost permanently.</p>
      <label className="sf-check">
        <input
          type="checkbox"
          checked={riskAccepted}
          onChange={(event) => setRiskAccepted(event.currentTarget.checked)}
        />
        <span>I understand that my data may not be recoverable without a safety copy.</span>
      </label>
      <GateActions>
        <Button variant="default" onClick={logout} disabled={working}>Sign out</Button>
        <Button variant="default" loading={working} disabled={!riskAccepted} onClick={continueWithoutRecovery}>
          Skip for now
        </Button>
      </GateActions>
      <RecoveryCodeDialog
        code={recoveryCode}
        sharesDataDrive={sharesDataDrive}
        notReady={Boolean(configuredReadiness && !configuredReadiness.ready && !checkingCopy)}
        checking={checkingCopy}
        busy={working}
        onAcknowledge={acknowledgeCode}
      />
    </AdmissionGate>
  );
}

export function SameDriveWarning() {
  return (
    <SfNote tone="warn">
      <b>This folder is on the same drive as your SentriFace data. </b>If this drive fails, the safety copy is lost too. Choose a folder on a separate or removable drive in Settings when you can.
    </SfNote>
  );
}
