import { useCallback, useEffect, useRef, useState } from "react";
import { Alert, Button, Loader, Stack, Text } from "@mantine/core";
import { IconCalendarEvent, IconChevronRight, IconLink, IconNote } from "@tabler/icons-react";
import { WorldPagerControls } from "../components/WorldPagerControls.jsx";
import { formatOccurrence } from "../utils.js";
import { evidenceFinding, evidenceLabel } from "../utils/operatorLanguage.js";
import { buildWorldRelationshipProofQuery, requireWorldRelationshipProofContract } from "../utils/world.js";

const EVIDENCE_ICONS = { CO_OBSERVED: IconCalendarEvent, NOTE_REFERENCE: IconNote, MANUAL_ASSOCIATION: IconLink };

export function WorldRelationshipProof({ relationship, binding, apiGet, onStale, onOpenEvidence }) {
  const [page, setPage] = useState(null);
  const [cursors, setCursors] = useState([null]);
  const [error, setError] = useState(null);
  const [loading, setLoading] = useState(false);
  const request = useRef(null);
  const load = useCallback(async (cursor = null, nextCursors = [null]) => {
    request.current?.abort();
    const abort = new AbortController();
    request.current = abort;
    const signal = abort.signal;
    setLoading(true); setError(null);
    try {
      const result = requireWorldRelationshipProofContract(await apiGet(buildWorldRelationshipProofQuery({ ...binding, relationshipId: relationship.relationship_id, cursor }), { signal, silent: true, dedupe: false, timeoutMs: 120_000 }), { relationshipId: relationship.relationship_id, revision: binding.revision });
      if (!signal?.aborted) { setPage(result); setCursors(nextCursors); setLoading(false); }
    } catch (failure) { if (!signal?.aborted) { setError(failure); setLoading(false); } }
  }, [apiGet, binding, relationship.relationship_id]);
  useEffect(() => { load(); return () => request.current?.abort(); }, [load]);
  const run = (fn) => (...args) => Promise.resolve(fn(...args)).catch(setError);
  const turnPage = (previous) => {
    if (!page) return;
    const nextCursors = previous ? cursors.slice(0, -1) : [...cursors, page.pagination.EVIDENCE.next_cursor];
    load(nextCursors.at(-1), nextCursors);
  };
  return <Stack gap={8}>
    {loading && <Loader size="sm" aria-label="Loading supporting evidence" />}
    {error && <Alert color="red" title="Could not load supporting evidence"><Button size="xs" variant="default" onClick={run(onStale)}>Reload World</Button></Alert>}
    <Text size="sm" fw={600}>Supporting evidence</Text>
    <div className="world-proof-rows">{page?.evidence.map((item) => {
      const Icon = EVIDENCE_ICONS[item.evidence_type] || IconLink;
      return <button type="button" className="world-row" key={item.evidence_id} onClick={run(() => onOpenEvidence(item))}>
        <Icon size={15} aria-hidden="true" />
        <span className="world-row-main"><Text component="span" size="sm" fw={600}>{evidenceLabel(item.evidence_type)}</Text>
          <Text component="span" size="xs" c="dimmed">{evidenceFinding(item)}</Text></span>
        <Text component="span" size="xs" c="dimmed">{formatOccurrence(item)}</Text>
        <IconChevronRight size={13} aria-hidden="true" />
      </button>;
    })}</div>
    {page && !page.evidence.length && <Text size="sm" c="dimmed">No supporting evidence in this scope.</Text>}
    {page && <Text size="xs" c="dimmed">Page {cursors.length} · {page.pagination.EVIDENCE.returned_count} of {page.pagination.EVIDENCE.total_count} evidence records</Text>}
    <WorldPagerControls size="xs" hasPrevious={cursors.length > 1} hasNext={Boolean(page?.pagination.EVIDENCE.next_cursor)} loading={loading} onPage={turnPage} previousLabel="Previous proof page" nextLabel="Next proof page" />
  </Stack>;
}
