import { useEffect, useRef, useState } from "react";
import { Button, Group, Modal, Text } from "@mantine/core";
import { IconChevronRight, IconDeviceFloppy, IconFolder, IconRefresh } from "@tabler/icons-react";
import { useApiClient } from "../hooks/useApiClient.js";
import { SfNote, SfSheetSub } from "./R4Layout.jsx";

const BACKUP_FOLDER = "SentriFace Backup";

// r4 pickFolder organization (drives, destination, selected folder) within the approved
// restricted model: only server-listed local or removable drives, the managed folder on
// that drive, no typed or network paths, and an explicit Save that the server revalidates.
export function SafetyCopyDriveSelector({ label = "Browse drives", title = "Select a safety-copy drive", onSave, onSaved, disabled, buttonProps }) {
  const { apiGet } = useApiClient();
  const request = useRef(null);
  const [opened, setOpened] = useState(false);
  const [choices, setChoices] = useState([]);
  const [selection, setSelection] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const [saving, setSaving] = useState(false);
  const selected = choices.find(choice => choice.selection_id === selection);

  useEffect(() => () => request.current?.abort(), []);

  const refresh = async () => {
    request.current?.abort();
    const controller = new AbortController();
    request.current = controller;
    setLoading(true);
    setError("");
    setSelection("");
    setChoices([]);
    try {
      const result = await apiGet("/api/recovery/destinations", { signal: controller.signal, silent: true });
      if (!controller.signal.aborted) setChoices(result.destinations);
    } catch (failure) {
      if (!controller.signal.aborted) setError(failure.message);
    } finally {
      if (!controller.signal.aborted) setLoading(false);
    }
  };
  const close = () => {
    if (saving) return;
    request.current?.abort();
    setOpened(false);
  };
  const save = async () => {
    if (!selected || saving) return;
    setSaving(true);
    setError("");
    try {
      const result = await onSave(selected.selection_id);
      if (result) {
        setOpened(false);
        onSaved(result);
      }
    } catch (failure) {
      setSelection("");
      setError(failure.message);
    } finally {
      setSaving(false);
    }
  };

  return <>
    <Button variant="default" leftSection={<IconFolder size={14} />} disabled={disabled} onClick={() => { setOpened(true); refresh(); }} {...buttonProps}>{label}</Button>
    <Modal opened={opened} onClose={close} title={title} centered size={760}
      closeOnEscape={!saving} closeOnClickOutside={!saving} withCloseButton={!saving}>
      <SfSheetSub>Pick a separate or removable drive. SentriFace saves encrypted automatic backups there.</SfSheetSub>
      <div className="sf-fpick">
        <div className="sf-fp-drives" role="radiogroup" aria-label="Connected drives">
          <div className="sf-label">Connected drives</div>
          {loading && <Text role="status" size="sm" c="dimmed" className="sf-fp-status">Looking for connected drives…</Text>}
          {!loading && !error && choices.length === 0 && (
            <Text role="status" size="sm" className="sf-fp-status">No eligible drives found. Connect a drive and refresh the list.</Text>
          )}
          {choices.map(choice => (
            <label key={choice.selection_id} className="sf-fp-drive" data-selected={choice.selection_id === selection || undefined}>
              <input type="radio" name="safety-copy-drive" value={choice.selection_id} checked={choice.selection_id === selection}
                disabled={saving} onChange={() => setSelection(choice.selection_id)} aria-label={choice.label} />
              <IconDeviceFloppy size={15} stroke={1.6} aria-hidden="true" />
              <span className="sf-fp-drive-name">{choice.label}</span>
            </label>
          ))}
          <Button size="xs" variant="subtle" color="gray" leftSection={<IconRefresh size={13} />} disabled={saving || loading} onClick={refresh} className="sf-fp-refresh">
            {error ? "Retry" : "Refresh drives"}
          </Button>
        </div>
        <div className="sf-fp-main">
          <div className="sf-label">Destination</div>
          {selected ? (
            <>
              <div className="sf-fp-crumb" aria-label="Destination folder">
                <span>{selected.label}</span><IconChevronRight size={12} aria-hidden="true" /><b>{BACKUP_FOLDER}</b>
              </div>
              <p className="sf-cap">The {BACKUP_FOLDER} folder is created on this drive when you save. SentriFace checks the drive again when you save.</p>
            </>
          ) : (
            <p className="sf-cap">Choose a drive. SentriFace uses a {BACKUP_FOLDER} folder on it, so no folder has to be typed or created by hand.</p>
          )}
          {error && <SfNote tone="crit" role="alert">{error}</SfNote>}
        </div>
      </div>
      <div className="sf-fp-foot" aria-live="polite">
        <div className="sf-cap">Selected folder</div>
        {selected ? <Text size="sm" fw={600} className="num sf-fp-path">{selected.path}</Text> : <Text size="sm" c="dimmed">None selected</Text>}
      </div>
      <Group justify="flex-end" gap={8} mt={14}>
        <Button variant="default" data-autofocus disabled={saving} onClick={close}>Cancel</Button>
        <Button disabled={!selected} loading={saving} onClick={save}>Save safety copy</Button>
      </Group>
    </Modal>
  </>;
}
