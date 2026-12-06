import { useCallback, useEffect, useRef, useState } from "react";
import { useWorldController } from "./useWorldController.js";
import { buildWorldScopeQuery, buildWorldPersonQuery, buildWorldClusterQuery, requireWorldClusterProjection, requireWorldPersonContract, requireWorldClusterContract, requireWorldDiscoveryContract, EXPLORE_DEFAULT_FILTERS, exploreRequest, requireExploreResponse, isStaleWorldError } from "../utils/world.js";

export function useWorldExplore({ apiGet, active, mutationRevision, focusRequest }) {
  const get = useCallback(async (path, options) => requireExploreResponse(await apiGet(exploreRequest(path), options), path), [apiGet]);
  const controller = useWorldController({ apiGet: get, activeView: active ? "world" : null, initialFilters: EXPLORE_DEFAULT_FILTERS, initialCollection: "CLUSTERS" });
  const scope = controller.state.world;
  const [period, setPeriod] = useState(30);
  const [collection, setCollection] = useState("CLUSTERS");
  const [discovery, setDiscovery] = useState({});
  const [graph, setGraph] = useState({ people: [], relationships: [], cluster: null });
  const [selected, setSelected] = useState(null);
  const [error, setError] = useState(null);
  const [loading, setLoading] = useState(false);
  const requests = useRef({ discovery: null, graph: null });
  const generation = useRef(0);
  const scopeRef = useRef(scope);
  scopeRef.current = scope;
  const snapshot = scope.data;
  const graphRef = useRef(graph);
  graphRef.current = graph;

  const cancel = useCallback(() => {
    generation.current += 1;
    Object.values(requests.current).forEach((request) => request?.abort());
  }, []);
  useEffect(() => () => cancel(), [cancel]);
  useEffect(() => {
    cancel(); setError(null); setGraph({ people: [], relationships: [], cluster: null }); setSelected(null); setDiscovery({}); setLoading(false);
  }, [snapshot?.graph_revision, snapshot?.as_of, cancel]);
  useEffect(() => { if (mutationRevision) controller.actions.invalidateWorld({ graph_revision: mutationRevision }); }, [mutationRevision]);

  const recover = useCallback(async (failure) => {
    setError(failure);
    if (isStaleWorldError(failure)) {
      cancel(); setGraph({ people: [], relationships: [], cluster: null }); setSelected(null); setDiscovery({});
      await controller.actions.refreshWorld();
    }
  }, [cancel, controller.actions.refreshWorld]);

  const discoveryPeriod = ["MOST_FREQUENTLY_SEEN", "MULTIPLE_LOCATIONS"].includes(collection) ? period : null;
  const discover = useCallback(async (cursor = null, cursors = [null]) => {
    const current = scopeRef.current;
    if (!current.data || collection === "CLUSTERS") return;
    requests.current.discovery?.abort();
    const abort = new AbortController(); requests.current.discovery = abort;
    const binding = { revision: current.data.graph_revision, asOf: current.data.as_of, filters: current.filters };
    setDiscovery({ loading: true, error: null });
    try {
      const payload = requireWorldDiscoveryContract(await get(buildWorldScopeQuery({ ...binding, collection, cursor, discoveryPeriodDays: discoveryPeriod }), { signal: abort.signal, silent: true, dedupe: false, timeoutMs: 120_000 }), { collection, revision: binding.revision, period: discoveryPeriod });
      if (!abort.signal.aborted) setDiscovery({ data: payload, loading: false, collection, period: discoveryPeriod, cursors });
    } catch (failure) {
      if (abort.signal.aborted) return;
      setDiscovery({ loading: false, error: failure }); await recover(failure);
    }
  }, [get, collection, discoveryPeriod, recover]);
  // Period only schedules reads for the two local discoveries; graph and clusters retain their snapshot.
  useEffect(() => {
    if (!active || !snapshot || scope.loading) return;
    if (collection === "CLUSTERS") return;
    if (discovery.collection === collection && discovery.data?.graph_revision === snapshot.graph_revision
      && discovery.data?.as_of === snapshot.as_of && (discoveryPeriod === null || discovery.period === discoveryPeriod)) return;
    discover();
    return () => requests.current.discovery?.abort();
  }, [active, snapshot?.graph_revision, snapshot?.as_of, scope.loading, collection, discoveryPeriod, discover]);

  const focus = useCallback(async (item, kind = "person", resolvedPerson = null, personPage = null, target = null) => {
    const current = scopeRef.current;
    if (!current.data || current.loading) return;
    requests.current.graph?.abort();
    const abort = new AbortController(); requests.current.graph = abort;
    const epoch = generation.current;
    const binding = { revision: current.data.graph_revision, asOf: current.data.as_of, filters: current.filters };
    const options = { signal: abort.signal, dedupe: false, silent: true, timeoutMs: 120_000 };
    setLoading(true); setError(null);
    try {
      let person = resolvedPerson;
      let clusterId = item.cluster_id;
      if (kind === "person" && !resolvedPerson) {
        const payload = requireWorldPersonContract(await get(buildWorldPersonQuery({ ...binding, personId: item.canonical_person_id }), options), { personId: item.canonical_person_id, revision: binding.revision, collection: "RELATIONSHIPS" });
        person = payload.people[0];
        personPage = payload;
      }
      if (person) clusterId = person.cluster_memberships[0]?.cluster_id;
      if (target?.type === "cluster") {
        const match = person.cluster_memberships.find(m => target.value.membership_digest && m.membership_digest === target.value.membership_digest);
        if (!match) throw new Error("This cluster's membership differs under the applied Explore criteria. Its original proof is available in Connections.");
        clusterId = match.cluster_id;
        person = null;
        personPage = null;
      }
      const retained = graphRef.current;
      const sameCluster = clusterId && clusterId === retained.cluster?.cluster_id
        && retained.binding?.revision === binding.revision && retained.binding?.asOf === binding.asOf;
      let next = { people: person ? [person] : [], relationships: [], cluster: null, binding, personPage };
      if (sameCluster) {
        const people = retained.people.map(member => member.canonical_person_id === person?.canonical_person_id ? person : member);
        if (person && !people.includes(person)) people.push(person);
        next = { ...retained, people, focusPersonId: person?.canonical_person_id, personPage };
      } else if (clusterId) {
        const initial = current.data.cluster_projection;
        let members;
        if (initial?.cluster?.cluster_id === clusterId) {
          const projection = requireWorldClusterProjection(current.data);
          members = { ...projection, clusters: [projection.cluster] };
        } else {
          const query = buildWorldClusterQuery({ ...binding, clusterId, collection: "MEMBERS" });
          members = requireWorldClusterContract(await get(query + "&include_cluster_projection=true", options),
            { clusterId, revision: binding.revision, collection: "MEMBERS" });
          if (members.relationships.length !== members.pagination.RELATIONSHIPS.returned_count) {
            throw new Error("Incomplete relationship page in Explore projection");
          }
        }
        const people = members.people.map((member) => (
          person && member.canonical_person_id === person.canonical_person_id ? person : member
        ));
        if (person && !people.some((p) => p.canonical_person_id === person.canonical_person_id)) people.push(person);
        next = { people, personPage, focusPersonId: person?.canonical_person_id, relationships: members.relationships, cluster: members.clusters[0], pages: { MEMBERS: members.pagination.MEMBERS, RELATIONSHIPS: members.pagination.RELATIONSHIPS }, binding };
      }
      if (abort.signal.aborted || epoch !== generation.current) return;
      let selection = kind === "overview" ? null : { type: person ? "person" : "cluster", value: person || next.cluster, discovery: kind === "person" ? item : null };
      if (target?.type === "relationship") {
        const direct = next.relationships.find(edge => edge.relationship_id === target.value.relationship_id);
        const visible = new Set(next.people.map(node => node.canonical_person_id));
        if (direct && visible.has(direct.source_person_id) && visible.has(direct.target_person_id)
            && (target.weaker || direct.qualifies_for_cluster)) selection = { type: "relationship", value: direct };
        else {
          selection = null;
          setError(new Error("This relationship is outside the visible Explore pages or criteria. Its supporting proof is available in Connections."));
        }
      }
      setGraph(next);
      setSelected(selection);
      setLoading(false);
      return next;
    } catch (failure) {
      if (abort.signal.aborted || epoch !== generation.current) return;
      setLoading(false); await recover(failure);
    }
  }, [get, recover]);

  const overviewBinding = useRef(null);
  useEffect(() => {
    if (!active) {
      if (!graph.binding) overviewBinding.current = null;
      cancel();
      setLoading(false);
      return;
    }
    if (scope.loading || !snapshot?.clusters?.length || focusRequest || scope.pageNumber !== 1) return;
    const key = JSON.stringify([snapshot.graph_revision, snapshot.as_of]);
    if (overviewBinding.current === key || (graph.binding?.revision === snapshot.graph_revision && graph.binding?.asOf === snapshot.as_of)) return;
    overviewBinding.current = key;
    focus(snapshot.clusters[0], "overview");
  }, [active, scope.loading, snapshot, scope.pageNumber, focusRequest, graph.binding, focus, cancel]);
  const nextGraphPage = useCallback(async (collection, previous = false) => {
    const page = graph.pages?.[collection];
    const history = graph.cursors?.[collection] || [null];
    if (!graph.cluster || (previous ? history.length <= 1 : !page?.next_cursor)) return;
    const cursors = previous ? history.slice(0, -1) : [...history, page.next_cursor];
    const cursor = cursors.at(-1);
    requests.current.graph?.abort(); const abort = new AbortController(); requests.current.graph = abort;
    setLoading(true);
    try {
      const payload = requireWorldClusterContract(await get(buildWorldClusterQuery({ ...graph.binding, clusterId: graph.cluster.cluster_id, collection, cursor }), { signal: abort.signal, silent: true, dedupe: false, timeoutMs: 120_000 }), { clusterId: graph.cluster.cluster_id, revision: graph.binding.revision, collection });
      if (!abort.signal.aborted) {
        setGraph((value) => ({ ...value, [collection === "MEMBERS" ? "people" : "relationships"]: collection === "MEMBERS" ? payload.people : payload.relationships, cursors: { ...value.cursors, [collection]: cursors }, pages: { ...value.pages, [collection]: payload.pagination[collection] } }));
        setSelected(null); setLoading(false);
      }
    } catch (failure) { if (!abort.signal.aborted) { setLoading(false); await recover(failure); } }
  }, [get, graph, recover]);
  const project = useCallback(async (request, weaker) => {
    const value = request.value;
    const personId = request.type === "cluster" ? value.member_preview[0]?.canonical_person_id
      : request.type === "relationship" ? value.source_person_id : value.canonical_person_id;
    if (personId) await focus({ canonical_person_id: personId }, "person", null, null, { ...request, weaker });
  }, [focus]);
  const graphIsCurrent = graph.binding?.revision === snapshot?.graph_revision && graph.binding?.asOf === snapshot?.as_of;
  const visibleGraph = graphIsCurrent ? graph : { people: [], relationships: [], cluster: null };
  return { controller, get, scope, period, setPeriod, collection, setCollection, discovery, discover, graph: visibleGraph, selected: graphIsCurrent ? selected : null, setSelected, focus, project, loading, error, nextGraphPage, resetCanvas: () => { requests.current.graph?.abort(); overviewBinding.current = null; setGraph({ people: [], relationships: [], cluster: null }); setSelected(null); setLoading(false); } };
}
