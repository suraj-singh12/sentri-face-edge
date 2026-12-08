import { useState } from "react";
import { Alert, Box, Button, Card, Group, SegmentedControl, Stack, Text, Title, useMantineColorScheme } from "@mantine/core";
import { IconKey, IconLock, IconShield } from "@tabler/icons-react";

export function PersonalSettingsPanel({ user, onChangePassword, onLock }) {
  const { colorScheme, setColorScheme } = useMantineColorScheme();
  const [locking, setLocking] = useState(false);
  const [lockError, setLockError] = useState("");
  const lock = async () => {
    setLockError("");
    setLocking(true);
    try {
      await onLock();
    } catch {
      setLockError("Could not lock SentriFace. Try again.");
      setLocking(false);
    }
  };
  return (
    <Stack gap="lg" className="personal-settings">
      <Title order={2}>General</Title>
      <section aria-label="Appearance">
        <Title order={3} size="h5" mb="sm">Appearance</Title>
        <Card withBorder className="settings-row">
          <Group justify="space-between">
            <Box><Text fw={600}>Theme</Text><Text size="sm" c="dimmed">Light, dark, or follow this computer.</Text></Box>
            <SegmentedControl aria-label="Theme" value={colorScheme} onChange={setColorScheme} data={[{ value: "light", label: "Light" }, { value: "dark", label: "Dark" }, { value: "auto", label: "System" }]} />
          </Group>
        </Card>
      </section>
      <section aria-label="Your session">
        <Title order={3} size="h5" mb="sm">Your session</Title>
        <Card withBorder className="settings-session">
          <Group justify="space-between" className="settings-row">
            <Box><Text fw={600}>Signed in as</Text><Text size="sm" c="dimmed">{[user?.display_name || user?.username, ...(user?.roles || []).map(role => role[0].toUpperCase() + role.slice(1))].filter(Boolean).join(" · ")}</Text></Box>
            <Button variant="default" leftSection={<IconKey size={14} />} onClick={onChangePassword}>Change password…</Button>
          </Group>
          <Group justify="space-between" className="settings-row">
            <Box><Text fw={600}>Lock this session</Text><Text size="sm" c="dimmed">Sign in again to open your library.</Text></Box>
            <Button variant="default" leftSection={<IconLock size={14} />} onClick={lock} loading={locking}>Lock SentriFace</Button>
          </Group>
          {lockError && <Alert color="red" role="alert">{lockError}</Alert>}
        </Card>
      </section>
      <section aria-label="Privacy">
        <Title order={3} size="h5" mb="sm">Privacy</Title>
        <Card withBorder className="settings-row"><Alert className="settings-privacy" icon={<IconShield size={16} />}>SentriFace works entirely on this computer. Photos, faces and records stay here.</Alert></Card>
      </section>
    </Stack>
  );
}
