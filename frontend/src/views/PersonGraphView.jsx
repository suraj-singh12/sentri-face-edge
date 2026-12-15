import { useEffect, useMemo, useRef, useState } from "react";
import { ActionIcon, Button, Loader, SegmentedControl, Tooltip, VisuallyHidden } from "@mantine/core";
import { IconArrowLeft, IconChevronLeft, IconChevronRight, IconGlobe, IconLink, IconMinus, IconNotes, IconPlus, IconRefresh, IconUsers } from "@tabler/icons-react";

import { PersonFace } from "../components/PersonChip.jsx";
import { SfEmpty, SfNote, SfTag } from "../components/R4Layout.jsx";
import { formatEventDate, mediaUrl } from "../utils.js";
import { PERSON_STATUS_LABELS, evidenceLabel } from "../utils/operatorLanguage.js";
import { graphNodeNavigation } from "../utils/personGraph.js";
import { fitGraphCamera, layoutPersonGraph } from "../utils/personGraphLayout.js";

// Issue #122 A1: r4 Connections graph. Circular portraits with names underneath, edge width for
// evidence weight, and an Inspector for everything else. Graph membership, edges and lifecycle
// permissions come unchanged from the backend Person Graph contract.

const MIN_ZOOM = 0.35;
const MAX_ZOOM = 4;
const NODE_RADIUS = 30;
const ROOT_RADIUS = 40;
const PRIORITY_TAGS = { important: { label: "Important", tone: "info" }, high: { label: "Important", tone: "info" }, suspicious: { label: "Suspicious", tone: "warn" }, watch: { label: "Suspicious", tone: "warn" } };

const otherEnd = (edge, rootId) => (edge.source_person_id === rootId ? edge.target_person_id : edge.source_person_id);
const plural = (count, word) => `${count} ${word}${Number(count) === 1 ? "" : "s"}`;

// Plain-language summary of why two people are connected, from the edge's evidence counts.
export function connectionLine(edge) {
  const counts = edge.provenance_summary?.evidence_type_counts || {};
  const types = edge.evidence_types.length ? edge.evidence_types : Object.keys(counts);
  return types.map((type) => {
    const count = Number(counts[type] || 0);
    if (type === "CO_OBSERVED" && count > 1) return `${evidenceLabel(type)} ${count} times`;
    return evidenceLabel(type);
  }).join(" · ") || "Evidence record";
}

function priorityTag(person) {
  return PRIORITY_TAGS[String(person?.metadata?.importance || "").trim().toLowerCase()] || null;
}

function Weight({ count }) {
  return (
    <span className="people-connection-weight" title={plural(count, "evidence source")}>
      <VisuallyHidden component="span">{plural(count, "evidence source")}</VisuallyHidden>
      {[0, 1, 2, 3].map((index) => <span key={index} data-supported={index < count} aria-hidden="true" />)}
    </span>
  );
}

function nameLines(name) {
  if (name.length <= 18) return [name, null];
  const first = name.split(/[ ,]/).slice(0, 2).join(" ");
  return [first, name.slice(first.length).replace(/^[ ,]+/, "") || null];
}

const initials = (name) => String(name || "?").split(/\s+/).filter(Boolean).map((word) => word[0]).slice(0, 2).join("").toUpperCase();

