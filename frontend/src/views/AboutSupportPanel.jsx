import { useMemo, useState } from "react";
import { Alert, Box, Button, Card, Group, SimpleGrid, Stack, Text, ThemeIcon, Title } from "@mantine/core";
import {
  IconCheck,
  IconClipboard,
  IconDownload,
  IconMail,
  IconFileDescription,
  IconPhotoOff,
} from "@tabler/icons-react";

export function AboutSupportPanel({ profile, events = [], onExportSupportPackage, canSupport = false }) {
  const [copied, setCopied] = useState(false);
  const [emailCopied, setEmailCopied] = useState(false);
  const [exporting, setExporting] = useState(false);
  const report = useMemo(() => buildDiagnosticReport(profile, events), [events, profile]);

  if (!profile) {
    return <Alert color="yellow" title="About details are unavailable">Reload app data after SentriFace starts.</Alert>;
  }

  const application = profile.application || {};

  const copyReport = async () => {
    await copyText(JSON.stringify(report, null, 2));
    setCopied(true);
    window.setTimeout(() => setCopied(false), 2000);
  };

  const exportPackage = async () => {
    if (exporting) return;
    setExporting(true);
    try {
      await onExportSupportPackage?.();
    } finally {
      setExporting(false);
    }
  };

  const copySupportEmail = async () => {
    await copyText(SUPPORT_EMAIL);
    setEmailCopied(true);
    window.setTimeout(() => setEmailCopied(false), 2000);
  };

  return (
    <Stack gap="md" className="about-support-panel">
      <Title order={2}>About & support</Title>
      <Box className="settings-about">
        <Card withBorder radius="md" className="about-card about-card--identity">
          <Group align="flex-start" wrap="nowrap" className="about-brand">
            <img src="/sentriface-icon-64.png" alt="SentriFace Edge" className="about-logo" />
            <Box>
              <Title order={3} size="h4">About SentriFace <Text span inherit c="teal">Edge</Text></Title>
              <Text size="sm" c="dimmed" mt={4}>
                Offline face recognition built to keep recognition and identity data on this computer.
              </Text>
            </Box>
          </Group>

          <Stack gap={0} mt="md" className="about-detail-list">
            <DetailRow icon={IconFileDescription} label="Version" value={application.version || "Unavailable"} />
          </Stack>

          <Card withBorder radius="md" mt="md" className="developer-contact-card">
            <Group align="flex-start" wrap="nowrap">
              <ThemeIcon color="teal" variant="light" size={44} radius="md"><IconMail size={23} /></ThemeIcon>
              <Box className="developer-contact-copy">
                <Text fw={700}>Developer support</Text>
                <Text size="sm" c="dimmed">Suraj Singh</Text>
                <Text size="sm" c="dimmed" mt={4}>
                  Send questions, issue reports, or feature requests by email.
                </Text>
              </Box>
            </Group>
            <Group gap="xs" mt="md" wrap="wrap">
              <Button
                component="a"
                href={`mailto:${SUPPORT_EMAIL}`}
                variant="filled"
                leftSection={<IconMail size={17} />}
              >
                Email support
              </Button>
              <Button
                variant="default"
                leftSection={emailCopied ? <IconCheck size={17} /> : <IconClipboard size={17} />}
                onClick={copySupportEmail}
              >
                {emailCopied ? "Email copied" : "Copy email"}
              </Button>
            </Group>
            <Text component="a" href={`mailto:${SUPPORT_EMAIL}`} size="sm" mt="sm" className="support-email-link">
              {SUPPORT_EMAIL}
            </Text>
          </Card>
        </Card>

        {canSupport ? <Card withBorder radius="md" className="about-card about-card--support">
          <Title order={3} size="h4">Support</Title>
          <Text size="sm" c="dimmed" mt={4}>
            This computer may be offline. Copy the report or export a package, then share it from an internet-connected device.
          </Text>

          <SimpleGrid cols={{ base: 1, sm: 2 }} spacing="sm" mt="md">
            <Button
              variant="default"
              className="support-action"
              leftSection={copied ? <IconCheck size={20} /> : <IconClipboard size={20} />}
              onClick={copyReport}
            >
              {copied ? "Diagnostic report copied" : "Copy diagnostic report"}
            </Button>
            <Button
              variant="default"
              className="support-action"
              leftSection={<IconDownload size={20} />}
              loading={exporting}
              onClick={exportPackage}
            >
              Export support package
            </Button>
          </SimpleGrid>

          <Alert color="blue" icon={<IconPhotoOff size={18} />} mt="md">
            Face images, source images, embeddings, names, database contents, secrets, local paths, and event details are excluded.
          </Alert>
        </Card> : null}
      </Box>
    </Stack>
  );
}

