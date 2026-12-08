import { useEffect, useState } from "react";
import { ConfirmDialog } from "../components/ConfirmDialog.jsx";
import {
  Alert,
  Badge,
  Box,
  Button,
  Card,
  Divider,
  Group,
  ScrollArea,
  SimpleGrid,
  Stack,
  Text,
  Textarea,
} from "@mantine/core";
import {
  IconAlertTriangle,
  IconCircleCheck,
  IconRefresh,
  IconShieldCheck,
} from "@tabler/icons-react";
import { SfNote, SfRow, SfRows, SfSection, SfStatusLine, SfTag } from "../components/R4Layout.jsx";
import { formatSystemDate, formatSystemTime } from "../utils.js";

export function RecoveryPanel({ state, actions }) {
  const report = state.report;
  const findings = report?.findings || [];
  const checkButton = (
    <Button
      variant="default"
      leftSection={<IconRefresh size={14} />}
      loading={state.checking}
      disabled={state.preparing || state.executing}
      onClick={actions.checkIntegrity}
    >
      {report ? "Check again" : "Run integrity check"}
    </Button>
  );
  return (
    <div data-testid="recovery-panel" className="sf-integrity">
      {report ? <IntegritySummary report={report} action={checkButton} /> : (
        <SfStatusLine tone="neutral" icon={IconShieldCheck} title="Not checked in this session" action={checkButton}>
          Run a factual check of the records. Nothing is changed by the check.
        </SfStatusLine>
      )}
      <p className="sf-cap sf-backups-lead">Nothing runs automatically. Every recovery action is prepared, shown to you, and checked again by SentriFace before it is applied.</p>

      {report ? (
        <SfSection title={`Findings (${findings.length})`} aria-label="Findings">
          <SimpleGrid cols={{ base: 1, md: 2 }} spacing="md">
            <IntegrityFindingList
              findings={findings}
              selectedFindingId={state.selectedFindingId}
              onSelect={actions.selectFinding}
            />
            <IntegrityFindingDetail
              finding={state.selectedFinding}
              preparing={state.preparing}
              onPrepare={actions.prepareFindingAction}
            />
          </SimpleGrid>
        </SfSection>
      ) : null}

      <SfSection title="Merged people" aria-label="Merged people">
        <SfRows>
          <SfRow title="Undo a recent merge" description="A merge can be undone only when nothing since depends on it. Load the history to check each merge before anything changes.">
            <Button
              variant="default"
              loading={state.loadingOperations}
              disabled={state.preparing || state.executing}
              onClick={actions.loadRevertOperations}
            >
              Load merge history
            </Button>
          </SfRow>
          {state.revertOperations.map((operation) => (
            <div key={operation.operation_id} className="sf-r">
              <div className="sf-r-main">
                <div className="sf-r-title">Merge recorded {formatDate(operation.created_at)}</div>
                <div className="sf-r-desc"><SfTag>{humanize(operation.status)}</SfTag> <span className="num sf-op-id" title={operation.operation_id}>{operation.operation_id}</span></div>
              </div>
              <div className="sf-r-control">
                <Button
                  size="xs"
                  variant="default"
                  loading={state.preparing}
                  disabled={state.executing}
                  onClick={() => actions.prepareRevert(operation.operation_id)}
                >
                  Check eligibility
                </Button>
              </div>
            </div>
          ))}
        </SfRows>
      </SfSection>

      {state.result ? <RecoveryResultPanel result={state.result} onClose={actions.clearResult} /> : null}
      <RecoveryActionPlanModal
        plan={state.plan}
        executing={state.executing}
        onClose={actions.closePlan}
        onExecute={actions.executePrepared}
      />
    </div>
  );
}

export function IntegritySummary({ report, action }) {
  const counts = report.counts_by_severity || {};
  const passed = report.status === "PASS";
  const total = Object.values(counts).reduce((sum, value) => sum + Number(value || 0), 0);
  return (
    <div data-testid="integrity-summary">
      <SfStatusLine
        tone={passed ? "ok" : report.status === "CRITICAL" ? "crit" : "warn"}
        icon={passed ? IconShieldCheck : IconAlertTriangle}
        title={passed ? "Records are consistent" : `${total || "Some"} problem${total === 1 ? "" : "s"} found`}
        action={action}
      >
        Last full check {formatDate(report.completed_at)}{passed ? " · no problems found" : ` · ${Object.entries(counts).filter(([, count]) => count).map(([severity, count]) => `${count} ${humanize(severity).toLowerCase()}`).join(", ")}`}
      </SfStatusLine>
      {report.findings_truncated ? <SfNote tone="warn" className="sf-gap-bottom"><b>Report is bounded. </b>Some findings were omitted. Recovery preparation is unavailable for a truncated authoritative report.</SfNote> : null}
    </div>
  );
}

export function IntegrityFindingList({ findings, selectedFindingId, onSelect }) {
  return (
    <Card withBorder radius="md" p="md">
      <Text fw={800} mb="sm">Findings</Text>
      {findings.length ? (
        <ScrollArea.Autosize mah={440}>
          <Stack gap="xs">
            {findings.map((finding) => (
              <Button
                key={finding.finding_id}
                variant={selectedFindingId === finding.finding_id ? "light" : "subtle"}
                color={severityColor(finding.severity)}
                justify="flex-start"
                h="auto"
                py="sm"
                onClick={() => onSelect(finding.finding_id)}
              >
                <Box ta="left" miw={0}>
                  <Group gap="xs"><Badge size="xs" color={severityColor(finding.severity)}>{finding.severity}</Badge><Text size="xs" fw={800}>{finding.invariant_id}</Text></Group>
                  <Text size="xs" c="dimmed" mt={4} lineClamp={2}>{finding.message}</Text>
                </Box>
              </Button>
            ))}
          </Stack>
        </ScrollArea.Autosize>
      ) : <Text size="sm" c="dimmed">No findings. The report passed.</Text>}
    </Card>
  );
}