export function PersonGraphView({ state, people = [], profileEvidence = null, onBack, onRefresh, onOpenNode, onOpenProfile, onOpenEncounter, onShowInWorld }) {
  const graph = state.data;
  const svgRef = useRef(null);
  const dragRef = useRef(null);
  const [filter, setFilter] = useState("all");
  const [selectedId, setSelectedId] = useState(null);
  const [failedImages, setFailedImages] = useState(() => new Set());
  const rootId = graph?.root_person_id;

  const rootEdges = useMemo(() => (graph?.edges || []).filter((edge) =>
    edge.source_person_id === rootId || edge.target_person_id === rootId), [graph?.edges, rootId]);
  const shownEdges = useMemo(() => (filter === "strong"
    ? rootEdges.filter((edge) => Number(edge.evidence_count) >= 2) : rootEdges), [filter, rootEdges]);
  // Edges between the other people are drawn dashed and never become the root's own connections.
  const otherEdges = useMemo(() => (graph?.edges || []).filter((edge) =>
    edge.source_person_id !== rootId && edge.target_person_id !== rootId), [graph?.edges, rootId]);
  const shownIds = useMemo(() => new Set([rootId, ...shownEdges.map((edge) => otherEnd(edge, rootId))]), [rootId, shownEdges]);
  const shownNodes = useMemo(() => (graph?.nodes || []).filter((node) => shownIds.has(node.person_id)), [graph?.nodes, shownIds]);
  const layout = useMemo(() => layoutPersonGraph(shownNodes, rootId), [shownNodes, rootId]);
  const [camera, setCamera] = useState(() => fitGraphCamera(layout));

  // Fit keeps the backend layout. On a narrow canvas it frames the people shown instead of the
  // whole layout, so portraits and names stay legible.
  const fitCamera = () => {
    const width = svgRef.current?.getBoundingClientRect().width || 0;
    const points = Object.values(layout.positions);
    if (!width || width >= 700 || !points.length) return fitGraphCamera(layout);
    const pad = 90;
    const xs = points.map((point) => point.x), ys = points.map((point) => point.y);
    const x = Math.min(...xs) - pad, y = Math.min(...ys) - pad;
    return { x, y, width: Math.max(...xs) + pad - x, height: Math.max(...ys) + pad + 30 - y };
  };
  useEffect(() => {
    setCamera(fitCamera());
  }, [graph?.graph_revision, rootId, layout.height, layout.width, shownEdges.length > 0]);
  useEffect(() => { setSelectedId(null); setFilter("all"); }, [graph?.graph_revision, rootId]);
  useEffect(() => { if (selectedId && !shownIds.has(selectedId)) setSelectedId(null); }, [selectedId, shownIds]);

  const peopleById = useMemo(() => new Map(people.map((person) => [person.person_id, person])), [people]);
  const nodesById = useMemo(() => new Map((graph?.nodes || []).map((node) => [node.person_id, node])), [graph?.nodes]);
  const rootNode = nodesById.get(rootId);
  const selectedEdge = selectedId ? shownEdges.find((edge) => otherEnd(edge, rootId) === selectedId) : null;
  const near = useMemo(() => (selectedEdge ? new Set([rootId, selectedId]) : null), [selectedEdge, rootId, selectedId]);

  const zoomAt = (factor, clientX, clientY) => {
    const bounds = svgRef.current?.getBoundingClientRect();
    if (!bounds?.width || !bounds?.height) return;
    setCamera((current) => {
      const currentZoom = layout.width / current.width;
      const nextZoom = Math.max(MIN_ZOOM, Math.min(MAX_ZOOM, currentZoom * factor));
      const nextWidth = layout.width / nextZoom;
      const nextHeight = nextWidth * (bounds.height / bounds.width);
      const ratioX = (clientX - bounds.left) / bounds.width;
      const ratioY = (clientY - bounds.top) / bounds.height;
      const anchorX = current.x + ratioX * current.width;
      const anchorY = current.y + ratioY * current.height;
      return { x: anchorX - ratioX * nextWidth, y: anchorY - ratioY * nextHeight, width: nextWidth, height: nextHeight };
    });
  };
  const zoomFromCenter = (factor) => {
    const bounds = svgRef.current?.getBoundingClientRect();
    if (bounds) zoomAt(factor, bounds.left + bounds.width / 2, bounds.top + bounds.height / 2);
  };
  const beginPan = (event) => {
    if (event.button !== 0) return;
    event.currentTarget.setPointerCapture(event.pointerId);
    dragRef.current = { pointerId: event.pointerId, x: event.clientX, y: event.clientY, camera, moved: false };
  };
  const movePan = (event) => {
    const drag = dragRef.current;
    const bounds = svgRef.current?.getBoundingClientRect();
    if (!drag || drag.pointerId !== event.pointerId || !bounds?.width || !bounds?.height) return;
    drag.moved = drag.moved || Math.abs(event.clientX - drag.x) + Math.abs(event.clientY - drag.y) > 3;
    setCamera({
      ...drag.camera,
      x: drag.camera.x - (event.clientX - drag.x) * (drag.camera.width / bounds.width),
      y: drag.camera.y - (event.clientY - drag.y) * (drag.camera.height / bounds.height),
    });
  };
  const endPan = (event) => {
    const drag = dragRef.current;
    if (drag?.pointerId !== event.pointerId) return;
    dragRef.current = null;
    // A click on the empty canvas (not a drag) clears the selection, as in r4.
    if (!drag.moved && event.type === "pointerup") setSelectedId(null);
  };

  const openProfile = (node) => { if (graphNodeNavigation(node).allowed) onOpenProfile?.(node); };

  if (!graph && state.loading) {
    return <div className="pg-loading" role="status"><Loader size="sm" /><span className="sf-cap">Loading connections…</span></div>;
  }

  if (!graph) {
    return (
      <div className="pg-shell">
        <div className="pg-bar"><Button size="compact-sm" variant="subtle" leftSection={<IconArrowLeft size={15} />} onClick={onBack}>Back to profile</Button></div>
        <SfNote tone="crit" role="alert">
          <b>The connections graph could not be loaded.</b> {state.error?.message || "Try again in a moment."}{" "}
          <Button size="compact-xs" variant="default" onClick={onRefresh}>Try again</Button>
        </SfNote>
      </div>
    );
  }

  const rootName = rootNode?.display_name || "This person";
  const firstName = rootName.split(" ")[0];
  return (
    <div className="pg-shell" data-contract="sentriface.person-graph">
      <div className="pg-bar">
        <ActionIcon variant="subtle" color="gray" onClick={onBack} aria-label="Back to person profile" title="Back to profile"><IconArrowLeft size={17} /></ActionIcon>
        <span className="pg-crumb"><span className="sf-cap">People</span><span className="sf-cap" aria-hidden="true">/</span><span className="sf-cap">{rootName}</span><span className="sf-cap" aria-hidden="true">/</span><h2>Connections graph</h2></span>
        <span className="sf-grow" />
        {state.loading ? <Loader size={16} /> : null}
        <SegmentedControl size="xs" aria-label="Evidence needed" value={filter} onChange={setFilter}
          data={[{ value: "all", label: "All" }, { value: "strong", label: "Stronger only" }]} />
        {onShowInWorld && <Button size="xs" variant="default" leftSection={<IconGlobe size={14} />} disabled={rootNode?.lifecycle_status !== "ACTIVE"}
          onClick={() => onShowInWorld(rootNode)}>Show in World</Button>}
        <Tooltip label="Read the connections again">
          <ActionIcon variant="subtle" color="gray" onClick={onRefresh} disabled={state.loading} aria-label="Refresh connections"><IconRefresh size={16} /></ActionIcon>
        </Tooltip>
      </div>
      {state.error ? <SfNote tone="warn" role="alert">The last refresh failed. These connections are from the previous read. {state.error.message}</SfNote> : null}
      <div className="pg-work">
        <div className="pg-canvas">
          {shownEdges.length ? <>
            <svg ref={svgRef} className="pg-svg" viewBox={`${camera.x} ${camera.y} ${camera.width} ${camera.height}`}
              role="group" aria-label={`Connections of ${rootName}`}
              onPointerMove={movePan} onPointerUp={endPan} onPointerCancel={endPan}
              onWheel={(event) => { event.preventDefault(); zoomAt(event.deltaY < 0 ? 1.12 : 0.89, event.clientX, event.clientY); }}>
              <defs>
                {shownNodes.map((node) => {
                  const point = layout.positions[node.person_id];
                  const radius = node.person_id === rootId ? ROOT_RADIUS : NODE_RADIUS;
                  return point ? <clipPath key={node.person_id} id={`pg-clip-${node.person_id}`}><circle cx={point.x} cy={point.y} r={radius} /></clipPath> : null;
                })}
              </defs>
              <rect x={camera.x - camera.width} y={camera.y - camera.height} width={camera.width * 3} height={camera.height * 3}
                className="pg-pan" onPointerDown={beginPan} />
              <g className="pg-edges">
                {otherEdges.map((edge) => {
                  const source = layout.positions[edge.source_person_id];
                  const target = layout.positions[edge.target_person_id];
                  if (!source || !target) return null;
                  return <line key={edge.edge_id} x1={source.x} y1={source.y} x2={target.x} y2={target.y} className="pg-edge" data-weak="true" data-dim={Boolean(near)} aria-hidden="true" />;
                })}
                {shownEdges.map((edge) => {
                  const source = layout.positions[edge.source_person_id];
                  const target = layout.positions[edge.target_person_id];
                  if (!source || !target) return null;
                  const other = nodesById.get(otherEnd(edge, rootId));
                  const choose = () => setSelectedId(otherEnd(edge, rootId));
                  const label = `Connection between ${rootName} and ${other?.display_name || "this person"}, ${plural(edge.evidence_count, "piece")} of evidence`;
                  return (
                    <g key={edge.edge_id} role="button" tabIndex={0} aria-label={label} aria-pressed={selectedEdge?.edge_id === edge.edge_id}
                      onClick={(event) => { event.stopPropagation(); choose(); }}
                      onKeyDown={(event) => { if (["Enter", " "].includes(event.key)) { event.preventDefault(); choose(); } }}>
                      <title>{`${rootName} — ${other?.display_name || ""}`}</title>
                      <line x1={source.x} y1={source.y} x2={target.x} y2={target.y} className="pg-edge" strokeWidth={Math.min(1.5 + Number(edge.relationship_strength) * 1.3, 8)}
                        data-selected={selectedEdge?.edge_id === edge.edge_id} data-dim={Boolean(near) && selectedEdge?.edge_id !== edge.edge_id}
                        data-directionality={edge.directionality} aria-hidden="true" />
                      <line x1={source.x} y1={source.y} x2={target.x} y2={target.y} className="pg-edge-hit" aria-hidden="true" />
                    </g>
                  );
                })}
              </g>
              <g className="pg-nodes">
                {shownNodes.map((node) => {
                  const point = layout.positions[node.person_id];
                  if (!point) return null;
                  const isRoot = node.person_id === rootId;
                  const radius = isRoot ? ROOT_RADIUS : NODE_RADIUS;
                  const inactive = node.lifecycle_status !== "ACTIVE";
                  const status = PERSON_STATUS_LABELS[node.lifecycle_status];
                  const navigation = graphNodeNavigation(node);
                  const src = node.representative_media_reference && !failedImages.has(node.person_id) ? mediaUrl(node.representative_media_reference) : null;
                  const [first, second] = nameLines(node.display_name);
                  const watch = !inactive && priorityTag(peopleById.get(node.person_id))?.tone === "warn";
                  const select = () => setSelectedId(isRoot ? null : node.person_id);
                  return (
                    <g key={node.person_id} className="pg-node" data-root={isRoot} data-lifecycle={node.lifecycle_status}
                      data-navigation-allowed={navigation.allowed} data-selected={selectedId === node.person_id}
                      data-dim={Boolean(near) && !near.has(node.person_id)}
                      role={inactive ? "img" : "button"} tabIndex={inactive ? undefined : 0}
                      aria-label={inactive ? `${node.display_name}, ${String(status || "historical").toLowerCase()}, not selectable` : `${node.display_name}${isRoot ? ", this person" : ""}`}
                      onClick={(event) => { event.stopPropagation(); if (!inactive) select(); }}
                      onDoubleClick={() => openProfile(node)}
                      onKeyDown={(event) => { if (!inactive && ["Enter", " "].includes(event.key)) { event.preventDefault(); select(); } }}>
                      <title>{inactive ? `${node.display_name} is ${String(status).toLowerCase()}. Their connections are kept for the record.` : navigation.allowed ? `${node.display_name}. Double-click to open their profile.` : node.display_name}</title>
                      {src
                        ? <image href={src} x={point.x - radius} y={point.y - radius} width={radius * 2} height={radius * 2} preserveAspectRatio="xMidYMin slice"
                          clipPath={`url(#pg-clip-${node.person_id})`} onError={() => setFailedImages((current) => new Set(current).add(node.person_id))} />
                        : <><circle cx={point.x} cy={point.y} r={radius} className="pg-node-blank" /><text x={point.x} y={point.y + 5} textAnchor="middle" className="pg-initials">{initials(node.display_name)}</text></>}
                      <circle cx={point.x} cy={point.y} r={radius + 1.5} className="pg-ring" />
                      {watch ? <circle cx={point.x + radius * 0.72} cy={point.y - radius * 0.72} r={5.5} className="pg-watch" /> : null}
                      <text x={point.x} y={point.y + radius + 16} textAnchor="middle" className="pg-name">{first}</text>
                      {second ? <text x={point.x} y={point.y + radius + 30} textAnchor="middle" className="pg-name">{second}</text> : null}
                      {inactive ? <text x={point.x} y={point.y + radius + (second ? 44 : 30)} textAnchor="middle" className="pg-state">{status}</text> : null}
                    </g>
                  );
                })}
              </g>
            </svg>
            <div className="pg-controls">
              <ActionIcon variant="default" aria-label="Zoom out" title="Zoom out" onClick={() => zoomFromCenter(0.82)}><IconMinus size={14} /></ActionIcon>
              <ActionIcon variant="default" aria-label="Zoom in" title="Zoom in" onClick={() => zoomFromCenter(1.22)}><IconPlus size={14} /></ActionIcon>
              <Button size="xs" variant="default" aria-label="Fit graph" title="Fit everything in view" onClick={() => setCamera(fitCamera())}>Fit</Button>
            </div>
            <div className="pg-legend">
              <span>Solid lines: connections of {firstName}</span>
              {otherEdges.length ? <span>Dashed: connections between the others</span> : null}
              <span>Double-click a person to open their profile</span>
            </div>
          </> : (
            <SfEmpty icon={IconUsers} title={rootEdges.length ? "No stronger connections" : "No connections recorded"}>
              {rootEdges.length ? "Every connection here rests on a single piece of evidence. Choose All to see them." : `${rootName} has not been seen with anyone, mentioned in a note, or linked by an operator.`}
            </SfEmpty>
          )}
        </div>
        <aside className="pg-inspector" aria-label="Connection details">
          {selectedEdge
            ? <ConnectionInspector edge={selectedEdge} root={rootNode} other={nodesById.get(selectedId)}
              evidence={profileEvidence?.personId === rootId ? profileEvidence : null}
              onBack={() => setSelectedId(null)} onOpenProfile={openProfile} onOpenNode={onOpenNode} onOpenEncounter={onOpenEncounter} />
            : <PersonInspector root={rootNode} person={peopleById.get(rootId)} edges={shownEdges} nodes={nodesById}
              onOpenProfile={openProfile} onPick={(edge) => setSelectedId(otherEnd(edge, rootId))} />}
        </aside>
      </div>
    </div>
  );
}

