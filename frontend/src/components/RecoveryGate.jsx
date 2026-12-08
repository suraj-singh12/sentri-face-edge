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
  Stack,
  Text,
  ThemeIcon,
  Title,
} from "@mantine/core";
import { IconAlertTriangle, IconCopy, IconLifebuoy } from "@tabler/icons-react";

import { useApiClient } from "../hooks/useApiClient.js";
import { SafetyCopyDriveSelector } from "./SafetyCopyDriveSelector.jsx";

export function RecoveryGate({ user, logout, children }) {
  const { apiGet, apiPost } = useApiClient();
  const [status, setStatus] = useState(null);
  const [error, setError] = useState("");
  const [working, setWorking] = useState(false);
  const [riskAccepted, setRiskAccepted] = useState(false);
  const [recoveryCode, setRecoveryCode] = useState("");
  const [sharesDataDrive, setSharesDataDrive] = useState(false);
  const [configuredReadiness, setConfiguredReadiness] = useState(null);
  const canConfigure = (user?.capabilities || []).includes("recovery");

  useEffect(() => {
    let active = true;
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
  }, []);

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
  if ((status.ready || status.acknowledged) && !recoveryCode) return children;

  const onSaved = (result) => {
    setError("");
    setRecoveryCode(result.recovery_code || "");
    setSharesDataDrive(Boolean(result.destination_shares_data_drive));
    setConfiguredReadiness(result.readiness || null);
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
          <Group gap="md" align="flex-start" className="application-gate-heading">
            <ThemeIcon size={48} radius="xl" color="teal" variant="light">
              <IconLifebuoy size={26} />
            </ThemeIcon>
            <Box>
              <Title order={2}>{recoveryCode ? "Save your recovery code" : "Set up a safety copy"}</Title>
              <Text c="dimmed" mt={4}>
                {recoveryCode
                  ? "This code is shown once. Store it separately from this machine."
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
              {configuredReadiness && !configuredReadiness.ready ? (
                <Alert color="yellow" title="The backup drive is not ready">
                  Check that the drive is connected and try again.
                </Alert>
              ) : null}
              <Button onClick={() => {
                setRecoveryCode("");
                setStatus(configuredReadiness || { ...status, ready: true });
              }}>
                I saved the recovery code
              </Button>
            </>
          ) : canConfigure ? (
            <>
              <SafetyCopyDriveSelector
                onSave={(selection_id) => apiPost("/api/recovery/configure", { selection_id }, { silent: true })}
                onSaved={onSaved}
                disabled={working}
              />

              <Stack gap="sm" className="safety-copy-skip">
                <Group align="flex-start" wrap="nowrap" gap="xs">
                  <IconAlertTriangle size={16} aria-hidden="true" />
                  <Box>
                    <Text fw={650} size="sm">Skip the safety copy</Text>
                    <Text c="dimmed" size="sm">If this computer is damaged, stolen, or infected, your SentriFace data may be lost permanently.</Text>
                  </Box>
                </Group>
                <Checkbox
                  checked={riskAccepted}
                  onChange={(event) => setRiskAccepted(event.currentTarget.checked)}
                  label="I understand that my data may not be recoverable without a safety copy."
                />
                <Group justify="flex-end">
                  <Button variant="default" onClick={logout} disabled={working}>Sign out</Button>
                  <Button variant="default" loading={working} disabled={!riskAccepted} onClick={continueWithoutRecovery}>
                    Skip for now
                  </Button>
                </Group>
              </Stack>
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

export function SameDriveWarning() {
  return (
    <Alert color="yellow" icon={<IconAlertTriangle size={18} />} title="This folder is on the same drive as your SentriFace data">
      If this drive fails, the safety copy is lost too. Choose a folder on a separate or removable drive in Settings when you can.
    </Alert>
  );
}
