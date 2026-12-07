import { useEffect, useRef, useState } from "react";
import { Alert, Button, Group, Stack, Text, TextInput } from "@mantine/core";
import { useApiClient } from "../hooks/useApiClient.js";

export function SafetyCopyFolderInput({ value, onChange, disabled = false, active = true }) {
  const { apiPost } = useApiClient();
  const [browsing, setBrowsing] = useState(false);
  const [error, setError] = useState("");
  const generation = useRef(0);
  const pending = useRef(false);
  useEffect(() => {
    return () => { generation.current += 1; };
  }, [active, disabled, value]);

  const edit = next => {
    generation.current += 1;
    onChange(next);
  };
  const browse = async () => {
    if (pending.current || disabled || !active) return;
    pending.current = true;
    const request = ++generation.current;
    setBrowsing(true);
    setError("");
    try {
      const result = await apiPost("/api/recovery/select-folder", {}, { silent: true, timeoutMs: 310_000 });
      if (request === generation.current && !result.cancelled && result.destination) onChange(result.destination);
    } catch (failure) {
      if (request === generation.current) setError(failure.message || "Browse is unavailable. Type a folder location instead.");
    } finally {
      pending.current = false;
      setBrowsing(false);
    }
  };
  return (
    <Stack gap="xs">
      <Group align="flex-end" wrap="nowrap">
        <TextInput className="safety-folder-location" label="Folder location" value={value} onChange={event => edit(event.currentTarget.value)} disabled={disabled} placeholder="Type a folder location" style={{ flex: 1, minWidth: 0 }} />
        <Button variant="default" onClick={browse} loading={browsing} disabled={disabled || !active}>Browse…</Button>
      </Group>
      <Text size="xs" c="dimmed">Choose a folder on a separate or removable drive. Save applies the destination and issues a new recovery code.</Text>
      {browsing ? <Text size="xs" role="status">Complete or cancel the native folder dialog. You can also type a location.</Text> : null}
      {error ? <Alert color="orange" role="alert">{error}</Alert> : null}
    </Stack>
  );
}
