import { useLayoutEffect, useRef, useState } from "react";
import { ActionIcon, Button, Group, Modal, Text } from "@mantine/core";
import { IconChevronLeft, IconChevronRight, IconX } from "@tabler/icons-react";
import { mediaUrl } from "../utils.js";
import { photoBoxStyle } from "./PhotoGeometry.jsx";

export const eventFaceState = {
  present: "Confirmed attendance", removed_attendance: "Removed from attendance",
  removed_sample: "Facial sample removed", erased_sample: "Facial sample permanently erased",
};

const canOpenFace = face => face.state === "present" && face.lifecycle_status === "ACTIVE";

export function EventFacePortrait({ person, faces, media, size }) {
  const face = faces.find(item => item.person_id === person.person_id && item.state === "present" && item.geometry);
  const photograph = face && media.find(item => item.media_id === face.media_id);
  const [failed, setFailed] = useState(null);
  if (!photograph || failed === photograph.media_path) return null;
  const { box, frame } = face.geometry;
  const width = size ?? 44, height = size ?? 55;
  const scale = Math.max(width / box.width, height / box.height);
  return <span className="event-face-portrait"><img src={verifiedUrl(photograph.media_path, face.geometry)} alt={`${person.name}, from this Event`}
    onLoad={event => { const image = event.currentTarget; if (image.naturalWidth !== frame.width || image.naturalHeight !== frame.height) setFailed(photograph.media_path); }}
    onError={() => setFailed(photograph.media_path)} style={{ width: frame.width * scale, height: frame.height * scale,
      left: width / 2 - (box.x + box.width / 2) * scale, top: height / 2 - (box.y + box.height / 2) * scale }} /></span>;
}

function verifiedUrl(path, geometry) {
  return geometry ? `${mediaUrl(path)}&sha256=${encodeURIComponent(geometry.source_sha256)}` : mediaUrl(path);
}

export function EventPhotograph({ item, faces = [], onOpen, onPerson, onImageSettled, annotations = true, zoom }) {
  const [loaded, setLoaded] = useState(null);
  const [failed, setFailed] = useState(null);
  const [viewport, setViewport] = useState(null);
  const frameRef = useRef(null);
  const inViewer = zoom != null;
  useLayoutEffect(() => {
    if (!inViewer || !frameRef.current) return;
    const observer = new ResizeObserver(([entry]) => setViewport(entry.contentRect));
    observer.observe(frameRef.current.parentElement);
    return () => observer.disconnect();
  }, [inViewer]);
  const path = item?.media_path;
  const settled = !path || failed === path || loaded?.path === path;
  useLayoutEffect(() => {
    if (settled) onImageSettled?.();
  }, [settled, onImageSettled]);
  if (!path || failed === path) return <div className="event-photo-unavailable" role="status">Photograph unavailable</div>;
  const selected = faces.filter(face => face.media_id === item.media_id && face.geometry);
  const fittedWidth = viewport && loaded?.path === path
    ? Math.min(loaded.width, viewport.width, viewport.height * loaded.width / loaded.height)
    : null;
  return <div ref={frameRef} className="event-image-frame" data-loading={!settled} style={fittedWidth ? { width: fittedWidth * zoom } : undefined}>
    <img src={verifiedUrl(path, selected[0]?.geometry)} alt="Original Event photograph" onLoad={event => setLoaded({ path,
      width: event.currentTarget.naturalWidth, height: event.currentTarget.naturalHeight })}
      onError={() => setFailed(path)} />
    {onOpen && <button type="button" className="event-photo-open" aria-label="Open full-size photograph" onClick={onOpen} />}
    {annotations && loaded?.path === path && selected.map((face, index) => {
      const { box, frame } = face.geometry;
      if (loaded.width !== frame.width || loaded.height !== frame.height) return null;
      const mayOpen = canOpenFace(face) && onPerson;
      const displayName = face.lifecycle_status === "ACTIVE" ? face.name : `${face.name} (${face.lifecycle_status.toLowerCase()})`;
      const label = `${displayName} · ${eventFaceState[face.state] || "Historical face"}`;
      return <button key={face.assignment_id} type="button" className="event-face-box" data-state={face.state}
        style={photoBoxStyle(box, frame)} aria-label={label} title={label} aria-disabled={!mayOpen}
        data-viewer-action={`box-${face.assignment_id}`}
        onClick={event => { if (mayOpen) onPerson(face.person_id, event.currentTarget); }}>
        <span>{index + 1} · {displayName}{face.state === "removed_attendance" ? " · Removed from attendance" : ""}</span>
      </button>;
    })}
  </div>;
}

