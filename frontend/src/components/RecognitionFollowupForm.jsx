import { useRankCountry } from "../hooks/useProductProfile.js";
import { useRef, useState } from "react";
import { Button, Card, Group, Image, Modal, Paper, Select, SimpleGrid, Stack, Text, TextInput, Textarea, ThemeIcon } from "@mantine/core";
import {
  IconCheck,
  IconUser,
} from "@tabler/icons-react";

import { NEW_PERSON_IMPORTANCE_OPTIONS } from "../constants.js";
import { CountrySelect } from "./CountrySelect.jsx";
import { TemporaryNameDialog } from "./TemporaryNameDialog.jsx";
import { useTemporaryName } from "../hooks/useTemporaryName.js";
import { eventContextLabel, mediaUrl, requiredFieldErrors } from "../utils.js";

export function followupErrors(values, rankCountry = true) {
  return requiredFieldErrors(values, [
    // Issue #122 B1: a blank Name is allowed; submitting asks to use a temporary name.
    ...(values?.action === "new" ? [...(rankCountry ? [["rank", "Rank"], ["country", "Country"]] : []), ["importance", "Tag"]] : []),
  ]);
}

export function RecognitionFollowupForm({ values, people = [], confirmed, onChange: change, onSubmit, onClear, face, onCancel, embedded = false, addFaceOnly = false }) {
  const rankCountry = useRankCountry();
  const [errors, setErrors] = useState({});
  const [busy, setBusy] = useState(false);
  const saving = useRef(false);
  const nameRef = useRef(null);
  const onChange = (field, value) => { setErrors((current) => ({ ...current, [field]: undefined })); change(field, value); };
  const temporary = useTemporaryName({
    enabled: values?.action === "new" && !addFaceOnly,
    requestId: values?.temporaryNameRequestId || "",
    onRequestId: (id) => change("temporaryNameRequestId", id),
  });
  const submit = async (event) => {
    event.preventDefault();
    if (saving.current) return;
    const missing = followupErrors(values, rankCountry);
    setErrors(missing);
    if (Object.keys(missing).length) { event.preventDefault(); return; }
    saving.current = true;
    setBusy(true);
    try {
      let overrides = null;
      if (values.action === "new") {
        const name = await temporary.resolveName(values.name);
        if (name === null) { nameRef.current?.focus(); return; }
        if (name !== values.name) { change("name", name); overrides = { name }; }
      }
      await onSubmit(event, false, overrides);
    } finally { saving.current = false; setBusy(false); }
  };
  if (addFaceOnly) return <Card withBorder radius="md" mt="md" p="sm"><form onSubmit={onSubmit}><Stack gap="sm"><Text fw={800}>Add Face to {values.name}</Text><Text size="sm" c="dimmed">This adds a reference face to the existing Person. It creates no Event or sighting.</Text><Button type="submit" disabled={confirmed}>Confirm Add Face</Button></Stack></form></Card>;
  const isNew = values.action === "new";
  const mentionQuery = activeMentionQuery(values.notes);
  const mentionSuggestions = mentionQuery.length < 3 ? [] : people.filter((person) => (
    person.person_id !== values.personId
    && !person.archived
    && [person.name, person.person_id, person.metadata?.rank, person.metadata?.country]
      .filter(Boolean)
      .some((value) => String(value).toLocaleLowerCase().includes(mentionQuery.toLocaleLowerCase()))
  )).slice(0, 6);
  const form = (
    <form onSubmit={submit} noValidate>
      <Stack gap="xs">
        {!onCancel && <Text fw={800}>{isNew ? "Add New Person Details" : "Existing Person Sighting"}</Text>}
        <div className={face ? "review-person-fields" : ""}>
          {face && <figure>{face}<figcaption>This face</figcaption></figure>}
          {isNew ? <Stack gap="xs">
            <TextInput ref={nameRef} autoFocus label="Name" error={errors.name} value={values.name} onChange={(event) => onChange("name", event.target.value)}
              placeholder={temporary.placeholder} inputWrapperOrder={["label", "input", "description", "error"]}
              description="Leave blank to use a temporary name." />
            {rankCountry && <TextInput required label="Rank" error={errors.rank} value={values.rank} onChange={(event) => onChange("rank", event.target.value)} placeholder="For example: Courier" />}
          </Stack> : <Text fw={650}>{values.name}</Text>}
        </div>
        {isNew && <SimpleGrid cols={2} spacing="sm">
          {rankCountry && <CountrySelect error={errors.country} value={values.country} onChange={(value) => onChange("country", value)} />}
          <Select required label="Tag" error={errors.importance} data={NEW_PERSON_IMPORTANCE_OPTIONS} value={values.importance} onChange={(value) => onChange("importance", value)} />
        </SimpleGrid>}
        <details><summary>Inherited Event</summary><Text size="sm">{values.eventOccasion || "Occasion unknown"} · {values.date || "Date unknown"} · {values.timePrecision === "unknown" ? "Time unknown" : `${values.time || ""}${values.endTime ? `–${values.endTime}` : ""}${values.timePrecision === "approximate" ? " (approximate)" : ""}`} · {values.placeSeen || "Location unknown"} · {eventContextLabel(values.eventContext)}</Text></details>
        <Textarea
          autosize
          minRows={2}
          label="Sighting Notes"
          description="Saved with this person in this Event"
          value={values.notes || ""}
          onChange={(event) => onChange("notes", event.currentTarget.value)}
        />
        {mentionSuggestions.length > 0 && (
          <Stack gap={4} className="people-note-mention-suggestions">
            {mentionSuggestions.map((person) => (
              <Paper
                key={person.person_id}
                withBorder
                radius="md"
                p="xs"
                component="button"
                type="button"
                className="mantine-click-card"
                onClick={() => {
                  onChange("notes", replaceMentionQuery(values.notes, person.name));
                  onChange("mentionedPersonIds", [...new Set([...(values.mentionedPersonIds || []), person.person_id])]);
                }}
              >
                <Group gap="sm" wrap="nowrap">
                  {person.representative_image
                    ? <Image src={mediaUrl(person.representative_image)} alt={person.name} h={36} w={36} radius="xl" fit="cover" />
                    : <ThemeIcon size={36} radius="xl" variant="light" color="gray"><IconUser size={19} /></ThemeIcon>}
                  <Stack gap={0} align="flex-start">
                    <Text size="sm" fw={700}>{person.name}</Text>
                    {rankCountry && <Text size="xs" c="dimmed">{[person.metadata?.rank || "No role", person.metadata?.country].filter(Boolean).join(" · ")}</Text>}
                  </Stack>
                </Group>
              </Paper>
            ))}
          </Stack>
        )}
        {(values.poorFaces || []).map((face, index) => (
          <Paper key={face.id} withBorder p="xs">
            <Text size="sm" fw={700}>Face {index + 1} has low quality</Text>
            <Text size="xs" c="orange">Low-quality face samples may reduce recognition accuracy. Its media and face remain historical proof regardless of this choice.</Text>
            <Select
              label="Accept this low-quality face for recognition use?"
              data={[{ value: "PROOF_ONLY", label: "No — proof only" }, { value: "POOR_ACCEPTED", label: "Yes — accept for recognition" }]}
              value={values.poorFaceChoices?.[face.id] || "PROOF_ONLY"}
              onChange={(value) => onChange("poorFaceChoices", { ...(values.poorFaceChoices || {}), [face.id]: value })}
            />
          </Paper>
        ))}
        <Group justify="space-between" gap="md">
          <Button variant="default" type="button" disabled={busy} onClick={onCancel || onClear}>{onCancel ? "Cancel" : "Clear"}</Button>
          <Button type="submit" leftSection={<IconCheck size={18} />} loading={busy} disabled={confirmed}>Confirm</Button>
        </Group>
      </Stack>
    </form>
  );
  const temporaryDialog = isNew ? <TemporaryNameDialog {...temporary.dialogProps} /> : null;
  if (onCancel) return <><Modal opened stackId="recognition-followup" classNames={{ overlay: "review-sheet-overlay", content: "review-sheet" }} onClose={busy ? () => {} : onCancel} closeOnClickOutside={false} closeOnEscape={!busy}
    closeButtonProps={{ disabled: busy }} title={isNew ? "New person" : "Record sighting"} centered size={560}>
    <Text size="sm" c="dimmed" mb="md">{isNew ? "Creates a profile from this face when you finish the review." : "Review this Person’s sighting before continuing."}</Text>
    {form}
  </Modal>{temporaryDialog}</>;
  return <>{embedded ? form : <Card withBorder radius="md" mt="md" p="sm" className="followup-card">{form}</Card>}{temporaryDialog}</>;
}

export function activeMentionQuery(notes) {
  const match = String(notes || "").match(/(?:^|\s)@([^@,\n]*)$/);
  return match ? match[1].trim() : "";
}

export function replaceMentionQuery(notes, name) {
  return String(notes || "").replace(/(^|\s)@([^@,\n]*)$/, (_, prefix) => `${prefix}@${name}, `);
}