function nodeFace(node, size) {
  return <PersonFace name={node?.display_name} size={size} src={node?.representative_media_reference ? mediaUrl(node.representative_media_reference) : null} />;
}

function PersonInspector({ root, person, edges: shown, nodes, onOpenProfile, onPick }) {
  if (!root) return null;
  // Strongest connections first, as in r4; the graph itself keeps the backend order.
  const edges = [...shown].sort((first, second) => Number(second.evidence_count) - Number(first.evidence_count)
    || String(nodes.get(otherEnd(first, root.person_id))?.display_name || "").localeCompare(String(nodes.get(otherEnd(second, root.person_id))?.display_name || "")));
  const summary = root.summary_intelligence || {};
  const tag = priorityTag(person);
  const facets = [person?.metadata?.rank, person?.metadata?.country].filter(Boolean).join(" · ");
  const lastSeen = summary.last_seen_at ? `Last seen ${formatEventDate(summary.last_seen_at)}` : summary.observation_count ? "Last seen · date unknown" : "No sightings yet";
  return (
    <div className="pg-insp">
      <div className="pg-insp-head">
        <PersonFace name={root.display_name} size={64} square src={root.representative_media_reference ? mediaUrl(root.representative_media_reference) : null} />
        <div className="sf-grow">
          <div className="pg-insp-name"><span>{root.display_name}</span>{tag ? <SfTag tone={tag.tone}>{tag.label}</SfTag> : null}
            {root.lifecycle_status !== "ACTIVE" ? <SfTag>{PERSON_STATUS_LABELS[root.lifecycle_status]}</SfTag> : null}</div>
          {facets ? <div className="sf-cap">{facets}</div> : null}
          <div className="sf-cap">{lastSeen}</div>
        </div>
      </div>
      <Button fullWidth size="xs" variant="default" mt={12} disabled={!graphNodeNavigation(root).allowed} onClick={() => onOpenProfile(root)}>Open profile</Button>
      <h4 className="pg-insp-h">Connections shown ({edges.length})</h4>
      {edges.length ? <div className="pg-rows">
        {edges.map((edge) => {
          const other = nodes.get(otherEnd(edge, root.person_id));
          return (
            <button type="button" key={edge.edge_id} className="pg-row" onClick={() => onPick(edge)} aria-label={`${other?.display_name || "Connection"}, ${connectionLine(edge)}`}>
              {nodeFace(other, 30)}
              <span className="pg-row-copy"><span className="pg-row-name">{other?.display_name}{other && other.lifecycle_status !== "ACTIVE" ? <SfTag>{PERSON_STATUS_LABELS[other.lifecycle_status]}</SfTag> : null}</span>
                <span className="sf-cap">{connectionLine(edge)}</span></span>
              <Weight count={Number(edge.evidence_count)} />
              <IconChevronRight size={12} aria-hidden="true" />
            </button>
          );
        })}
      </div> : <p className="sf-cap">None at the current settings.</p>}
    </div>
  );
}

