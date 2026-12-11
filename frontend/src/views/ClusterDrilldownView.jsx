import { WorldPagerControls } from "../components/WorldPagerControls.jsx";
import { ActionIcon, Loader, Tooltip } from "@mantine/core";
import { IconCalendarEvent, IconChevronRight, IconLink, IconMapPin, IconNote, IconRefresh } from "@tabler/icons-react";

import { SfNote, SfTag } from "../components/R4Layout.jsx";
import { WorldPortrait } from "../components/WorldPortrait.jsx";
import { formatEventDate, formatOccurrence } from "../utils.js";
import { evidenceCounts, evidenceFinding, evidenceLabel, relationshipNames, PERSON_STATUS_LABELS } from "../utils/operatorLanguage.js";

// Issue #122 A5: r4 cluster Inspector (world.js drill "cluster"): kind tag and title, three
// metric cards, a collapsed factual explanation, collection tabs with counts, compact rows that
// open the next level, and a page line. Every value comes from the World Cluster contract.
// The product's activity measurement counts each member once per Event they appear at, so it is
// labelled "Event appearances" in the explanation. Issue #122 A14 adds r4's Evidence and Event
// contributions tabs: every current evidence record of the listed member relationships, and the
// distinct finalized Events whose co-presence evidence connects members, each from the backend.

const CLUSTER_COLLECTIONS = [
  { label: "Members", value: "MEMBERS", noun: "members" },
  { label: "Relationships", value: "RELATIONSHIPS", noun: "relationships" },
  { label: "Evidence", value: "EVIDENCE", noun: "evidence records" },
  { label: "Event contributions", value: "EVENTS", noun: "Event contributions" },
];
const NOUNS = Object.fromEntries(CLUSTER_COLLECTIONS.map(({ value, noun }) => [value, noun]));
const EVIDENCE_ICONS = { CO_OBSERVED: IconCalendarEvent, NOTE_REFERENCE: IconNote, MANUAL_ASSOCIATION: IconLink };

const plural = (count, word, many = `${word}s`) => `${Number(count || 0)} ${Number(count) === 1 ? word : many}`;

