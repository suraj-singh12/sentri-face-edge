import { useState } from "react";
import { mediaUrl } from "../utils.js";

// r4 pchip / mchip: a neutral person reference with a small portrait and the name.
// Only active people open their profile; historical people keep a dashed, inactive chip.
const LIFECYCLE_LABELS = { ARCHIVED: "Archived", DELETED: "In the Bin", MERGED: "Merged" };

export function lifecycleLabel(status) {
  return LIFECYCLE_LABELS[String(status || "").toUpperCase()] || (status && status !== "ACTIVE" ? "Historical" : "");
}

export function initials(name) {
  return String(name || "?").split(/\s+/).filter(Boolean).map(word => word[0]).slice(0, 2).join("").toUpperCase() || "?";
}

export function PersonFace({ name, src, size = 22, square = false, children }) {
  const [failed, setFailed] = useState(null);
  const style = { width: size, height: square ? Math.round(size * 1.25) : size, fontSize: Math.max(9, size * 0.36) };
  return (
    <span className="sf-face" data-square={square || undefined} style={style} aria-hidden="true">
      {src && failed !== src ? <img src={src} alt="" onError={() => setFailed(src)} /> : <span className="sf-face-initials" data-initials={initials(name)} />}
      {children}
    </span>
  );
}

export function PersonChip({ person, onOpen, portrait, size = 22, small = false, extra, label, buttonProps }) {
  const active = !person.lifecycle_status || person.lifecycle_status === "ACTIVE";
  const state = active ? "" : lifecycleLabel(person.lifecycle_status);
  // Stored media paths (including absolute filesystem paths) go through the session-bound media endpoint.
  const src = typeof portrait === "string" ? (/^(\/media\?|https?:|data:|blob:)/.test(portrait) ? portrait : mediaUrl(portrait)) : null;
  const face = typeof portrait === "string" || !portrait
    ? <PersonFace name={person.name} src={src} size={size} />
    : <PersonFace name={person.name} size={size}>{portrait}</PersonFace>;
  // `portrait` may be a media path, a rendered overlay (for example an Event face crop) or empty.
  const content = <>{face}<span className="sf-chip-name">{person.name}</span>{state ? <span className="sf-chip-state">{state}</span> : null}{extra}</>;
  const className = `sf-pchip${small ? " small" : ""}`;
  if (active && onOpen) {
    return (
      <button type="button" className={className} title={`Open ${person.name}`} aria-label={label} {...buttonProps}
        onClick={event => { event.stopPropagation(); onOpen(person.canonical_person_id || person.person_id); }}>
        {content}
      </button>
    );
  }
  return <span className={className} data-inactive={!active || undefined} title={state ? `${person.name} — ${state}` : person.name}>{content}</span>;
}
