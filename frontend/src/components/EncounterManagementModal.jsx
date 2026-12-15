import { useState } from "react";
import { Button, Group, Modal, Select, Stack, Text } from "@mantine/core";
import { PersonFace } from "./PersonChip.jsx";
import { EventFacePortrait } from "./EventPhotograph.jsx";
import { SfTag } from "./R4Layout.jsx";
import { mediaUrl } from "../utils.js";

export function EncounterManagementModal({ detail, people, mode, onClose, onSave, onNoChanges, onReload, reloadBusy = false }) {
  const [action, setAction] = useState("REASSIGN");
  const [personId, setPersonId] = useState(null);
  const [targetId, setTargetId] = useState(null);
  const [decisions, setDecisions] = useState({});
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const clearError = () => { if (error) setError(""); };
  // This is an unsaved correction form. The server validates effective identities and pair completeness.
  const names = Object.fromEntries([...people, ...(detail.participants || [])].map((p) => [p.person_id, p.name]));
  const current = detail.participant_ids || [];
  const portraits = Object.fromEntries(people.filter((p) => p.representative_image).map((p) => [p.person_id, mediaUrl(p.representative_image)]));
  const portrait = (id) => portraits[id] || null;
  // Prefer the face recorded in this Event (also shown for archived participants), then the profile portrait.
  const face = (id) => {
    const crop = portraits[id] ? null : <EventFacePortrait person={{ person_id: id, name: names[id] }} faces={detail.faces || []} media={detail.media || []} size={28} />;
    return crop ? <PersonFace name={names[id]} size={28}>{crop}</PersonFace> : <PersonFace name={names[id]} size={28} src={portrait(id)} />;
  };
  const proposed = mode !== "participants" || !personId ? current : [...new Set(
    action === "ADD" ? [...current, personId] : action === "REMOVE" ? current.filter((id) => id !== personId)
      : current.map((id) => id === personId ? targetId || id : id),
  )].sort();
  const pairKey = (a, b) => [a, b].sort().join("|");
  const existing = Object.fromEntries((detail.relations || []).map((r) => {
    let pair = [r.first_person_id, r.second_person_id];
    if (mode === "participants" && action === "REASSIGN" && targetId) pair = pair.map((id) => id === personId ? targetId : id);
    return [pairKey(...pair), r.disposition];
  }));
  const pairs = proposed.flatMap((a, index) => proposed.slice(index + 1).map((b) => ({ a, b, key: pairKey(a, b) })));
  const valueFor = (pair) => decisions[pair.key] || existing[pair.key] || ((detail.relations || []).length === 0 && current.includes(pair.a) && current.includes(pair.b) ? "INCLUDE" : null);
  const save = async () => {
    if (mode === "relations" && pairs.every((pair) => existing[pair.key] === valueFor(pair))) {
      onNoChanges?.();
      onClose();
      return;
    }
    setBusy(true); setError("");
    try {
      await onSave({
        ...(mode === "participants" ? { participant_correction: { action, person_id: personId, ...(action === "REASSIGN" ? { to_person_id: targetId } : {}) } } : {}),
        relations: pairs.map((pair) => ({ first_person_id: pair.a, second_person_id: pair.b, disposition: valueFor(pair) })),
      });
      onClose();
    } catch (failure) { setError(failure.message || "Correction failed"); }
    finally { setBusy(false); }
  };
  const activeOptions = people.filter((p) => p.lifecycle_status === "ACTIVE" && !current.includes(p.person_id)).map((p) => ({ value: p.person_id, label: p.name }));
  return <Modal opened onClose={() => !busy && onClose()} closeButtonProps={{ "aria-label": "Close correction" }} title={mode === "participants" ? "Correct who is in this Event" : "Correct relationships in this Event"} size="lg" centered>
    <Stack gap="sm" className="event-operation-sheet">
      <Text size="sm" c="dimmed">{mode === "participants" ? "Change a face to a different person, remove someone who was not there, or add someone who was left out. Connections from this Event are worked out again." : "Only the “seen together” evidence from this Event changes. Other evidence between the same people is not affected."} The original assignments stay in the Event’s history.</Text>
      {mode === "participants" && <>
        <Select label="Correction" data={[{ value: "REASSIGN", label: "Wrong Person → correct Person" }, { value: "REMOVE", label: "Remove incorrect participant" }, { value: "ADD", label: "Add omitted participant" }]} value={action} onChange={(value) => { clearError(); setAction(value); setPersonId(null); setTargetId(null); setDecisions({}); }} />
        <Select searchable label={action === "ADD" ? "Omitted Person" : "Current participant"} value={personId} onChange={(value) => { clearError(); setPersonId(value); setDecisions({}); }} data={action === "ADD" ? activeOptions : current.map((id) => ({ value: id, label: names[id] || "Historical Person" }))} />
        {action === "REASSIGN" && <Select searchable label="Correct Person" value={targetId} onChange={(value) => { clearError(); setTargetId(value); setDecisions({}); }} data={people.filter((p) => p.lifecycle_status === "ACTIVE" && p.person_id !== personId).map((p) => ({ value: p.person_id, label: p.name }))} />}
      </>}
      <div className="sf-label">{mode === "participants" ? "Relations after this correction" : "Seen together"} ({pairs.length})</div>
      {pairs.length ? <div className="sf-rows">{pairs.map((pair) => {
        const value = valueFor(pair);
        const label = `Relation ${names[pair.a] || "Historical Person"} and ${names[pair.b] || "Historical Person"}`;
        return <div key={pair.key} className="sf-pair" data-included={value === "INCLUDE" ? "true" : value === "EXCLUDE" ? "false" : undefined}>
          {face(pair.a)}
          <span className="sf-pair-name">{names[pair.a] || "Historical Person"}</span>
          <span className="sf-pair-link" aria-hidden="true" />
          {face(pair.b)}
          <span className="sf-pair-name sf-grow">{names[pair.b] || "Historical Person"}</span>
          {existing[pair.key] && value !== existing[pair.key] ? <SfTag tone="accent">Changed</SfTag> : null}
          {!value ? <SfTag tone="warn">Choose</SfTag> : null}
          <div className="sf-seg" role="group" aria-label={label}>
            {[["INCLUDE", "Include"], ["EXCLUDE", "Exclude"]].map(([option, text]) => (
              <button key={option} type="button" aria-pressed={value === option} disabled={busy}
                onClick={() => { clearError(); setDecisions((old) => ({ ...old, [pair.key]: option })); }}>{text}</button>
            ))}
          </div>
        </div>;
      })}</div> : <Text size="sm" c="dimmed">No pairs to decide.</Text>}
      <Text size="xs" c="dimmed">Include records that the two were seen together at this Event. Retained decisions are preselected. Every new pair needs an explicit choice.</Text>
      {error && (
        <Group justify="space-between" align="center" wrap="nowrap">
          <Text c="red" role="alert">{error}{/stale|changed|reload/i.test(error) ? " Reloading discards this unsaved correction." : ""}</Text>
          {/stale|changed|reload/i.test(error) && onReload && <Button type="button" size="compact-xs" variant="default" disabled={busy || reloadBusy} onClick={onReload}>Reload current Event</Button>}
        </Group>
      )}
      <Group justify="flex-end"><Button variant="default" disabled={busy} onClick={onClose}>Cancel</Button><Button loading={busy} disabled={pairs.some((pair) => !valueFor(pair)) || (mode === "participants" && (!personId || (action === "REASSIGN" && !targetId)))} onClick={save}>Save correction</Button></Group>
    </Stack>
  </Modal>;
}