export function IntegrityFindingDetail({ finding, preparing, onPrepare }) {
  if (!finding) {
    return <Card withBorder radius="md" p="md"><Text c="dimmed" size="sm">Select a finding to inspect its factual details.</Text></Card>;
  }
  return (
    <Card withBorder radius="md" p="md">
      <Group justify="space-between"><Text fw={800}>{finding.invariant_id}</Text><Badge color={severityColor(finding.severity)}>{finding.severity}</Badge></Group>
      <Text size="sm" mt="md">{finding.message}</Text>
      <Text size="xs" c="dimmed" mt={4}>{finding.domain} · {humanize(finding.classification)}</Text>
      <Divider my="md" />
      <Text size="xs" fw={800} tt="uppercase" c="dimmed">Affected entities</Text>
      <Stack gap={3} mt={6}>
        {(finding.affected_entities || []).map((entity) => <Text key={`${entity.type}:${entity.id}`} size="xs"><Text span fw={700}>{humanize(entity.type)}:</Text> <Text span ff="monospace">{entity.id}</Text></Text>)}
        {!finding.affected_entities?.length ? <Text size="xs" c="dimmed">No bounded entity identifiers supplied.</Text> : null}
      </Stack>
      {finding.evidence?.length ? <><Text size="xs" fw={800} tt="uppercase" c="dimmed" mt="md">Evidence</Text><Stack gap={3} mt={6}>{finding.evidence.map((item) => <Text key={item.name} size="xs"><Text span fw={700}>{humanize(item.name)}:</Text> {item.value}</Text>)}</Stack></> : null}
      {finding.action_hint ? (
        <Button mt="lg" loading={preparing} onClick={() => onPrepare(finding.action_hint)}>
          {finding.action_hint.label}
        </Button>
      ) : (
        <SfNote tone="info" className="sf-gap-top"><b>No safe action is available. </b>This finding needs manual review. Nothing here can change it.</SfNote>
      )}
    </Card>
  );
}

export function RecoveryActionPlanModal({ plan, executing, onClose, onExecute }) {
  const [reason, setReason] = useState("");
  useEffect(() => { setReason(""); }, [plan?.token]);
  if (!plan) return null;
  return (
    <ConfirmDialog
      opened
      tone="caution"
      size="lg"
      title={plan.title}
      message={plan.summary}
      note={{ tone: "neutral", text: "The plan is checked again first. If anything changed, nothing is applied." }}
      typed={plan.confirmation_phrase}
      actionLabel="Apply"
      confirmDisabled={!reason.trim()}
      busy={executing}
      onClose={onClose}
      onConfirm={() => onExecute(reason.trim())}
    >
      <PlanList title="Expected changes" values={plan.expected_changes} />
      <PlanList title="History preserved" values={plan.preserved_history} />
      {plan.affected_entities?.length ? <PlanList title="Affected entities" values={plan.affected_entities.map((item) => `${humanize(item.type)}: ${item.id}`)} monospace /> : null}
      <Textarea label="Reason" description="Stored as bounded operation context." value={reason} maxLength={500} minRows={2} onChange={(event) => setReason(event.currentTarget.value)} disabled={executing} required />
    </ConfirmDialog>
  );
}

export function RecoveryResultPanel({ result, onClose }) {
  const committedFailure = result.committed && result.code === "postcheck_failed_after_commit";
  const success = result.committed && !committedFailure;
  return (
    <Alert
      color={success ? "teal" : "red"}
      icon={success ? <IconCircleCheck size={18} /> : <IconAlertTriangle size={18} />}
      title={committedFailure ? "Operation committed; verification failed" : success ? "Recovery operation committed" : "Recovery action refused"}
      withCloseButton
      onClose={onClose}
      data-testid="recovery-result"
    >
      {committedFailure
        ? "The database change committed, but the mandatory post-operation integrity check did not pass. Review the displayed report; no automatic follow-up ran."
        : result.message || (success ? "The post-operation integrity report is displayed above." : "No prepared mutation was applied.")}
    </Alert>
  );
}

function PlanList({ title, values = [], monospace = false }) {
  return <Box><Text size="xs" fw={800} tt="uppercase" c="dimmed">{title}</Text><Stack gap={4} mt={5}>{values.map((value) => <Text key={value} size="sm" ff={monospace ? "monospace" : undefined}>• {value}</Text>)}</Stack></Box>;
}

function severityColor(severity) {
  return { CRITICAL: "red", ERROR: "red", WARNING: "orange", INFO: "blue" }[severity] || "gray";
}

function humanize(value) {
  return String(value || "").toLowerCase().replaceAll("_", " ").replace(/^./, (letter) => letter.toUpperCase());
}

function formatDate(value) {
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? String(value || "Unknown") : `${formatSystemDate(value)} · ${formatSystemTime(value)}`;
}