export function ClusterDrilldownView({
  cluster,
  onBack,
  onRefresh,
  onCollection,
  onNextPage,
  onOpenPerson, onOpenRelationship, onOpenEvidence, onOpenEvent,
}) {
  const collectionState = cluster.collections[cluster.collection];
  const data = collectionState?.data;
  const summary = cluster.summary || data?.clusters?.[0] || null;
  const page = data?.pagination?.[cluster.collection] || null;

  if (!summary && collectionState?.loading) {
    return <div className="world-drill world-cluster-shell" role="status"><Loader size="sm" /><span className="sf-cap">Loading this cluster…</span></div>;
  }

  if (!summary) {
    return (
      <div className="world-drill world-cluster-shell">
        <SfNote tone="crit" role="alert">
          <b>This cluster could not be loaded.</b> {collectionState?.error?.message || "Try again in a moment."}{" "}
          <button type="button" className="sf-link" onClick={onRefresh}>Try again</button>
        </SfNote>
        <button type="button" className="sf-link" onClick={onBack}>Back to World</button>
      </div>
    );
  }

  // Every cluster page reports each collection's authoritative total, requested or not.
  const anyPagination = data?.pagination || Object.values(cluster.collections).find((item) => item?.data)?.data?.pagination || {};
  const counts = {
    MEMBERS: summary.member_count,
    RELATIONSHIPS: summary.evidence_basis.relationship_count,
    EVIDENCE: summary.evidence_basis.evidence_count,
    EVENTS: anyPagination.EVENTS?.total_count,
  };
  const effectiveFilters = data?.effective_filters || cluster.binding?.filters;
  return (
    <div className="world-drill world-cluster-shell" data-world-level="CLUSTER">
      <div className="world-drill-kind">
        <SfTag>Cluster</SfTag>
        <span className="sf-grow" />
        {collectionState?.loading ? <Loader size={14} /> : null}
        <Tooltip label="Read this cluster again">
          <ActionIcon variant="subtle" color="gray" size="sm" onClick={onRefresh} disabled={collectionState?.loading} aria-label="Refresh Cluster"><IconRefresh size={14} /></ActionIcon>
        </Tooltip>
      </div>
      <h2 className="world-drill-title">Evidence-connected cluster</h2>
      <div className="world-drill-metrics" data-count="3">
        <div><b>{summary.member_count}</b><span>Members</span></div>
        <div><b>{summary.evidence_basis.relationship_count}</b><span>Relationships</span></div>
        <div><b>{summary.evidence_basis.evidence_count}</b><span>Evidence</span></div>
      </div>
      <ClusterExplanation summary={summary} effectiveFilters={effectiveFilters} />

      {collectionState?.error ? (
        <SfNote tone="warn" role="alert">The {NOUNS[cluster.collection]} page could not be loaded. {collectionState.error.message}</SfNote>
      ) : null}

      <div className="world-drill-tabs" role="tablist" aria-label="Cluster collection">
        {CLUSTER_COLLECTIONS.map(({ label, value }) => (
          <button key={value} type="button" role="tab" aria-selected={cluster.collection === value} disabled={collectionState?.loading}
            onClick={() => cluster.collection !== value && onCollection(value)}>
            {label}{counts[value] != null ? <span className="world-drill-tab-count">{counts[value]}</span> : null}
          </button>
        ))}
      </div>
      <div className="world-drill-rows world-cluster-collection" role="tabpanel">
        {collectionState?.loading && !data ? (
          <div className="world-drill-loading" role="status"><Loader size={16} /><span className="sf-cap">Loading {NOUNS[cluster.collection]}…</span></div>
        ) : cluster.collection === "MEMBERS" ? (
          <ClusterMembers people={data?.people || []} page={page} onOpenPerson={onOpenPerson} />
        ) : cluster.collection === "EVIDENCE" ? (
          <ClusterEvidence evidence={data?.evidence || []} page={page} onOpenEvidence={onOpenEvidence} />
        ) : cluster.collection === "EVENTS" ? (
          <ClusterEvents events={data?.events || []} page={page} onOpenEvent={onOpenEvent} />
        ) : (
          <ClusterRelationships relationships={data?.relationships || []} page={page} onOpenRelationship={onOpenRelationship} />
        )}
      </div>
      <div className="world-drill-pager">
        <span className="sf-cap">{page ? `Page ${collectionState.pageNumber} · ${page.returned_count} of ${page.total_count}` : ""}</span>
        <WorldPagerControls hideWhenEmpty
          hasPrevious={collectionState?.pageNumber > 1} hasNext={Boolean(page?.next_cursor)}
          loading={collectionState?.loading} onPage={onNextPage} />
      </div>
    </div>
  );
}

function ClusterMembers({ people, page, onOpenPerson }) {
  if (!people.length) return <ClusterEmpty page={page} noun="members" />;
  return people.map((person) => {
    const inactive = person.lifecycle_state !== "ACTIVE";
    const activity = person.analytics_state === "LOADED"
      ? `${plural(person.activity_summary.finalized_event_count, "Event")} · ${plural(person.intelligence_summary.relationship_count, "relationship")} · ${person.intelligence_summary.relationship_evidence_count} evidence`
      : "Activity unavailable";
    return (
      <button
        key={person.canonical_person_id}
        type="button"
        className="world-row world-cluster-member-row"
        data-lifecycle={person.lifecycle_state}
        onClick={() => onOpenPerson(person)}
        aria-label={`${person.display_name}${inactive ? `, ${PERSON_STATUS_LABELS[person.lifecycle_state]}` : ""}`}
        aria-describedby={`cluster-member-${person.canonical_person_id}`}
      >
        <WorldPortrait person={person} size={30} />
        <span className="world-row-main">
          <span className="world-drill-row-name" title={person.display_name}>{person.display_name}</span>
          <span className="sf-cap" id={`cluster-member-${person.canonical_person_id}`} title={activity}>{activity}</span>
        </span>
        {inactive ? <SfTag>{PERSON_STATUS_LABELS[person.lifecycle_state]}</SfTag> : null}
        <IconChevronRight size={12} aria-hidden="true" />
      </button>
    );
  });
}

