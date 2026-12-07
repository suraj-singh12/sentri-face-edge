import { useEffect, useState } from "react";
import {
  Alert,
  Box,
  Button,
  Card,
  Center,
  Checkbox,
  Code,
  Group,
  Loader,
  Paper,
  SimpleGrid,
  Stack,
  Text,
  TextInput,
  ThemeIcon,
  Title,
} from "@mantine/core";
import { IconAlertTriangle, IconCopy, IconLifebuoy } from "@tabler/icons-react";

import { useRecoveryVerification } from "../hooks/useRecoveryVerification.js";
import { recoveryAttentionText } from "../recoveryStatus.js";

import { useApiClient } from "../hooks/useApiClient.js";

export function RecoveryGate({ user, logout, children }) {
  const { apiGet, apiPost } = useApiClient();
  const [status, setStatus] = useState(null);
  const [error, setError] = useState("");
  const [destination, setDestination] = useState("");
  const [working, setWorking] = useState(false);
  const [riskAccepted, setRiskAccepted] = useState(false);
  const [recoveryCode, setRecoveryCode] = useState("");
  const [sharesDataDrive, setSharesDataDrive] = useState(false);
  const [configuredReadiness, setConfiguredReadiness] = useState(null);
  const [destinations, setDestinations] = useState([]);
  const canConfigure = (user?.capabilities || []).includes("recovery");

  useEffect(() => {
    let active = true;
    apiGet("/api/recovery/readiness")
      .then(async (readiness) => {
        if (!active) return;
        setStatus(readiness);
        if (readiness.ready || readiness.acknowledged || readiness.legacy_configuration || !canConfigure) return;
        const destinationResult = await apiGet("/api/recovery/destinations", { silent: true })
          .catch(() => ({ destinations: [] }));
        if (active) setDestinations(destinationResult.destinations || []);
      })
      .catch((caught) => {
        if (active) setError(caught.message);
      });
    return () => {
      active = false;
    };
  }, []);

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
      <Center mih="100vh" p="md" className="application-gate">
        <Alert color="red" title="Could not check your backup">{error}</Alert>
      </Center>
    );
  }
  if ((status.ready || status.acknowledged || status.legacy_configuration) && !recoveryCode) return children;

  const configure = async () => {
    setError("");
    setWorking(true);
    try {
      const result = await apiPost("/api/recovery/configure", { destination });
      setRecoveryCode(result.recovery_code || "");
      setSharesDataDrive(Boolean(result.destination_shares_data_drive));
      setConfiguredReadiness(result.readiness || null);
      if (!result.recovery_code && result.readiness) setStatus(result.readiness);
    } catch (caught) {
      setError(caught.message);
    } finally {
      setWorking(false);
    }
  };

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

  const copyRecoveryCode = async () => {
    await navigator.clipboard.writeText(recoveryCode);
  };

  return (
    <Center mih="100vh" p="md" className="application-gate">
      <Card withBorder radius="lg" p="xl" maw={620} w="100%" className="application-gate-card">
        <Stack gap="lg">
          <Group gap="md" align="flex-start">
            <ThemeIcon size={48} radius="xl" color="teal" variant="light">
              <IconLifebuoy size={26} />
            </ThemeIcon>
            <Box>
              <Title order={2}>{recoveryCode ? "Save your recovery code" : "Set up a safety copy"}</Title>
              <Text c="dimmed" mt={4}>
                {recoveryCode
                  ? "Store this code separately from this machine, then confirm that you saved it."
                  : "Save an encrypted copy on a different drive so your data can be restored if this computer is lost or damaged."}
              </Text>
            </Box>
          </Group>

          {error ? <Alert color="red" title="Backup setup failed">{error}</Alert> : null}

          {recoveryCode ? (
            <>
              <Alert color="orange" icon={<IconAlertTriangle size={18} />} title="Do not lose this code">
                  You cannot restore your backup without this code.
              </Alert>
              {sharesDataDrive ? <SameDriveWarning /> : null}
              <Group wrap="nowrap">
                <Code block fz="md" style={{ flex: 1, overflowWrap: "anywhere" }}>{recoveryCode}</Code>
                <Button variant="light" leftSection={<IconCopy size={16} />} onClick={copyRecoveryCode}>Copy</Button>
              </Group>
              {configuredReadiness && !configuredReadiness.ready && (
                <Alert color={checkingCopy ? "blue" : "yellow"} role="status">
                  {recoveryAttentionText(verification) || "Check that the backup drive is connected and try again."}
                </Alert>
              )}
              <Button loading={working} onClick={() => recoveryCodeAction(true)}>
                I saved the recovery code
              </Button>
            </>
          ) : canConfigure ? (
            <>
              {destinations.length ? (
                <Box>
                  <Text fw={700} mb="xs">Choose a connected drive</Text>
                  <SimpleGrid cols={{ base: 1, sm: 2 }}>
                    {destinations.map((item) => (
                      <Paper
                        key={item.path}
                        component="button"
                        type="button"
                        withBorder
                        radius="md"
                        p="md"
                        ta="left"
                        onClick={() => setDestination(item.path)}
                        style={{
                          cursor: "pointer",
                          borderColor: destination === item.path ? "var(--mantine-color-teal-6)" : undefined,
                          background: destination === item.path ? "var(--mantine-color-teal-light)" : undefined,
                        }}
                      >
                        <Text fw={700}>{item.label}</Text>
                        <Text size="sm" c="dimmed">SentriFace Backup</Text>
                      </Paper>
                    ))}
                  </SimpleGrid>
                </Box>
              ) : (
                <Alert color="blue" title="No separate drive was found">
                  Connect a USB or external drive, then refresh this page. You can also enter a folder location manually.
                </Alert>
              )}
              <TextInput
                label="Folder location"
                description="Use a folder on a separate or removable drive."
                placeholder={backupFolderPlaceholder()}
                value={destination}
                onChange={(event) => setDestination(event.currentTarget.value)}
                disabled={working}
              />
              {checkingCopy && (
                <Alert color="blue" role="status">
                  {recoveryAttentionText(verification)}
                  <Button size="compact-sm" variant="subtle" onClick={() => refreshReadiness().catch(() => {})}>Check status</Button>
                </Alert>
              )}
              {!checkingCopy && recoveryAttentionText(verification) && (
                <Alert color="yellow" role="status">{recoveryAttentionText(verification)}</Alert>
              )}
              {status.recovery_code_pending && (
                <Button variant="light" loading={working} onClick={() => recoveryCodeAction(false)}>
                  Show recovery code
                </Button>
              )}
              <Button onClick={configure} loading={working} disabled={!destination.trim() || checkingCopy}>
                Create safety copy
              </Button>

              <Alert color="red" icon={<IconAlertTriangle size={18} />} title="Skip the safety copy">
                If this computer is damaged, stolen, or infected, your SentriFace data may be lost permanently.
              </Alert>
              <Checkbox
                checked={riskAccepted}
                onChange={(event) => setRiskAccepted(event.currentTarget.checked)}
                label="I understand that my data may not be recoverable without a safety copy."
              />
              <Button
                color="red"
                variant="light"
                loading={working}
                disabled={!riskAccepted}
                onClick={continueWithoutRecovery}
              >
                Skip for now
              </Button>
            </>
          ) : (
            <>
              <Alert color="orange" title="The owner account is needed">
                Ask the person who set up SentriFace to create a safety copy or choose to skip it.
              </Alert>
              <Button variant="default" onClick={logout}>Sign out</Button>
            </>
          )}
        </Stack>
      </Card>
    </Center>
  );
}

export function backupFolderPlaceholder(userAgent = globalThis.navigator?.userAgent || "") {
  if (userAgent.includes("Windows")) return "E:\\SentriFace Backup";
  if (userAgent.includes("Mac")) return "/Volumes/Backup Drive/SentriFace Backup";
  return "/media/backup-drive/SentriFace Backup";
}

export function SameDriveWarning() {
  return (
    <Alert color="yellow" icon={<IconAlertTriangle size={18} />} title="This folder is on the same drive as your SentriFace data">
      If this drive fails, the safety copy is lost too. Choose a folder on a separate or removable drive in Settings when you can.
    </Alert>
  );
}
