import { useState } from "react";
import { useApiClient } from "../hooks/useApiClient.js";
import { recoveryAttentionText, recoveryStatusText } from "../recoveryStatus.js";
import { Alert, Badge, Box, Button, Card, Group, Modal, Stack, Text, TextInput, Title } from "@mantine/core";
import { SameDriveWarning, backupFolderPlaceholder } from "../components/RecoveryGate.jsx";

export function MachineProfilePanel({ profile, onRefresh, onConfigureRecovery, canConfigureRecovery = false }) {
  const { apiPost } = useApiClient();
  const [recoveryOpen, setRecoveryOpen] = useState(false);
  const [destination, setDestination] = useState(profile?.recovery?.destination || "");
  const [recoveryCode, setRecoveryCode] = useState("");
  const [savingRecovery, setSavingRecovery] = useState(false);
  if (!profile) {
    return <Alert color="yellow" title="System details are unavailable"><Button variant="default" size="compact-sm" onClick={onRefresh}>Refresh</Button></Alert>;
  }
  const hardware = profile.hardware || {};
  const configureRecovery = async () => {
    if (!destination.trim() || savingRecovery || !canConfigureRecovery) return;
    setSavingRecovery(true);
    try {
      const result = await onConfigureRecovery(destination.trim());
      if (!result) return;
      setRecoveryCode(result.recovery_code || "");
      setRecoveryOpen(false);
    } finally {
      setSavingRecovery(false);
    }
  };
  const recoveryCodeAction = async (saved) => {
    if (!canConfigureRecovery || savingRecovery) return;
    setSavingRecovery(true);
    try {
      const result = await apiPost("/api/recovery/code", { saved });
      setRecoveryCode(result.recovery_code || "");
      if (saved) onRefresh?.();
    } finally {
      setSavingRecovery(false);
    }
  };
  return (
    <Stack gap="md">
      <Group justify="space-between" align="flex-start" className="debug-main-header">
        <Box>
          <Title order={3} size="h4">System details</Title>
          <Text size="sm" c="dimmed">Machine profile, safety copy and local protection</Text>
        </Box>
      </Group>

      <Card withBorder radius="md">
        <Group justify="space-between" align="flex-start">
          <Box>
            <Text fw={800}>Safety copy</Text>
            <Text size="sm" c="dimmed">Automatic encrypted backups to a separate or removable drive</Text>
          </Box>
          <Badge color={profile.recovery?.configured ? "teal" : "yellow"} variant="light">{profile.recovery?.configured ? "Configured" : "Action required"}</Badge>
        </Group>
        <Stack gap="xs" mt="md">
          <ProfileLine label="Destination" value={profile.recovery?.destination || "Not configured"} />
          <ProfileLine label="Destination available" value={profile.recovery?.destination_available ? "Yes" : "No"} />
          <ProfileLine label="Separate drive" value={profile.recovery?.destination ? (profile.recovery?.destination_shares_data_drive ? "No — same drive as SentriFace data" : "Yes") : "-"} />
          <ProfileLine label="Recovery kit" value={profile.recovery?.recovery_kit_present ? "Present" : "Missing"} />
          <ProfileLine label="Last usable Safety Copy" value={profile.recovery?.last_external_backup ? new Date(profile.recovery.last_external_backup).toLocaleString() : "None"} />
          <ProfileLine label="Archives on this drive" value={profile.recovery?.external_backup_count ?? 0} />
          <ProfileLine label="Recoverability" value={recoveryStatusText(profile.recovery?.recoverability)} />
          {recoveryAttentionText(profile.recovery?.automatic_backup_status) && (
            <Text size="sm" role="status">{recoveryAttentionText(profile.recovery.automatic_backup_status)}</Text>
          )}
        </Stack>
        {canConfigureRecovery && profile.recovery?.recovery_code_pending && !recoveryCode && (
          <Button mt="sm" variant="light" loading={savingRecovery} onClick={() => recoveryCodeAction(false)}>
            Show recovery code
          </Button>
        )}
        {profile.recovery?.destination_shares_data_drive ? <Box mt="md"><SameDriveWarning /></Box> : null}
        {canConfigureRecovery ? <Group mt="md"><Button variant="default" onClick={() => { setDestination(profile.recovery?.destination || ""); setRecoveryOpen(true); }}>Change safety-copy folder</Button><Text size="xs" c="dimmed">Keep your existing recovery code when changing drives.</Text></Group> : <Text size="xs" c="dimmed" mt="md">The owner account is required to change the safety copy.</Text>}
      </Card>

      <Modal opened={recoveryOpen} onClose={() => { if (!savingRecovery) setRecoveryOpen(false); }} title="Change safety-copy folder" centered closeOnClickOutside={!savingRecovery} closeOnEscape={!savingRecovery} withCloseButton={!savingRecovery}>
        <Stack>
          <Alert color="blue">Choose a folder on a separate or removable drive. SentriFace will save encrypted automatic backups there.</Alert>
          <TextInput
            label="Folder location"
            value={destination}
            onChange={(event) => setDestination(event.currentTarget.value)}
            disabled={savingRecovery}
            placeholder={backupFolderPlaceholder()}
            data-autofocus
          />
          <Group justify="flex-end"><Button variant="default" disabled={savingRecovery} onClick={() => setRecoveryOpen(false)}>Cancel</Button><Button loading={savingRecovery} disabled={!destination.trim() || !canConfigureRecovery} onClick={configureRecovery}>Save safety copy</Button></Group>
        </Stack>
      </Modal>

      <Modal opened={Boolean(recoveryCode)} onClose={() => setRecoveryCode("")} title="Save this recovery code now" centered closeOnClickOutside={false} closeOnEscape={false}>
        <Stack>
          <Alert color="red" title="This code is required after machine loss">Store it in a password manager or print it, then confirm that you saved it.</Alert>
          {profile.recovery?.destination_shares_data_drive ? <SameDriveWarning /> : null}
          <Text style={{ overflowWrap: "anywhere" }} fw={800}>{recoveryCode}</Text>
          <Button onClick={() => navigator.clipboard?.writeText(recoveryCode)}>Copy recovery code</Button>
          <Button variant="default" loading={savingRecovery} onClick={() => recoveryCodeAction(true)}>I saved the code</Button>
        </Stack>
      </Modal>

      <section aria-label="Profile">
        <Title order={3} size="h5" mb="sm">Profile</Title>
        <Card withBorder>
          <Group><Badge color="teal" variant="light">{String(profile.hardware_tier || "unknown").toUpperCase()}</Badge><Text fw={600}>Why SentriFace selected the {profile.hardware_tier || "current"} profile</Text></Group>
          <Text size="sm" c="dimmed" mt="sm">{hardware.reason || "SentriFace selected conservative settings for this machine."}</Text>
        </Card>
      </section>
      <ProfileCard title="Machine" items={[
        ["Operating system", hardware.operating_system || "Unknown"],
        ["Architecture", hardware.architecture || "Unknown"],
        ["Logical CPU threads", hardware.cpu_count ?? "Unknown"],
        ["Physical memory", hardware.memory_gb == null ? "Unavailable" : `${hardware.memory_gb} GB`],
      ]} />
      <ProfileCard title="Security enforcement" items={[
        ["Database", profile.storage_security?.database_encrypted ? "SQLCipher encrypted" : "Not encrypted"],
        ["Managed images", profile.storage_security?.managed_files_encrypted ? "AES-256-GCM" : "Not encrypted"],
        ["Managed backups", profile.storage_security?.managed_backups_encrypted ? "Encrypted" : "Not encrypted"],
        ["Persistent logs", profile.storage_security?.persistent_logs_encrypted ? "Encrypted records" : "Not encrypted"],
        ["Master key", profile.storage_security?.key_protection || "Unknown"],
        ["Server listener", profile.offline_enforcement?.loopback_only ? "IPv4 loopback only" : "Unknown"],
        ["OS network boundary", profile.offline_enforcement?.os_network_enforced
          ? `Enforced (${profile.offline_enforcement.os_network_mechanism})`
          : profile.offline_enforcement?.source_runtime_admitted
            ? `Source ONNX ${profile.offline_enforcement.real_model_running ? "running" : "admitted"} — packaged OS boundary not verified`
            : "Not verified — packaged real-model startup requires OS policy"],
        ["Application socket guard", profile.offline_enforcement?.outbound_socket_guard ? "Blocked except loopback" : "Guard unavailable"],
      ]} />
      <Group><Button variant="default" onClick={onRefresh}>Refresh</Button></Group>
    </Stack>
  );
}

function ProfileCard({ title, items, children }) {
  return <section><Title order={3} size="h5" mb="sm">{title}</Title><Card withBorder className="settings-profile-rows"><Stack gap={0}>{items.map(([label, value]) => <ProfileLine key={label} label={label} value={value} />)}</Stack>{children}</Card></section>;
}

function ProfileLine({ label, value }) {
  return <Group className="settings-profile-line" align="flex-start" wrap="nowrap"><Text size="sm" c="dimmed">{label}</Text><Text size="sm" fw={500} style={{ overflowWrap: "anywhere", minWidth: 0 }}>{value ?? "-"}</Text></Group>;
}
