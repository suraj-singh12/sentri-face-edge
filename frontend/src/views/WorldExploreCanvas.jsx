import { useEffect, useLayoutEffect, useMemo, useRef, useState } from "react";
import { ActionIcon, Box, Button, Group, Text, Tooltip } from "@mantine/core";
import { IconMinus, IconPlus } from "@tabler/icons-react";
import { graphNodeNavigation } from "../utils/personGraph.js";
import { fitGraphCamera, layoutPersonGraph } from "../utils/personGraphLayout.js";
import { mediaUrl } from "../utils.js";

const NODE_RADIUS = 30;
const isSuspicious = (person) => (person.importance_indicators || []).some((item) => item.factor === "explicit_priority" && item.value === "Suspicious");
// Long names wrap onto a second line under the node, as in the frozen design.
function labelLines(name) {
  if (name.length <= 18) return [name];
  const characters = [...name];
  const space = characters.slice(0, 20).lastIndexOf(" ");
  const split = space >= 8 ? space : 18;
  const first = characters.slice(0, split).join("");
  const rest = characters.slice(split).join("").trim();
  return [first, rest.length > 24 ? `${[...rest].slice(0, 23).join("")}…` : rest];
}

// Position only the people and links already in the bounded projection.
function layoutCluster(nodes, relationships) {
  const width = Math.max(960, Math.sqrt(nodes.length) * 160);
  const height = width * .72;
  const points = nodes.map((node, index) => {
    const angle = index * Math.PI * (3 - Math.sqrt(5));
    const radius = Math.sqrt(index + 1) * 72;
    return { id: node.person_id, index, x: width / 2 + Math.cos(angle) * radius, y: height / 2 + Math.sin(angle) * radius };
  });
  const positions = Object.fromEntries(points.map(point => [point.id, point]));
  const links = relationships.filter(edge => edge.qualifies_for_cluster)
    .map(edge => [positions[edge.source_person_id], positions[edge.target_person_id]])
    .filter(([a, b]) => a && b && a !== b);
  for (let iteration = 0; iteration < 140; iteration += 1) {
    const motion = points.map(point => ({ x: (width / 2 - point.x) * .02, y: (height / 2 - point.y) * .03 }));
    const move = (a, b, distance, force) => {
      const x = (b.x - a.x) * force / distance;
      const y = (b.y - a.y) * force / distance;
      motion[a.index].x += x; motion[a.index].y += y;
      motion[b.index].x -= x; motion[b.index].y -= y;
    };
    points.forEach((a, index) => {
      for (let j = index + 1; j < points.length; j += 1) {
        const b = points[j];
        const distance = Math.max(1, Math.hypot(b.x - a.x, b.y - a.y));
        move(a, b, distance, -(28000 / (distance * distance)));
      }
    });
    for (const [a, b] of links) {
      const distance = Math.max(1, Math.hypot(b.x - a.x, b.y - a.y));
      move(a, b, distance, (distance - 145) * .07);
    }
    const step = 1 - iteration / 140;
    points.forEach((point, index) => {
      point.x += Math.max(-12, Math.min(12, motion[index].x)) * step;
      point.y += Math.max(-12, Math.min(12, motion[index].y)) * step;
    });
  }
  for (const point of points) point.x = width / 2 + (point.x - width / 2) * 1.65;
  return { width, height, positions };
}

