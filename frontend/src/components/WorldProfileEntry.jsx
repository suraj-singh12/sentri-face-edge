import { useEffect, useRef, useState } from "react";
import { Alert, Button, Loader } from "@mantine/core";
import { buildWorldPersonQuery, EMPTY_WORLD_FILTERS, filtersFromEffective, relationshipVisibilityMessages, requireWorldPersonContract } from "../utils/world.js";

// Resolve against the current graph snapshot. A diagnostic unfiltered read never
// changes the applied scope, selection, permissions or ranking.
export function WorldProfileEntry({ request, active, scope, apiGet, onResolved, onHandled, diagnosticFilters = EMPTY_WORLD_FILTERS }) {
  const [notice, setNotice] = useState(null);
  const [busy, setBusy] = useState(false);
  const [retry, setRetry] = useState(0);
  const completed = useRef(null);
  const resolveRef = useRef(onResolved);
  resolveRef.current = onResolved;
  useEffect(() => {
    if (!request || !active || !scope.data || scope.loading) return;
    const key = JSON.stringify([request.id, retry]);
    if (completed.current === key) return;
    const abort = new AbortController();
    const binding = {
      personId: request.personId,
      revision: scope.data.graph_revision,
      asOf: scope.data.as_of,
      filters: filtersFromEffective(scope.data.effective_filters),
      ranking: scope.data.ranking,
    };
    const read = async filters => requireWorldPersonContract(await apiGet(buildWorldPersonQuery({ ...binding, filters }), { signal: abort.signal, silent: true, dedupe: false }), { personId: request.personId, revision: binding.revision, collection: "RELATIONSHIPS", resolveAlias: true });
    setBusy(true);
    setNotice(null);
    (async () => {
      let payload;
      try {
        payload = await read(binding.filters);
      } catch (error) {
        if ([400, 404].includes(error.status) && /World person is unavailable in the effective scope/i.test(error.message)) {
          try {
            await read(diagnosticFilters);
            if (!abort.signal.aborted) {
              completed.current = key;
              onHandled?.(request.id);
              setNotice({ message: "This person is outside the current World filters. Your applied scope is preserved.", retryable: false });
            }
            return;
          } catch (diagnosticError) {
            if (diagnosticError.name === "AbortError") return;
          }
        }
        throw error;
      }
      if (abort.signal.aborted) return;
      await resolveRef.current(payload.people[0], payload);
      if (abort.signal.aborted) return;
      completed.current = key;
      onHandled?.(request.id);
      const messages = relationshipVisibilityMessages(payload.people[0]?.intelligence_summary);
      setNotice(messages.length ? { message: messages.join(". "), retryable: false } : null);
    })().catch(error => {
      if (!abort.signal.aborted) {
        completed.current = key;
        setNotice({ message: `World data is unavailable. ${error.message}`, retryable: true });
      }
    }).finally(() => { if (!abort.signal.aborted) setBusy(false); });
    return () => { abort.abort(); setBusy(false); };
  }, [request?.id, active, scope.data?.graph_revision, scope.data?.as_of, scope.loading, apiGet, retry]);
  if (request && active && !scope.data && scope.error) return <Alert color="yellow" role="status">World data is unavailable. {scope.error.message}</Alert>;
  if (busy && active) return <Loader size="sm" aria-label="Locating profile in World" />;
  return request && active && notice ? <Alert color={notice.retryable ? "yellow" : "teal"} role="status">{notice.message}{notice.retryable && <Button size="compact-xs" variant="subtle" onClick={() => setRetry(value => value + 1)}>Try again</Button>}</Alert> : null;
}