function ClusterRelationships({ relationships, page, onOpenRelationship }) {
  if (!relationships.length) return <ClusterEmpty page={page} noun="relationships" />;
  return relationships.map((relationship) => (
    <button
      key={relationship.relationship_id}
      type="button"
      className="world-row world-cluster-relationship-row"
      data-directionality={relationship.directionality}
      onClick={() => onOpenRelationship(relationship)}
    >
      <span className="world-drill-faces">
        {[["source", relationship.source_person_id], ["target", relationship.target_person_id]].map(([end, id]) =>
          <WorldPortrait key={id} size={24} person={{ display_name: relationship[`${end}_display_name`], display: relationship.endpoint_displays?.[id] }} />
        )}
      </span>
      <span className="world-row-main">
        <span className="world-drill-row-name">{relationshipNames(relationship)}</span>
        <span className="sf-cap">{evidenceCounts(relationship)}</span>
        <span className="sf-cap">Last recorded {formatEventDate(relationship.last_occurrence_at)}</span>
      </span>
      <span className="world-drill-count" title={plural(relationship.evidence_count, "piece") + " of evidence"}>{relationship.evidence_count}</span>
      <IconChevronRight size={12} aria-hidden="true" />
    </button>
  ));
}

// r4 evidRow: the record's kind and date, then who it connects. The record ID stays out of the row.
function ClusterEvidence({ evidence, page, onOpenEvidence }) {
  if (!evidence.length) return <ClusterEmpty page={page} noun="evidence records" />;
  return evidence.map((item) => {
    const Icon = EVIDENCE_ICONS[item.evidence_type] || IconLink;
    const dated = item.occurrence_bounds?.first;
    return (
      <button key={item.evidence_id} type="button" className="world-row world-cluster-evidence-row" data-evidence-type={item.evidence_type}
        onClick={() => onOpenEvidence?.(item)} disabled={!onOpenEvidence}>
        <Icon size={15} aria-hidden="true" className="world-drill-row-icon" />
        <span className="world-row-main">
          <span className="world-drill-row-name">{evidenceLabel(item.evidence_type)} · {dated ? formatOccurrence(item) : "Date not recorded"}</span>
          <span className="sf-cap" title={evidenceFinding(item)}>{evidenceFinding(item)}</span>
        </span>
        <IconChevronRight size={12} aria-hidden="true" />
      </button>
    );
  });
}

// r4 eventRow: title, date and place, then distinct participants and media. Opening it uses the
// existing Event navigation, which returns to this cluster.
function ClusterEvents({ events, page, onOpenEvent }) {
  if (!events.length) return <ClusterEmpty page={page} noun="Event contributions" />;
  return events.map((event) => {
    const title = event.context_summary?.occasion || event.context_summary?.event_type || "Event";
    return (
      <button key={event.event_id} type="button" className="world-row world-cluster-event-row"
        onClick={() => onOpenEvent?.(event.event_id)} disabled={!onOpenEvent} aria-label={`${title}, ${formatOccurrence(event)}`}>
        <IconCalendarEvent size={15} aria-hidden="true" className="world-drill-row-icon" />
        <span className="world-row-main">
          <span className="world-drill-row-name">{title}</span>
          <span className="sf-cap">{formatOccurrence(event)} · <IconMapPin size={11} aria-hidden="true" /> {event.location || "Location not recorded"}</span>
          <span className="sf-cap">{plural(event.participant_summary.total_count, "participant")} · {plural(event.media_summary.total_count, "media item")}</span>
        </span>
        <IconChevronRight size={12} aria-hidden="true" />
      </button>
    );
  });
}