export function EventPhotoViewer({ active, detail, selected, onSelect, onClose, onPerson, trigger }) {
  const [zoom, setZoom] = useState(1);
  const [annotations, setAnnotations] = useState(true);
  const closeRef = useRef(null);
  const contentRef = useRef(null);
  const returnAction = useRef(null);
  const entered = useRef(false);
  const leftViewer = useRef(false);
  useLayoutEffect(() => {
    if (!active) {
      leftViewer.current = true;
      entered.current = false;
    }
  }, [active]);
  const media = detail.media || [];
  const item = media[selected];
  const people = new Map();
  for (const face of detail.faces || []) {
    if (item && face.media_id === item.media_id && canOpenFace(face)) people.set(face.person_id, face);
  }
  const openPerson = (personId, button) => {
    returnAction.current = button.dataset.viewerAction;
    leftViewer.current = false;
    onPerson(personId);
  };
  const restoreAction = () => {
    if (!active || !leftViewer.current || !entered.current || !returnAction.current) return;
    const content = contentRef.current;
    if (returnAction.current.startsWith("box-") && content?.querySelector('.event-image-frame[data-loading="true"]')) return;
    const origin = content?.querySelector(`[data-viewer-action="${CSS.escape(returnAction.current)}"]:not([aria-disabled="true"])`);
    (origin || closeRef.current)?.focus({ preventScroll: true });
    returnAction.current = null;
  };
  const navigate = offset => {
    const next = selected + offset;
    if (next < 0 || next >= media.length) return;
    closeRef.current?.focus();
    setZoom(1);
    onSelect(next);
  };
  return <Modal.Root opened={active && selected !== null} onClose={onClose} fullScreen returnFocus={false}
    classNames={{ content: "event-photo-viewer" }} transitionProps={{ transition: "fade" }}
    onEnterTransitionEnd={() => { entered.current = true; restoreAction(); }}
    onExitTransitionEnd={() => { if (selected === null) { setZoom(1); returnAction.current = null; trigger.current?.focus({ preventScroll: true }); } }}
    onKeyDown={event => {
      if (event.key === "ArrowLeft" || event.key === "ArrowRight") {
        event.preventDefault(); navigate(event.key === "ArrowLeft" ? -1 : 1);
      }
    }}>
    <Modal.Content ref={contentRef} aria-label="Event photograph viewer"><Modal.Body className="event-viewer-body">
      <Group className="event-viewer-toolbar" justify="space-between">
        <div><Text fw={600}>{detail.occasion || "Event photograph"}</Text><Text size="xs" aria-live="polite">{selected + 1} of {media.length}</Text></div>
        <Group gap="xs"><Button variant="default" size="compact-sm" onClick={() => setAnnotations(value => !value)}>{annotations ? "Hide labels" : "Show labels"}</Button>
          <Button variant="default" size="compact-sm" onClick={() => setZoom(value => value === 1 ? 2 : 1)}>{zoom === 1 ? "Zoom in" : "Fit photograph"}</Button>
          <ActionIcon ref={closeRef} data-autofocus variant="default" aria-label="Close viewer" onClick={onClose}><IconX size={18} /></ActionIcon></Group>
      </Group>
      <div className="event-viewer-stage" data-zoom={zoom}>
        {item && <EventPhotograph key={item.media_id} item={item} faces={detail.faces} annotations={annotations} zoom={zoom} onPerson={openPerson} onImageSettled={restoreAction} />}
      </div>
      <Group justify="center" className="event-viewer-footer"><ActionIcon variant="default" aria-label="Previous photo" disabled={selected <= 0} onClick={() => navigate(-1)}><IconChevronLeft size={18} /></ActionIcon>
        {people.size ? <Group gap="xs" role="group" aria-label="People in this photo"><Text size="sm">In this photo</Text>
          {[...people.values()].map(face => <Button variant="default" size="compact-sm" key={face.person_id}
            data-viewer-action={`person-${face.person_id}`} onClick={event => openPerson(face.person_id, event.currentTarget)}>{face.name}</Button>)}
        </Group> : <Text size="sm">Original Event photograph</Text>}
        <ActionIcon variant="default" aria-label="Next photo" disabled={selected >= media.length - 1} onClick={() => navigate(1)}><IconChevronRight size={18} /></ActionIcon></Group>
    </Modal.Body></Modal.Content>
  </Modal.Root>;
}
