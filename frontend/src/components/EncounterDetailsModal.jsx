import { useEffect, useId, useState } from "react";
import { Button, Group, Modal, MultiSelect, Paper, Select, Stack, Text, TextInput, Textarea } from "@mantine/core";

import { SavedLocationInput } from "./SavedLocationInput.jsx";
import { eventFromApi } from "../eventDraft.js";

import { activeMentionQuery, replaceMentionQuery } from "./RecognitionFollowupForm.jsx";
import { requiredFieldErrors } from "../utils.js";

export function DraftEventDetails({ snapshot, dateHint, people, onConfirm, onClose, heading, onEdit }) {
  const [values, setValues] = useState(() => eventFromApi(snapshot.event_details));
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const submit = async event => {
    event.preventDefault();
    if (busy) return;
    setBusy(true);
    setError("");
    try {
      await onConfirm(event, values, snapshot);
      onClose();
    } catch (failure) {
      setError(failure.message);
    } finally {
      setBusy(false);
    }
  };
  return <EncounterDetailsModal inline opened heading={heading} values={values} people={people} dateHint={dateHint}
    busy={busy} error={error} onConfirm={submit} onClose={() => { if (!busy) onClose(); }}
    onChange={(field, value) => { onEdit?.(); setValues(current => ({ ...current, [field]: value })); }} />;
}

export function encounterDetailsErrors(values, correction = false) {
  if (correction) return {};
  const precision = values?.timePrecision || "unknown";
  return requiredFieldErrors(values, [
    ["eventOccasion", "Event / occasion"], ["date", "Date"],
    ...(precision !== "unknown" ? [["time", precision === "approximate" ? "Approximate time" : "Start time"]] : []),
    ...(precision === "exact" ? [["endTime", "End time"]] : []),
    ["placeSeen", "Location"],
  ]);
}

