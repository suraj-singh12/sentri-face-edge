import { useState } from "react";
import { Alert, Badge, Button, Card, Code, CopyButton, Group, Stack, Text, Textarea, Title } from "@mantine/core";
import { IconKey, IconRefresh, IconShieldCheck } from "@tabler/icons-react";

export function LicensePanel({ license, canActivate = false }) {
  const [token, setToken] = useState("");
  const status = license?.status;
  const licensed = Boolean(status?.licensed);
  const enforced = Boolean(status?.enforced);

  const activate = async () => {
    if (!token.trim()) return;
    try {
      await license.activate(token.trim());
      setToken("");
    } catch { /* The activation panel shows the authority’s response. */ }
  };

  return (
    <Stack gap="md" className="license-panel">
      <div>
        <Title order={2}>License & activation</Title>
        <Text size="sm" c="dimmed" mt={4}>SentriFace checks your license on this computer.</Text>
      </div>
      <Card withBorder radius="md" p="lg">
        <Group justify="space-between" align="flex-start">
          <div>
            <Title order={3} size="h5">SentriFace license</Title>
            <Text size="sm" c="dimmed" mt={4}>{enforced && !licensed ? "Send the Machine ID to your supplier to request a license for this computer." : "Activation status for this computer."}</Text>
          </div>
          {!(enforced && !licensed) && <Badge color={licensed ? "teal" : "gray"} variant="light">
            {license?.loading ? "Checking…" : licensed ? "Activated" : status ? "Activation is not required" : "Status unavailable"}
          </Badge>}
        </Group>
        {license?.error ? <Alert color="red" mt="md">{license.error}</Alert> : null}
        {status?.message && <Alert role={enforced && !licensed ? "alert" : undefined}
          title={enforced && !licensed ? "Activation required" : undefined}
          color={licensed ? "teal" : enforced ? "orange" : "blue"} icon={licensed ? <IconShieldCheck size={18} /> : <IconKey size={18} />} mt="md">{status.message}</Alert>}
        {status?.machine_id ? (
          <Stack gap={4} mt="md">
            <Text size="sm" fw={700}>Machine ID</Text>
            <Group align="center" wrap="wrap">
              <Code block>{status.machine_id}</Code>
              <CopyButton value={status.machine_id}>{({ copied, copy }) => <Button variant="default" size="compact-sm" onClick={copy}>{copied ? "Copied" : "Copy Machine ID"}</Button>}</CopyButton>
            </Group>
          </Stack>
        ) : null}
        {status?.license ? (
          <Stack gap={3} mt="md">
            <Text size="sm"><b>Edition:</b> {status.license.edition}</Text>
            <Text size="sm"><b>Type:</b> {status.license.license_type}</Text>
          </Stack>
        ) : null}
        {status?.license?.license_id && <details className="settings-disclosure">
          <summary>License details</summary>
          <Text size="sm">License ID <Code>{status.license.license_id}</Code></Text>
        </details>}
        {enforced && !licensed && canActivate ? (
          <Stack mt="md">
            <Textarea
              label="Offline license"
              description="Paste the complete license issued for this computer."
              value={token}
              onChange={(event) => setToken(event.currentTarget.value)}
              minRows={4}
              maxLength={16384}
              autosize
            />
            <Group justify="flex-end">
              <Button variant="default" leftSection={<IconRefresh size={16} />} onClick={license.refresh}>Refresh</Button>
              <Button leftSection={<IconKey size={16} />} loading={license.activating} disabled={!token.trim()} onClick={activate}>Activate</Button>
            </Group>
          </Stack>
        ) : enforced && !licensed ? (
          <Alert color="yellow" mt="md">An administrator must activate this installation. Backup, restore, integrity recovery, and support remain available.</Alert>
        ) : null}
      </Card>
    </Stack>
  );
}
