import { useState } from "react";
import { Button, Group, Modal, Select, Stack, Text, TextInput } from "@mantine/core";
import { useApiClient } from "../hooks/useApiClient.js";
import { restoreBackupAndReload } from "../hooks/useAppData.js";
import { formatBackupDateTime } from "../utils.js";
import { RestoreBackupDialog } from "./RestoreBackupDialog.jsx";
import { SfNote } from "./R4Layout.jsx";

export function ModelRecoveryActions({ user, status, candidateBundle, onStatus }) {
  const { apiGet, apiPost } = useApiClient();
  const [panel, setPanel] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [backups, setBackups] = useState([]);
  const [restore, setRestore] = useState(null);
  const [bundleId, setBundleId] = useState("");
  const [details, setDetails] = useState(null);
  const [verifiedSpace, setVerifiedSpace] = useState("");
  const [verifiedInventory, setVerifiedInventory] = useState("");
  const [evidence, setEvidence] = useState("");
  const capabilities = user?.capabilities || [];
  const canRestore = capabilities.includes("database_restore") && capabilities.includes("backups");
  const activeId = status?.active_bundle?.active_bundle_id;
  const selectedId = candidateBundle?.bundle_id;
  const candidates = [];
  if (selectedId && selectedId !== activeId) {
    candidates.push({ value: selectedId, label: "Selected copied model files" });
  }
  if (activeId) candidates.push({ value: activeId, label: "Active model files" });
  const canBind = status?.lineage_required && status?.can_configure && candidates.length > 0;

  const run = async (action) => {
    setError("");
    setBusy(true);
    try { await action(); }
    catch (failure) { setError(failure?.message || "The recovery action could not be completed."); }
    finally { setBusy(false); }
  };
  const openBackups = () => {
    setPanel("backups");
    run(async () => {
      const response = await apiGet("/api/backups", { silent: true });
      setBackups((response.backups || []).filter((item) => item.complete && item.verified && item.restorable && item.portable));
    });
  };
  const inspect = () => run(async () => {
    setDetails(null);
    setDetails(await apiGet(`/api/models/lineage?bundle_id=${encodeURIComponent(bundleId)}`, { silent: true }));
  });
  const bind = () => run(async () => {
    const next = await apiPost("/api/models/lineage", {
      bundle_id: bundleId, space_id: verifiedSpace.trim(), inventory: verifiedInventory.trim(),
      evidence_reference: evidence.trim(),
    }, { silent: true });
    setPanel("");
    setDetails(null);
    setVerifiedSpace("");
    setVerifiedInventory("");
    setEvidence("");
    onStatus(next);
  });
  if (!canRestore && !canBind) return null;
  return (
    <>
      <Group>
        {canRestore ? <Button variant="default" onClick={openBackups}>Restore from a backup…</Button> : null}
        {canBind ? <Button variant="default" onClick={() => {
          setError(""); setBundleId(candidates[0].value); setPanel("lineage"); setDetails(null);
          setVerifiedSpace(""); setVerifiedInventory(""); setEvidence("");
        }}>Verify original model files…</Button> : null}
      </Group>
      <Modal opened={panel === "backups"} onClose={() => setPanel("")} title="Backups & restore" closeOnEscape={!busy} closeOnClickOutside={!busy} withCloseButton={!busy}>
        <Stack>
          {error ? <SfNote role="alert" tone="crit">{error}</SfNote> : null}
          {busy ? <Text>Checking saved backups…</Text> : null}
          {!busy && !error && !backups.length ? <Text>No verified backups are available.</Text> : null}
          {backups.map((backup) => (
            <Button key={backup.backup_id} variant="default" disabled={busy} onClick={() => {
              setRestore(backup); setPanel("");
            }}>
              {backup.reason?.startsWith("before-restore-") ? "Safety backup" : "Backup"} · {formatBackupDateTime(backup.created_at)}
            </Button>
          ))}
        </Stack>
      </Modal>
      <RestoreBackupDialog opened={Boolean(restore)} busy={busy}
        item={restore ? { name: "Verified backup", detail: formatBackupDateTime(restore.created_at) } : null}
        onClose={() => setRestore(null)}
        onConfirm={async () => {
          setBusy(true);
          try { await restoreBackupAndReload(apiPost, restore.backup_id); }
          finally { setBusy(false); }
        }} />
      <Modal opened={panel === "lineage"} onClose={() => setPanel("")} title="Verify original model files"
        size="lg" closeOnEscape={!busy} closeOnClickOutside={!busy} withCloseButton={!busy}>
        <Stack>
          <Text size="sm">Use a verified record of the model files and face data from this library. If the origin is unknown, keep recognition paused.</Text>
          <Select label="Model files" data={candidates} value={bundleId} disabled={busy} allowDeselect={false}
            onChange={(value) => {
              setBundleId(value); setDetails(null); setVerifiedSpace(""); setVerifiedInventory(""); setError("");
            }} />
          <Button variant="default" loading={busy && !details} onClick={inspect}>Check file identities</Button>
          {details ? (
            <>
              <Text size="xs" style={{ overflowWrap: "anywhere" }}>Current model space {details.space_id}</Text>
              <Text size="xs" style={{ overflowWrap: "anywhere" }}>Current library inventory {details.inventory}</Text>
              <TextInput label="Verified original model space" value={verifiedSpace} maxLength={64} disabled={busy} onChange={(event) => setVerifiedSpace(event.currentTarget.value)} />
              <TextInput label="Verified library inventory" value={verifiedInventory} maxLength={64} disabled={busy} onChange={(event) => setVerifiedInventory(event.currentTarget.value)} />
              <TextInput label="Evidence reference" value={evidence} maxLength={240} disabled={busy} onChange={(event) => setEvidence(event.currentTarget.value)} />
              <Button loading={busy} disabled={verifiedSpace.trim() !== details.space_id
                || verifiedInventory.trim() !== details.inventory || !evidence.trim()} onClick={bind}>Record verified identity</Button>
            </>
          ) : null}
          {error ? <SfNote role="alert" tone="crit">{error}</SfNote> : null}
        </Stack>
      </Modal>
    </>
  );
}