export function WorldExploreCanvas({ graph, selected, onSelect, weaker, emptyLabel, hint, summary }) {
  const canvasRef = useRef(null);
  const [size, setSize] = useState({ width: 900, height: 600 });
  useEffect(() => { const observer = new ResizeObserver(([entry]) => { if (entry.contentRect.width > 0 && entry.contentRect.height > 0) setSize({ width: entry.contentRect.width, height: entry.contentRect.height }); }); observer.observe(canvasRef.current); return () => observer.disconnect(); }, []);
  const aspect = size.width / size.height;
  const wide = aspect > 1.5;
  const root = graph.focusPersonId || null;
  const nodes = useMemo(() => graph.people.map((p) => ({ ...p, person_id: p.canonical_person_id })), [graph.people]);
  const layout = useMemo(() => {
    const base = root ? layoutPersonGraph(nodes, root) : layoutCluster(nodes, graph.relationships);
    if (wide && root) {
      base.positions = Object.fromEntries(Object.entries(base.positions).map(([id, point]) => [id, { x: base.width / 2 + point.y - base.height / 2, y: base.height / 2 + point.x - base.width / 2 }]));
    }
    return base;
  }, [nodes, root, wide, graph.relationships]);
  const fitted = useMemo(() => {
    const positions = Object.values(layout.positions);
    if (!positions.length) return fitGraphCamera(layout);
    const left = Math.min(...positions.map((p) => p.x)) - 85, top = Math.min(...positions.map((p) => p.y)) - 75;
    const width = Math.max(...positions.map((p) => p.x)) + 85 - left, height = Math.max(...positions.map((p) => p.y)) + 90 - top;
    // Small graphs keep their natural scale instead of being magnified to fill the canvas.
    const cameraWidth = Math.max(width, height * aspect, size.width), cameraHeight = cameraWidth / aspect;
    return { x: left - (cameraWidth - width) / 2, y: top - (cameraHeight - height) / 2, width: cameraWidth, height: cameraHeight };
  }, [layout, aspect, size.width]);
  const [camera, setCamera] = useState(() => fitted);
  const drag = useRef(null);
  const projection = JSON.stringify([graph.binding?.revision, graph.binding?.asOf, root,
    graph.cluster?.cluster_id, nodes.map(node => node.person_id)]);
  const lastLayout = useRef(null);
  useLayoutEffect(() => {
    const last = lastLayout.current;
    lastLayout.current = { projection, wide, fitted };
    if (last?.projection !== projection) {
      setCamera(fitted);
    } else if (root && last.wide !== wide) {
      // Apply the same centered transpose to the operator's viewport as to the nodes.
      const offset = (layout.width - layout.height) / 2;
      setCamera(view => view === last.fitted ? fitted : ({
        x: view.y + offset, y: view.x - offset,
        width: view.height, height: view.width,
      }));
    } else if (last.fitted !== fitted) setCamera(view => view === last.fitted ? fitted : view);
  }, [projection, wide, root, fitted, layout.width, layout.height]);
  const zoom = (factor) => setCamera((value) => {
    const width = Math.max(fitted.width / 4, Math.min(fitted.width * 2, value.width * factor));
    const height = width * value.height / value.width;
    return { x: value.x + (value.width - width) / 2, y: value.y + (value.height - height) / 2, width, height };
  });
  const edges = graph.relationships.filter((edge) => (weaker || edge.qualifies_for_cluster) && layout.positions[edge.source_person_id] && layout.positions[edge.target_person_id]);
  const selectedPerson = selected?.type === "person" ? selected.value?.canonical_person_id : null;
  const selectedEdge = selected?.type === "relationship" ? selected.value?.relationship_id : null;
  const near = new Set();
  for (const edge of edges) {
    if (edge.relationship_id === selectedEdge || [edge.source_person_id, edge.target_person_id].includes(selectedPerson)) {
      near.add(edge.source_person_id); near.add(edge.target_person_id);
    }
  }
  if (selectedPerson) near.add(selectedPerson);
  const dimming = near.size > 0;
  return <Box ref={canvasRef} className="explore-canvas">
    {hint}
    {nodes.length > 0 && <Group className="explore-camera" gap={4}><Tooltip label="Zoom out"><ActionIcon variant="default" size={30} aria-label="Zoom out" onClick={() => zoom(1.25)}><IconMinus size={14} /></ActionIcon></Tooltip><Tooltip label="Zoom in"><ActionIcon variant="default" size={30} aria-label="Zoom in" onClick={() => zoom(.8)}><IconPlus size={14} /></ActionIcon></Tooltip><Tooltip label="Fit everything in view"><Button variant="default" size="xs" h={30} aria-label="Fit to view" onClick={() => setCamera(fitted)}>Fit</Button></Tooltip></Group>}
    {!nodes.length ? <Text className="explore-canvas-empty" size="sm" c="dimmed">{emptyLabel || "Select a discovery or cluster to explore its relationships."}</Text> : <svg aria-label="World relationship canvas" role="group" tabIndex={0} data-dimming={dimming} onKeyDown={event => {
      if (event.target !== event.currentTarget) return;
      const delta = { ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1] }[event.key];
      if (delta) {
        event.preventDefault();
        setCamera(value => ({ ...value, x: value.x + delta[0] * value.width / 10, y: value.y + delta[1] * value.height / 10 }));
      }
    }} viewBox={`${camera.x} ${camera.y} ${camera.width} ${camera.height}`} onWheel={(event) => zoom(event.deltaY > 0 ? 1.1 : .9)} onPointerDown={(event) => { if (event.button !== 0 || event.target.closest('[role="button"]')) return; event.currentTarget.setPointerCapture(event.pointerId); drag.current = { x: event.clientX, y: event.clientY, camera }; }} onPointerMove={(event) => { if (!drag.current) return; const bounds = event.currentTarget.getBoundingClientRect(); setCamera({ ...drag.current.camera, x: drag.current.camera.x - (event.clientX - drag.current.x) * camera.width / bounds.width, y: drag.current.camera.y - (event.clientY - drag.current.y) * camera.height / bounds.height }); }} onPointerUp={() => { drag.current = null; }} onPointerCancel={() => { drag.current = null; }}>
      {edges.map((edge) => {
        const a = layout.positions[edge.source_person_id], b = layout.positions[edge.target_person_id];
        const active = selectedEdge === edge.relationship_id;
        const dim = dimming && !(active || [edge.source_person_id, edge.target_person_id].includes(selectedPerson));
        const choose = () => onSelect({ type: "relationship", value: edge });
        return <g key={edge.relationship_id} role="button" tabIndex={0} aria-label={`Inspect relationship, strength ${edge.selected_evidence_strength}, ${edge.source_display_name || edge.source_person_id} and ${edge.target_display_name || edge.target_person_id}`} onClick={(event) => { event.stopPropagation(); choose(); }} onKeyDown={(event) => { if (["Enter", " "].includes(event.key)) { event.preventDefault(); choose(); } }} className="explore-edge" data-weak={!edge.qualifies_for_cluster} data-selected={active} data-dim={dim}><rect className="explore-edge-bounds" x={Math.min(a.x, b.x) - 8} y={Math.min(a.y, b.y) - 8} width={Math.max(16, Math.abs(b.x - a.x) + 16)} height={Math.max(16, Math.abs(b.y - a.y) + 16)} /><title>{edge.selected_evidence_strength} selected evidence records</title><line className="explore-edge-line" x1={a.x} y1={a.y} x2={b.x} y2={b.y} strokeWidth={edge.qualifies_for_cluster ? Math.min(1.5 + edge.selected_evidence_strength * 1.3, 8) : 1.5} /><line className="explore-edge-hit" x1={a.x} y1={a.y} x2={b.x} y2={b.y} /></g>;
      })}
      {nodes.map((person) => {
        const position = layout.positions[person.person_id];
        const navigation = graphNodeNavigation(person);
        const choose = () => { if (navigation.allowed) onSelect({ type: "person", value: person }); };
        const portrait = person.display?.portrait;
        const image = portrait?.availability === "AVAILABLE" && portrait.media_reference ? mediaUrl(portrait.media_reference) : null;
        const clipId = `world-node-${person.person_id.replace(/[^a-zA-Z0-9_-]/gu, "_")}`;
        const lines = labelLines(person.display_name.trim());
        const radius = person.person_id === root ? NODE_RADIUS + 8 : NODE_RADIUS;
        const state = person.lifecycle_state === "ACTIVE" ? null : person.lifecycle_state.charAt(0) + person.lifecycle_state.slice(1).toLowerCase();
        return <g key={person.person_id} transform={`translate(${position.x},${position.y})`} role="button" tabIndex={navigation.allowed ? 0 : -1} aria-disabled={!navigation.allowed} aria-label={navigation.allowed ? `Inspect ${person.display_name}` : `${person.display_name} · ${person.lifecycle_state} · inspection restricted`} onClick={(event) => { event.stopPropagation(); choose(); }} onKeyDown={(event) => { if (["Enter", " "].includes(event.key)) { event.preventDefault(); choose(); } }} className="explore-node" data-selected={selectedPerson === person.person_id} data-dim={dimming && !near.has(person.person_id)}>
          <circle className="explore-node-fill" r={radius} /><text className="explore-node-initials" textAnchor="middle" dy="5">{person.display_name.trim().split(/\s+/u).slice(0, 2).map(part => part[0]).join("").toUpperCase()}</text>
          {image && <><clipPath id={clipId}><circle r={radius} /></clipPath><image href={image} x={-radius} y={-radius} width={radius * 2} height={radius * 2} preserveAspectRatio="xMidYMin slice" clipPath={`url(#${clipId})`} /></>}
          <circle className="explore-node-ring" r={radius + 1.5} />
          {isSuspicious(person) && navigation.allowed && <circle className="explore-node-suspicious" cx={radius * .72} cy={-radius * .72} r={5.5} />}
          {lines.map((line, index) => <text key={index} className="explore-node-label" textAnchor="middle" y={radius + 16 + index * 14}>{line}</text>)}
          {state && <text className="explore-node-state" textAnchor="middle" y={radius + 16 + lines.length * 14}>{state}</text>}
          <title>{person.display_name} · {person.lifecycle_state}</title></g>;
      })}
    </svg>}
    <Box className="explore-legend" aria-label="Graph legend"><span><i className="explore-legend-line" /><i className="explore-legend-line explore-legend-thick" />More evidence</span>{weaker && <span><i className="explore-legend-line explore-legend-dash" />Below minimum</span>}<span><i className="explore-legend-dot" />Suspicious</span>{summary && <span className="explore-legend-summary">{summary}</span>}</Box>
  </Box>;
}