function ClusterEmpty({ page, noun }) {
  return <p className="sf-cap world-drill-empty">{page && page.total_count > 0 ? `No ${noun} on this page.` : `This cluster has no ${noun} in the current scope.`}</p>;
}

// r4 explain("Why this cluster exists", "Factual explanation", …, false): collapsed by default.
function ClusterExplanation({ summary, effectiveFilters }) {
  const explanation = summary.explanation;
  const basis = summary.evidence_basis;
  const first = explanation.first_occurrence_at ? formatEventDate(explanation.first_occurrence_at) : null;
  const last = explanation.last_occurrence_at ? formatEventDate(explanation.last_occurrence_at) : null;
  const typeCounts = Object.entries(basis.evidence_type_counts || {}).map(([type, count]) => `${count} ${{ CO_OBSERVED: "seen together", NOTE_REFERENCE: "note mentions", MANUAL_ASSOCIATION: "manual links" }[type] || "other records"}`);
  const rows = [
    ["Ranking", `Ranked by members, then evidence, then Event appearances, within ${effectiveScopeLabel(effectiveFilters).toLowerCase()}.`],
    ["How people are grouped", summary.grouping_algorithm === "EVIDENCE_CONNECTED_COMPONENT"
      ? "People joined, directly or through others, by relationships in this scope." : explanation.summary],
    ["When", first && last ? (first === last ? first : `${first} to ${last}`) : "No dated evidence"],
    ["Scope", effectiveScopeLabel(effectiveFilters)],
    ["Facts", [plural(summary.member_count, "member"), plural(basis.relationship_count, "relationship"), plural(basis.evidence_count, "evidence record"), typeCounts.length ? typeCounts.join(", ") : null].filter(Boolean)],
    ["Event activity", `${plural(summary.activity_summary.member_event_contributions, "Event appearance")} by ${plural(summary.activity_summary.active_member_count, "member")} (a person counts once per Event)`],
    ["Strongest relationships", basis.strongest_relationships.map((relationship) =>
      `${relationship.source_display_name || "Unnamed"} · ${relationship.target_display_name || "Unnamed"} (${relationship.evidence_count})`)],
    explanation.threshold ? ["Threshold", thresholdLabel(explanation.threshold)] : null,
    ["Limitations", explanation.limitations],
  ].filter(Boolean);
  return (
    <details className="world-drill-explain">
      <summary><span className="world-drill-explain-title">Why this cluster exists</span><span className="sf-cap">Factual explanation</span></summary>
      <dl className="world-drill-facts">
        {rows.map(([label, value]) => [
          <dt key={`${label}-k`}>{label}</dt>,
          <dd key={`${label}-v`}>{Array.isArray(value) ? value.map((item) => <div key={item}>{item}</div>) : value}</dd>,
        ])}
      </dl>
    </details>
  );
}

function thresholdLabel(threshold) {
  if (typeof threshold !== "object") return String(threshold);
  const strength = Number(threshold.minimum_relationship_strength || 1);
  const parts = [`A relationship qualifies with at least ${plural(strength, "evidence record")}`];
  if (threshold.minimum_members) parts.push(`a cluster has at least ${threshold.minimum_members} people`);
  return parts.join("; ") + ".";
}

function effectiveScopeLabel(filters = {}) {
  const parts = [];
  if (filters.recent_activity) parts.push(String(filters.recent_activity).replace(/[_-]+/g, " ").toLowerCase().replace(/^\w/, (letter) => letter.toUpperCase()));
  else if (filters.date_from || filters.date_to) parts.push(`${(filters.date_from ? formatEventDate(filters.date_from) : "Start")} to ${(filters.date_to ? formatEventDate(filters.date_to) : "now")}`);
  else parts.push("All recorded time");
  parts.push(filters.locations?.length ? filters.locations.join(", ") : "all locations");
  if (filters.missing_location === "EXCLUDE") parts.push("Events without a location left out");
  return parts.join(" · ");
}

