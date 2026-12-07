import { useEffect, useRef, useState } from "react";
import { Alert, Button, Group, Modal, Radio, Stack, Text } from "@mantine/core";
import { useApiClient } from "../hooks/useApiClient.js";

export function SafetyCopyDriveSelector({ label = "Browse drives", title = "Select a safety-copy drive", onSave, onSaved, disabled }) {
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
    <Button variant="default" disabled={disabled} onClick={() => { setOpened(true); refresh(); }}>{label}</Button>
    <Modal opened={opened} onClose={close} title={title} centered
      closeOnEscape={!saving} closeOnClickOutside={!saving} withCloseButton={!saving}>
      <Stack gap="sm">
        <Text size="sm" c="dimmed">Choose a local or removable drive for automatic encrypted backups.</Text>
        {loading && <Text role="status" size="sm">Looking for connected drives…</Text>}
        {error && <Alert color="red" role="alert">{error}</Alert>}
        {!loading && !error && choices.length === 0 && (
          <Text role="status" size="sm">No eligible drives found. Connect a drive and refresh the list.</Text>
        )}
        {choices.length > 0 && (
          <Radio.Group label="Connected drives" value={selection} onChange={setSelection}>
            <Stack gap="xs" mt="xs">{choices.map(choice => (
              <Radio key={choice.selection_id} value={choice.selection_id} label={choice.label} disabled={saving} />
            ))}</Stack>
          </Radio.Group>
        )}
        {selected && <div aria-live="polite">
          <Text size="sm" fw={600}>Backup destination</Text>
          <Text size="sm" style={{ overflowWrap: "anywhere" }}>{selected.path}</Text>
        </div>}
        <Group justify="space-between">
          <Button variant="subtle" disabled={saving || loading} onClick={refresh}>{error ? "Retry" : "Refresh drives"}</Button>
          <Group gap="xs">
            <Button variant="default" data-autofocus disabled={saving} onClick={close}>Cancel</Button>
            <Button disabled={!selected} loading={saving} onClick={save}>Save safety copy</Button>
          </Group>
        </Group>
      </Stack>
    </Modal>
  </>;
}
