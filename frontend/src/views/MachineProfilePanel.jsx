import { useState } from "react";
import { Alert, Badge, Box, Button, Card, Group, Modal, Stack, Text, Title } from "@mantine/core";
import { SameDriveWarning } from "../components/RecoveryGate.jsx";
import { SafetyCopyDriveSelector } from "../components/SafetyCopyDriveSelector.jsx";

export function MachineProfilePanel({ profile, onRefresh, onConfigureRecovery, canConfigureRecovery = false }) {
  const [recoveryCode, setRecoveryCode] = useState("");
  if (!profile) {
    return <Alert color="yellow" title="System details are unavailable"><Button variant="default" size="compact-sm" onClick={onRefresh}>Refresh</Button></Alert>;
  }
  const hardware = profile.hardware || {};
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
            <Title order={3} size="h5">Safety Copy</Title>
            <Text size="sm" c="dimmed">Automatic encrypted backups to a separate or removable drive</Text>
          </Box>
          <Badge color={profile.recovery_readiness?.ready ? "teal" : "yellow"} variant="light">{profile.recovery_readiness?.ready ? "Drive ready" : profile.recovery?.configured ? "Check the destination" : "Setup needed"}</Badge>
        </Group>
        <Stack gap="xs" mt="md">
          <ProfileLine label="Destination" value={profile.recovery?.destination || "Not configured"} />
          <ProfileLine label="Destination available" value={profile.recovery?.destination_available ? "Yes" : "No"} />
          <ProfileLine label="Separate drive" value={profile.recovery?.destination ? (profile.recovery?.destination_shares_data_drive ? "No — same drive as SentriFace data" : "Yes") : "-"} />
          <ProfileLine label="Recovery kit" value={profile.recovery?.recovery_kit_present ? "Present" : "Missing"} />
          <ProfileLine label="Last external backup" value={profile.recovery?.last_external_backup ? new Date(profile.recovery.last_external_backup).toLocaleString() : "None"} />
          <ProfileLine label="Retained external backups" value={`${profile.recovery?.external_backup_count || 0} / ${profile.recovery?.external_retention_limit || 10}`} />
        </Stack>
        {profile.recovery?.destination_shares_data_drive ? <Box mt="md"><SameDriveWarning /></Box> : null}
        {canConfigureRecovery ? <Group mt="md">
          <SafetyCopyDriveSelector label="Change safety-copy folder" title="Change safety-copy folder"
            onSave={onConfigureRecovery} onSaved={result => setRecoveryCode(result.recovery_code || "")} />
          <Text size="xs" c="dimmed">Saving issues a new recovery code, shown once.</Text>
        </Group> : <Text size="xs" c="dimmed" mt="md">The owner account is required to change the safety copy.</Text>}
      </Card>

      <Modal opened={Boolean(recoveryCode)} onClose={() => setRecoveryCode("")} title="Save this recovery code now" centered closeOnClickOutside={false} closeOnEscape={false}>
        <Stack>
          <Alert color="orange" title="You need this code to restore after machine loss">Store it in a password manager or print it. SentriFace will not display it again.</Alert>
          {profile.recovery?.destination_shares_data_drive ? <SameDriveWarning /> : null}
          <Text style={{ overflowWrap: "anywhere" }} fw={800}>{recoveryCode}</Text>
          <Group justify="flex-end">
            <Button variant="default" onClick={() => navigator.clipboard?.writeText(recoveryCode)}>Copy recovery code</Button>
            <Button onClick={() => setRecoveryCode("")}>I saved the code</Button>
          </Group>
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
