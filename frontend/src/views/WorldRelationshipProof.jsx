import { useCallback, useEffect, useRef, useState } from "react";
import { Alert, Button, Loader, Stack, Text } from "@mantine/core";
import { formatEventDate } from "../utils.js";
import { buildWorldRelationshipProofQuery, requireWorldRelationshipProofContract } from "../utils/world.js";


export function WorldRelationshipProof({ relationship, binding, apiGet, onStale, onOpenEvidence }) {
  const [page, setPage] = useState(null);
  const [error, setError] = useState(null);
  const [loading, setLoading] = useState(false);
  const request = useRef(null);
  const load = useCallback(async (cursor = null) => {
    request.current?.abort();
    const abort = new AbortController();
    request.current = abort;
    const signal = abort.signal;
    setLoading(true); setError(null);
    try {
      const result = requireWorldRelationshipProofContract(await apiGet(buildWorldRelationshipProofQuery({ ...binding, relationshipId: relationship.relationship_id, cursor }), { signal, silent: true, dedupe: false, timeoutMs: 120_000 }), { relationshipId: relationship.relationship_id, revision: binding.revision });
      if (!signal?.aborted) { setPage(result); setLoading(false); }
    } catch (failure) { if (!signal?.aborted) { setError(failure); setLoading(false); } }
  }, [apiGet, binding, relationship.relationship_id]);
  useEffect(() => { load(); return () => request.current?.abort(); }, [load]);
  const run = (fn) => (...args) => Promise.resolve(fn(...args)).catch(setError);
  return <Stack gap="sm">{loading && <Loader size="sm" />}{error && <Alert color="red">{error.message}<Button size="xs" onClick={run(onStale)}>Reload World</Button></Alert>}<Text size="sm" fw={600}>Supporting evidence</Text>{page && <Text size="xs" c="dimmed">{page.pagination.EVIDENCE.returned_count} of {page.pagination.EVIDENCE.total_count} evidence records</Text>}{page?.evidence.map((item) => <Button variant="light" key={item.evidence_id} onClick={run(() => onOpenEvidence(item))}>{item.evidence_type.replaceAll("_", " ")} · {formatEventDate(item.event_time ? item.event_time.date : item.occurred_at)}</Button>)}{page && !page.evidence.length && <Text size="sm" c="dimmed">No supporting evidence available in this snapshot.</Text>}<Button size="xs" disabled={!page?.pagination.EVIDENCE.next_cursor || loading} onClick={() => load(page.pagination.EVIDENCE.next_cursor)}>Next proof page</Button></Stack>;
}