function ConnectionInspector({ edge, root, other, evidence, onBack, onOpenProfile, onOpenNode, onOpenEncounter }) {
  const provenance = edge.provenance_summary || {};
  const counts = provenance.evidence_type_counts || {};
  const names = { [root.person_id]: root.display_name, [other?.person_id]: other?.display_name };
  const events = Number(provenance.distinct_encounter_count || counts.CO_OBSERVED || 0);
  const otherNavigation = graphNodeNavigation(other);
  const rows = [];
  if (counts.CO_OBSERVED || events) {
    rows.push({ key: "co", icon: IconUsers, title: events > 1 ? `Seen together at ${events} Events` : "Seen together at an Event",
      caption: provenance.latest_shared_encounter_at ? `Latest shared Event ${formatEventDate(provenance.latest_shared_encounter_at)}` : "Event date not recorded" });
  }
  if (counts.NOTE_REFERENCE) {
    const directions = Object.entries(provenance.note_reference_direction_counts || {}).map(([direction, count]) => {
      const [from, to] = direction.split("->");
      return direction === "UNDIRECTED" ? plural(count, "mention") : `${names[from] || "One person"} mentioned ${names[to] || "the other"}${count > 1 ? ` ${count} times` : ""}`;
    });
    rows.push({ key: "note", icon: IconNotes, title: counts.NOTE_REFERENCE > 1 ? `Mentioned in ${counts.NOTE_REFERENCE} notes` : "Mentioned in a note", caption: directions.join(" · ") || "A selected mention in a saved note" });
  }
  if (counts.MANUAL_ASSOCIATION) {
    rows.push({ key: "link", icon: IconLink, title: "Linked by an operator", caption: counts.MANUAL_ASSOCIATION > 1 ? `${counts.MANUAL_ASSOCIATION} manual links` : "A manual link recorded in People" });
  }
  return (
    <div className="pg-insp">
      <Button size="compact-xs" variant="subtle" color="gray" leftSection={<IconChevronLeft size={12} />} onClick={onBack}>All connections</Button>
      <div className="pg-pair">{nodeFace(root, 54)}<span className="pg-pair-link" aria-hidden="true" />{nodeFace(other, 54)}</div>
      <div className="pg-pair-names">{root.display_name} and {other?.display_name}</div>
      <div className="sf-cap pg-pair-count">{plural(edge.evidence_count, "piece")} of evidence{other && other.lifecycle_status !== "ACTIVE" ? ` · ${other.display_name} is ${String(PERSON_STATUS_LABELS[other.lifecycle_status]).toLowerCase()}` : ""}</div>
      <h4 className="pg-insp-h">Why they are connected</h4>
      {evidence ? <EvidenceList evidence={evidence} root={root} other={other} onOpenEncounter={onOpenEncounter} /> : <div className="pg-rows">
        {rows.map(({ key, icon: Icon, title, caption }) => (
          <div key={key} className="pg-row static"><Icon size={16} className="pg-row-icon" aria-hidden="true" />
            <span className="pg-row-copy"><span className="pg-row-name">{title}</span><span className="sf-cap">{caption}</span></span></div>
        ))}
      </div>}
      <p className="sf-cap pg-insp-foot">
        {edge.first_occurrence ? `First recorded ${formatEventDate(edge.first_occurrence)}` : "First recorded · date unknown"}
        {" · "}{edge.last_occurrence ? `Last recorded ${formatEventDate(edge.last_occurrence)}` : "last date unknown"}
      </p>
      <p className="sf-cap">Each item stands on its own. Open a profile to see the Events and notes behind it.</p>
      <div className="pg-insp-actions">
        <Button size="xs" variant="default" disabled={!graphNodeNavigation(root).allowed} onClick={() => onOpenProfile(root)} title={`Open ${root.display_name}`}>Open {root.display_name}</Button>
        <Button size="xs" variant="default" disabled={!otherNavigation.allowed} onClick={() => onOpenProfile(other)} title={otherNavigation.allowed ? `Open ${other.display_name}` : otherNavigation.restriction}>Open {other?.display_name}</Button>
        {otherNavigation.allowed ? <Button size="xs" variant="subtle" onClick={() => onOpenNode(other)}>Show {other.display_name.split(" ")[0]}’s connections</Button> : null}
      </div>
    </div>
  );
}