const SUPPORT_EMAIL = "sentriface-support@gmail.com";

function DetailRow({ icon: Icon, label, value }) {
  return (
    <Group justify="space-between" wrap="nowrap" className="about-detail-row">
      <Group gap="sm" wrap="nowrap">
        <ThemeIcon variant="subtle" color="gray"><Icon size={17} /></ThemeIcon>
        <Text size="sm" c="dimmed">{label}</Text>
      </Group>
      <Text size="sm" fw={600} ta="right">{String(value)}</Text>
    </Group>
  );
}

export function buildDiagnosticReport(profile, events = []) {
  const eventCounts = {};
  const eventHistory = events.map((item) => {
    const event = String(item?.event || "unknown");
    eventCounts[event] = (eventCounts[event] || 0) + 1;
    return { timestamp: String(item?.timestamp || ""), event };
  });
  const hardware = profile?.hardware || {};
  const storage = profile?.storage_security || {};
  const readiness = profile?.recovery_readiness || {};
  return {
    generated_at: new Date().toISOString(),
    application: profile?.application || {},
    runtime: profile?.runtime || "unknown",
    hardware: {
      tier: profile?.hardware_tier || "unknown",
      cpu_count: hardware.cpu_count ?? null,
      memory_gb: hardware.memory_gb ?? null,
      operating_system: hardware.operating_system || "unknown",
      architecture: hardware.architecture || "unknown",
    },
    processing: {
      max_workers: profile?.max_workers ?? null,
      onnx_intra_threads: profile?.onnx_intra_threads ?? null,
      max_image_edge: profile?.max_image_edge ?? null,
      detector_input_size: profile?.detector_input_size ?? null,
      batch_size: profile?.batch_size ?? null,
      prefer_small_models: Boolean(profile?.prefer_small_models),
    },
    models: {
      detector: fileName(profile?.models?.detector) || "not configured",
      recognizer: fileName(profile?.models?.recognizer) || "not configured",
      usage: profile?.model_usage || {},
    },
    offline_enforcement: profile?.offline_enforcement || {},
    storage_security: {
      database_encrypted: Boolean(storage.database_encrypted),
      managed_files_encrypted: Boolean(storage.managed_files_encrypted),
      managed_backups_encrypted: Boolean(storage.managed_backups_encrypted),
      persistent_logs_encrypted: Boolean(storage.persistent_logs_encrypted),
      key_protection: storage.key_protection || "unknown",
    },
    recovery_readiness: {
      ready: Boolean(readiness.ready),
      configured: Boolean(readiness.configured),
      destination_available: Boolean(readiness.destination_available),
      recovery_kit_present: Boolean(readiness.recovery_kit_present),
      external_backup_present: Boolean(readiness.external_backup_present),
      acknowledged: Boolean(readiness.acknowledged),
    },
    events: { total: eventHistory.length, counts: eventCounts, history: eventHistory },
  };
}

function fileName(value) {
  if (!value) return "";
  return String(value).split(/[\\/]/).pop();
}

async function copyText(value) {
  if (navigator.clipboard?.writeText) {
    await navigator.clipboard.writeText(value);
    return;
  }
  const area = document.createElement("textarea");
  area.value = value;
  area.style.position = "fixed";
  area.style.opacity = "0";
  document.body.appendChild(area);
  area.select();
  document.execCommand("copy");
  area.remove();
}
