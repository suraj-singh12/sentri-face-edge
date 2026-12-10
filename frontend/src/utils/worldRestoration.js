import {
  buildWorldClusterQuery, buildWorldEventQuery, buildWorldEvidenceQuery, buildWorldPersonQuery,
  requireWorldClusterContract, requireWorldEventContract, requireWorldEvidenceContract, requireWorldPersonContract,
} from "./world.js";

// Retain logical addresses only. Every rendered record and every continuation
// token after a revision change must come from the replacement snapshot.
export function worldTrailAddress({ cluster, person, event, evidence, extra }) {
  const page = level => ({
    collection: level.collection,
    pageNumber: level.collections[level.collection]?.pageNumber || 1,
  });
  return {
    cluster: cluster?.active && cluster.summary && {
      digest: cluster.summary.membership_digest,
      member: cluster.summary.member_preview[0]?.canonical_person_id,
      ...page(cluster),
    },
    person: person?.active && { id: person.personId, ...page(person) },
    event: event?.active && { id: event.eventId, ...page(event) },
    evidence: evidence?.active && { id: evidence.evidenceId, origin: evidence.origin?.level, ...page(evidence) },
    relationship: extra?.type === "relationship" && {
      id: extra.value.relationship_id,
      person: extra.value.source_person_id,
    },
    pattern: extra?.type === "pattern" && {
      type: extra.value.pattern_type, method: extra.value.explanation.method,
      subjects: extra.value.subject_ids,
    },
  };
}

export async function restoreWorldTrail({ trail, scope, binding, read }) {
  const restored = {};
  if (!trail) return restored;
  async function page(build, validate, identity, collection, pageNumber = 1, find) {
    let cursor;
    const cursors = [];
    let current = 0;
    const visited = new Set();
    do {
      if (visited.has(cursor)) throw new Error("World returned a repeated continuation cursor.");
      visited.add(cursor);
      cursors.push(cursor ?? null);
      const query = { ...binding, ...identity, collection, cursor };
      const payload = await read(build(query));
      // The existing EVIDENCE detail contract also returns a bounded, empty
      // page when a correction has retired the addressed evidence generation.
      if (identity.evidenceId && payload.contract === "sentriface.world-graph" && payload.contract_version === 2
        && payload.returned_detail_level === "EVIDENCE" && payload.focus?.type === "EVIDENCE"
        && payload.focus.id === identity.evidenceId && payload.graph_revision === binding.revision
        && payload.as_of === binding.asOf && payload.pagination?.EVIDENCE?.total_count === 0
        && payload.scope_totals?.evidence === 0 && payload.evidence?.length === 0) return null;
      const data = validate(payload, { ...query, resolveAlias: true });
      if (data.as_of !== binding.asOf) throw new Error("The World snapshot changed during restoration.");
      current++;
      if (find ? find(data) : current >= pageNumber) return { data, pageNumber: current, cursors };
      cursor = data.pagination[collection].next_cursor;
      if (!cursor && !find) return { data, pageNumber: current, cursors };
    } while (cursor);
    return null;
  }
  const personPage = (id, collection, number, find) => page(
    buildWorldPersonQuery, requireWorldPersonContract, { personId: id }, collection, number, find,
  );
  try {
    if (trail.cluster) {
      const { member, digest, collection, pageNumber } = trail.cluster;
      if (!member || !digest) return restored;
      const { data } = await personPage(member, "RELATIONSHIPS", 1);
      const cluster = data.people[0].cluster_memberships.find(item => item.membership_digest === digest);
      if (!cluster) return restored;
      restored.cluster = await page(buildWorldClusterQuery, requireWorldClusterContract,
        { clusterId: cluster.cluster_id }, collection, pageNumber);
    }
    if (trail.person) {
      const found = await personPage(trail.person.id, trail.person.collection, trail.person.pageNumber);
      const root = found.data.people[0];
      if (trail.cluster && !root.cluster_memberships.some(m => m.membership_digest === trail.cluster.digest)) return restored;
      if (!root.allowed_actions?.includes("OPEN")) return restored;
      restored.person = found;
    }
    if (trail.relationship) {
      const { id, person } = trail.relationship;
      const found = await personPage(person, "RELATIONSHIPS", 1,
        data => data.relationships.some(item => item.relationship_id === id));
      if (!found) return restored;
      restored.extra = { type: "relationship", value: found.data.relationships.find(item => item.relationship_id === id), binding };
    }
    if (trail.pattern) {
      const pattern = scope.patterns.find(item => item.pattern_type === trail.pattern.type
        && item.explanation.method === trail.pattern.method
        && JSON.stringify(item.subject_ids) === JSON.stringify(trail.pattern.subjects));
      if (!pattern) return restored;
      restored.extra = { type: "pattern", value: pattern, binding };
    }
    if (trail.event) {
      const { id, collection, pageNumber } = trail.event;
      if (!restored.person) return restored;
      const personId = restored.person.data.people[0].canonical_person_id;
      const present = await page(buildWorldEventQuery, requireWorldEventContract, { eventId: id },
        "PARTICIPANTS", 1, data => data.events[0].participants.some(item => item.person_id === personId));
      if (!present) return restored;
      restored.event = collection === "PARTICIPANTS" && present.pageNumber === pageNumber ? present
        : await page(buildWorldEventQuery, requireWorldEventContract, { eventId: id }, collection, pageNumber);
    }
    if (trail.evidence) {
      const { id, origin, collection, pageNumber } = trail.evidence;
      const found = await page(buildWorldEvidenceQuery, requireWorldEvidenceContract, { evidenceId: id }, collection, pageNumber);
      if (!found) return restored;
      const detail = found.data.evidence[0];
      if (origin === "CLUSTER") {
        // Issue #122 A14: evidence opened from a cluster's Evidence tab returns to that cluster.
        if (!restored.cluster) return restored;
      } else if (origin === "RELATIONSHIP") {
        const edge = restored.extra?.value;
        if (!edge || ![edge.source_person_id, edge.target_person_id].every(pid => detail.effective_endpoints.includes(pid))) return restored;
      } else if (!restored.event || !detail.supporting_references.some(ref =>
        ref.source_entity_type === "OBSERVATION" && ref.source_entity_id === trail.event.id)) return restored;
      restored.evidence = found;
    }
  } catch (error) {
    const unavailable = error?.status === 400 && /World (cluster|person|event|evidence) is unavailable/i.test(error.message);
    if (!unavailable && error?.status !== 404 && error?.status !== 410) throw error;
  }
  return restored;
}