// r4 inspEdge evidence list. When the graph belongs to the open profile, its existing
// relationship read already lists each evidence record; nothing is recomputed here.
function EvidenceList({ evidence, root, other, onOpenEncounter }) {
  // A directed relationship (a note reference) carries its effective source after merges; each
  // record keeps its raw endpoints for provenance. Attribution uses the effective source.
  const items = evidence.relationships.filter((item) => item.person_id === other?.person_id).flatMap((item) => (item.evidence || [])
    .map((record) => ({ ...record, effective_source_person_id: item.directionality === "DIRECTED" ? item.source_person_id : null })));
  const isFromRoot = (item) => (item.effective_source_person_id
    ? item.effective_source_person_id === root.person_id || item.effective_source_person_id === evidence.personId
    : item.raw_source_person_id === root.person_id || item.raw_source_person_id === evidence.personId);
  const sightings = new Map((evidence.sightings || []).filter((item) => item.observation_id).map((item) => [item.observation_id, item]));
  if (!items.length) return <p className="sf-cap">The records behind this connection are listed on {other?.display_name}’s profile.</p>;
  const noteReferences = items.filter((item) => item.evidence_type === "NOTE_REFERENCE" && isFromRoot(item)).length;
  return (
    <div className="pg-rows">
      {items.map((item) => {
        if (item.evidence_type === "CO_OBSERVED") {
          const sighting = sightings.get(item.source_entity_id);
          const when = sighting?.date ? formatEventDate(sighting.date + "T00:00:00") : "Date not recorded";
          return (
            <button type="button" key={item.evidence_id} className="pg-row" title="Open this Event" onClick={() => onOpenEncounter?.(item.source_entity_id)}>
              {sighting?.image_path ? <img className="pg-ev-thumb" src={mediaUrl(sighting.image_path)} alt="" /> : <IconUsers size={16} className="pg-row-icon" aria-hidden="true" />}
              <span className="pg-row-copy"><span className="pg-row-name">{sighting?.event_occasion || "Shared Event"}</span>
                <span className="sf-cap">Seen together · {when}</span>
                {sighting?.place_seen ? <span className="sf-cap">{sighting.place_seen}{sighting.context?.context === "public" ? " · public setting" : ""}</span> : null}</span>
              <IconChevronRight size={12} aria-hidden="true" />
            </button>
          );
        }
        if (item.evidence_type === "NOTE_REFERENCE") {
          // The evidence names the note's owner. Quote the open profile's note only when it is the
          // single note reference from this Person and that note selects the other Person.
          const fromRoot = isFromRoot(item);
          // Quote the open profile's note only when this record is that note's own mention (raw owner
          // is the profile itself), not a note inherited through a merge.
          const ownNote = item.raw_source_person_id === evidence.personId || item.raw_source_person_id === root.person_id;
          const quote = fromRoot && ownNote && noteReferences === 1 && (evidence.note?.mentions || []).some((mention) => mention.effective_person_id === other?.person_id)
            ? String(evidence.note?.content || "") : "";
          return (
            <div key={item.evidence_id} className="pg-row static"><IconNotes size={16} className="pg-row-icon" aria-hidden="true" />
              <span className="pg-row-copy"><span className="pg-row-name">Mentioned in a note about {fromRoot ? root.display_name : other?.display_name}</span>
                {quote ? <span className="sf-cap pg-quote">“{quote.slice(0, 110)}{quote.length > 110 ? "…" : ""}”</span> : null}</span></div>
          );
        }
        return (
          <div key={item.evidence_id} className="pg-row static"><IconLink size={16} className="pg-row-icon" aria-hidden="true" />
            <span className="pg-row-copy"><span className="pg-row-name">Linked by an operator</span>
              <span className="sf-cap">{item.created_at ? formatEventDate(item.created_at) : "Date not recorded"}</span></span></div>
        );
      })}
    </div>
  );
}
