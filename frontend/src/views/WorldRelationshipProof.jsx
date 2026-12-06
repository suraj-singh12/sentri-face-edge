import { useCallback, useEffect, useRef, useState } from "react";
import { Alert, Button, Loader, Stack, Text } from "@mantine/core";
import { IconCalendarEvent, IconChevronRight, IconLink, IconNote } from "@tabler/icons-react";
import { WorldPagerControls } from "../components/WorldPagerControls.jsx";
import { formatEventDate } from "../utils.js";
import { buildWorldRelationshipProofQuery, requireWorldRelationshipProofContract } from "../utils/world.js";

const EVIDENCE_TYPES = {
  CO_OBSERVED: ["Co-observed", IconCalendarEvent],
  NOTE_REFERENCE: ["Note reference", IconNote],
  MANUAL_ASSOCIATION: ["Manual association", IconLink],
};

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
    {error && <Alert color="red">{error.message}<Button size="xs" onClick={run(onStale)}>Reload World</Button></Alert>}
    <Text size="sm" fw={650}>Supporting evidence</Text>
    <div className="world-proof-rows">{page?.evidence.map((item) => {
      const [label, Icon] = EVIDENCE_TYPES[item.evidence_type] || [item.evidence_type.replaceAll("_", " "), IconLink];
      return <button type="button" className="world-row" key={item.evidence_id} onClick={run(() => onOpenEvidence(item))}>
        <Icon size={15} aria-hidden="true" />
        <span className="world-row-main"><Text component="span" size="xs" fw={650}>{label} · {formatEventDate(item.event_time ? item.event_time.date : item.occurred_at)}</Text>
          <Text component="span" size="xs" c="dimmed">{item.evidence_id}</Text></span>
        <IconChevronRight size={13} aria-hidden="true" />
      </button>;
    })}</div>
    {page && !page.evidence.length && <Text size="sm" c="dimmed">No supporting evidence available in this snapshot.</Text>}
    {page && <Text size="xs" c="dimmed">Page {cursors.length} · {page.pagination.EVIDENCE.returned_count} of {page.pagination.EVIDENCE.total_count} evidence records</Text>}
    <WorldPagerControls size="xs" hasPrevious={cursors.length > 1} hasNext={Boolean(page?.pagination.EVIDENCE.next_cursor)} loading={loading} onPage={turnPage} previousLabel="Previous proof page" nextLabel="Next proof page" />
  </Stack>;
}