export function EncounterDetailsModal({ opened, values, dateHint, people = [], onChange: change, onConfirm, onClose, correction = false, inline = false, heading = "Where and when was this photo taken?", busy = false, error = "", onReload, cancelLabel = "Cancel" }) {
  const [errors, setErrors] = useState({});
  const timeId = useId();
  useEffect(() => { if (!opened) setErrors({}); }, [opened]);
  if (!values) return null;
  const onChange = (field, value) => { setErrors((current) => ({ ...current, [field]: undefined })); change(field, value); };
  const submit = (event) => {
    const missing = encounterDetailsErrors(values, correction);
    setErrors(missing);
    if (Object.keys(missing).length) { event.preventDefault(); return; }
    onConfirm(event);
  };
  const query = activeMentionQuery(values.eventNotes);
  const suggestions = query.length < 3 ? [] : people.filter((person) => (
    !person.archived && [person.name, person.person_id, person.metadata?.rank]
      .filter(Boolean).some((item) => String(item).toLocaleLowerCase().includes(query.toLocaleLowerCase()))
  )).slice(0, 6);
  const form = (
      <form className={correction ? "event-correction-form" : undefined} onSubmit={submit} noValidate>
        <Stack gap="sm">
          <Text size="sm" c="dimmed">{correction ? "The earlier values are kept in the Event’s history, together with the previous selected mentions." : "Confirm these details once for this Event. Person decisions follow on the page."}</Text>
          <TextInput required={!correction} label="Event / occasion" error={errors.eventOccasion} value={values.eventOccasion || ""} onChange={(event) => onChange("eventOccasion", event.currentTarget.value)} />
          <div className={`sf-date-time ${inline ? "review-date-time" : "review-date-time-modal"}`}>
          <TextInput required={!correction} type="date" label="Date" description={dateHint} inputWrapperOrder={["label", "input", "description", "error"]} error={errors.date} value={values.date || ""} onChange={(event) => onChange("date", event.currentTarget.value)} />
          <div className="sf-time-field">
            <span className="sf-field-label" id={`${timeId}-label`}>Time</span>
            <div className="sf-seg sf-time-seg" role="group" aria-labelledby={`${timeId}-label`} aria-describedby={`${timeId}-hint`}>
              {[["exact", "Exact", "A start and an end time"], ["approximate", "About", "An approximate time"], ["unknown", "Unknown", "No time is recorded"]].map(([value, label, title]) => (
                <button key={value} type="button" title={title} aria-pressed={(values.timePrecision || "unknown") === value} disabled={busy} onClick={() => onChange("timePrecision", value)}>{label}</button>
              ))}
            </div>
            <span className="sf-field-hint" id={`${timeId}-hint`}>{(values.timePrecision || "unknown") === "unknown" ? "Shown as “Time unknown”. A time is never guessed." : values.timePrecision === "approximate" ? "Shown as “About” this time." : "Enter when it started and ended."}</span>
          </div>
          </div>
          {values.timePrecision !== "unknown" && <TextInput required={!correction} type="time" label={values.timePrecision === "approximate" ? "Approximate time" : "Start time"} error={errors.time} value={values.time || ""} onChange={(event) => onChange("time", event.currentTarget.value)} />}
          {values.timePrecision === "exact" && <TextInput required={!correction} type="time" label="End time" error={errors.endTime} min={values.time || undefined} value={values.endTime || ""} onChange={(event) => onChange("endTime", event.currentTarget.value)} />}
          <SavedLocationInput required={!correction} error={errors.placeSeen} value={values.placeSeen || ""} onChange={(value) => onChange("placeSeen", value)} />
          <Select label="Context" data={[{ value: "ordinary", label: "Ordinary / small" }, { value: "public", label: "Public / group" }, { value: "unknown", label: "Unknown" }]} value={values.eventContext || "unknown"} onChange={(value) => onChange("eventContext", value)} />
          <Textarea label="Event Notes" description="Type @ and three characters, then select a Person to record an explicit mention." value={values.eventNotes || ""} onChange={(event) => onChange("eventNotes", event.currentTarget.value)} />
          {suggestions.map((person) => <Paper key={person.person_id} component="button" type="button" withBorder p="xs" onClick={() => {
            onChange("eventNotes", replaceMentionQuery(values.eventNotes, person.name));
            onChange("eventMentionedPersonIds", [...new Set([...(values.eventMentionedPersonIds || []), person.person_id])]);
          }}>{person.name}{person.metadata?.rank ? ` · ${person.metadata.rank}` : ""}</Paper>)}
          {correction && <MultiSelect searchable label="People mentioned in the Event note" description="A mention records who the note refers to. Presence and relationships are recorded separately." data={people.map((person) => ({ value: person.person_id, label: person.name }))} value={values.eventMentionedPersonIds || []} onChange={(value) => onChange("eventMentionedPersonIds", value)} />}
          {error && (
            <Group justify="space-between" align="center" wrap="nowrap">
              <Text c="red" role="alert">{error}{/stale|changed|reload/i.test(error) ? " Reloading discards this unsaved correction." : ""}</Text>
              {/stale|changed|reload/i.test(error) && onReload && <Button type="button" size="compact-xs" variant="default" disabled={busy} onClick={onReload}>Reload current Event</Button>}
            </Group>
          )}
          <Group justify="flex-end" className={inline ? "review-event-actions" : undefined}>{onClose && <Button disabled={busy} variant="default" onClick={onClose}>{cancelLabel}</Button>}<Button loading={busy} type="submit">{correction ? "Save correction" : "Confirm Event"}</Button></Group>
        </Stack>
      </form>
  );
  if (inline) return opened && <section className="review-event-form" aria-label="Event details" onKeyDown={e => {
    if (e.key === "Escape" && !e.defaultPrevented && !e.target.closest("[aria-expanded=true]")) onClose?.();
  }}>
    {heading && <h2>{heading}</h2>}{form}
  </section>;
  return <Modal opened={opened} onClose={() => !busy && onClose?.()} withCloseButton={Boolean(onClose)} closeButtonProps={{ "aria-label": "Close Event details" }} closeOnEscape={Boolean(onClose) && !busy} closeOnClickOutside={false} title={correction ? "Correct Event details" : "Event details"} centered size="lg">{form}</Modal>;
}
