import { useRankCountry } from "../hooks/useProductProfile.js";
import { useRef, useState } from "react";
import { Alert, Button, Checkbox, Group, Modal, MultiSelect, Select, SimpleGrid, Stack, Text, Textarea, TextInput } from "@mantine/core";
import { IconArrowBackUp, IconUser } from "@tabler/icons-react";
import { NEW_PERSON_IMPORTANCE_OPTIONS } from "../constants.js";
import { mediaUrl } from "../utils.js";
import { CountrySelect } from "./CountrySelect.jsx";
import { finalDecision } from "../reviewState.js";
import { TemporaryNameDialog } from "./TemporaryNameDialog.jsx";
import { useTemporaryName } from "../hooks/useTemporaryName.js";

export function faceRef(face) {
  if (face.decision === "ACCEPT_EXISTING_PERSON") return "person:" + face.person_id;
  if (face.decision === "ACCEPT_NEW_PERSON") return "draft:" + (face.new_person_key || face.face_id);
  return "exclude";
}

export function faceLabel(face, people) {
  if (face.skipped || face.decision === "SKIP") return "Skipped for now";
  if (!face.decision) return "Undecided";
  if (face.decision === "EXCLUDE") return "Excluded";
  return face.new_person_name || people.find(p => p.person_id === face.person_id)?.name || face.recognition_detail?.name || face.person_id;
}

export function Portrait({ path, label = "", large = false }) {
  const [failed, setFailed] = useState(null);
  return <span className={"review-portrait" + (large ? " large" : "")}>
    {path && failed !== path ? <img src={mediaUrl(path)} alt={label} onError={() => setFailed(path)} /> : <IconUser aria-label="Photograph unavailable" size={large ? 29 : 18} />}
  </span>;
}

// `disabled` (Issue #124): another decision for this batch is still being saved.
export function ReviewFaces({ review, people, selectedId, onSave, editLabel = "Edit face decision", disabled = false }) {
  const [editing, setEditing] = useState(null);
  if (review?.phase !== "IDENTITIES") return null;
  const faces = review.faces.filter(face => finalDecision(face.decision) && (!selectedId || face.face_id === selectedId));
  if (!faces.length) return null;
  const open = face => setEditing({ face, review });
  return <>
    {selectedId ? <Button variant="default" size={editLabel === "Change" ? "compact-sm" : undefined} leftSection={editLabel === "Change" ? <IconArrowBackUp size={14} /> : undefined}
      aria-label={editLabel === "Change" ? "Change this face decision" : undefined} disabled={disabled} onClick={() => open(faces[0])}>{editLabel}</Button> :
      <details className="review-decided"><summary>Decided faces ({faces.length})</summary>
        {faces.map(face => <div className="review-person-row" key={face.face_id}>
          <Portrait path={face.crop_path} /><span>Face {review.faces.indexOf(face) + 1} · {faceLabel(face, people)}</span>
          <Button variant="subtle" size="compact-sm" disabled={disabled} onClick={() => open(face)}>Edit face decision</Button>
        </div>)}
      </details>}
    {editing && <FaceEditor {...editing} people={people} onSave={onSave} onClose={() => setEditing(null)} />}
  </>;
}

function FaceEditor({ face, review, people, onSave, onClose }) {
  const rankCountry = useRankCountry();
  const original = faceRef(face);
  const drafts = new Map(review.faces.filter(f => f.decision === "ACCEPT_NEW_PERSON").map(f => [faceRef(f), f]));
  const [choice, setChoice] = useState(original);
  const [confirmed, setConfirmed] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [duplicates, setDuplicates] = useState([]);
  const [quality, setQuality] = useState(face.recognition_detail?.embedding_state || (face.quality_status === "bad" ? "PROOF_ONLY" : "GOOD"));
  const [notes, setNotes] = useState(face.notes);
  const [mentions, setMentions] = useState(face.mentioned_person_ids);
  const fieldsFor = ref => {
    const draft = drafts.get(ref);
    return { name: draft?.new_person_name || "", rank: "", country: "", importance: NEW_PERSON_IMPORTANCE_OPTIONS[1], added_by: "", ...draft?.new_person_metadata };
  };
  const [fields, setFields] = useState(() => fieldsFor(original));
  const changeField = (key, value) => setFields(current => ({ ...current, [key]: value }));
  const active = people.filter(p => p.lifecycle_status === "ACTIVE");
  const options = [{ value: "exclude", label: "Exclude face" }, { value: "new", label: "Create a new Person" },
    ...Array.from(drafts, ([value, f]) => ({ value, label: f.new_person_name + " (draft)" })),
    ...active.map(p => ({ value: "person:" + p.person_id, label: p.name }))];
  const editableDraft = choice === "new" || (choice.startsWith("draft:") && !review.faces.some(f => f.face_id !== face.face_id && faceRef(f) === choice));
  const editSharedFields = rankCountry && !editableDraft && choice === original && choice.startsWith("draft:");
  const nameRef = useRef(null);
  // An existing draft's temporary name was confirmed when it was staged; keep it on edit.
  const temporary = useTemporaryName({ enabled: editableDraft, confirmedName: choice.startsWith("draft:") ? drafts.get(choice)?.new_person_name || "" : "" });
  const select = value => {
    setChoice(value); setConfirmed(false); setDuplicates([]); setError(""); setFields(fieldsFor(value));
    setNotes(value === original ? face.notes : "");
    setMentions(value === original ? face.mentioned_person_ids : []);
  };
  const names = new Map(people.map(p => [p.person_id, p.name]));
  const mentionOptions = Array.from(new Set([...active.map(p => p.person_id), ...mentions])).filter(id => "person:" + id !== choice).map(value => ({ value, label: names.get(value) || value }));
  const save = async (createAnyway = false) => {
    setError(""); setBusy(true);
    try {
      // Issue #122 B1: a new Person with a blank Name asks before using a temporary name.
      const name = editableDraft ? await temporary.resolveName(fields.name) : fields.name;
      if (name === null) { nameRef.current?.focus(); return; }
      if (name !== fields.name) changeField("name", name);
      const result = await onSave(review, face.face_id, {
        name, importance: fields.importance, added_by: fields.added_by,
        ...(rankCountry ? { rank: fields.rank, country: fields.country } : {}),
        choice, notes, mentions, quality,
        identity_confirmed: confirmed, create_anyway: createAnyway });
      if (result.duplicate_candidates?.length) setDuplicates(result.duplicate_candidates);
      else onClose();
    } catch (failure) { setError(failure.message); }
    finally { setBusy(false); }
  };
  return <Modal opened classNames={{ overlay: "review-sheet-overlay", content: "review-sheet" }} title="Edit face decision" centered size="lg" onClose={() => { if (!busy) onClose(); }} closeOnClickOutside={false}>
    <form onSubmit={e => { e.preventDefault(); void save(); }}><Stack gap="sm">
      <div className="review-person-row"><Portrait path={face.crop_path} large /><div><Text fw={650}>Face {review.faces.indexOf(face) + 1}</Text><Text size="sm">Current decision · {faceLabel(face, people)}</Text></div></div>
      <Select label="Face decision" searchable allowDeselect={false} value={choice} data={options} onChange={select} />
      {editableDraft && <SimpleGrid cols={{ base: 1, sm: 2 }}>
        <TextInput ref={nameRef} label="Name" value={fields.name} placeholder={temporary.placeholder} description="Leave blank to use a temporary name."
          inputWrapperOrder={["label", "input", "description", "error"]} onChange={e => changeField("name", e.target.value)} />
        {rankCountry && <TextInput required label="Rank" value={fields.rank} onChange={e => changeField("rank", e.target.value)} />}
        {rankCountry && <CountrySelect value={fields.country} onChange={v => changeField("country", v)} />}
        <Select required label="Tag" data={NEW_PERSON_IMPORTANCE_OPTIONS} value={fields.importance} onChange={v => changeField("importance", v)} />
        <TextInput label="Added by" value={fields.added_by} onChange={e => changeField("added_by", e.target.value)} />
      </SimpleGrid>}
      {editSharedFields && <SimpleGrid cols={{ base: 1, sm: 2 }}>
        <TextInput required label="Rank" value={fields.rank} onChange={e => changeField("rank", e.target.value)} />
        <CountrySelect value={fields.country} onChange={v => changeField("country", v)} />
      </SimpleGrid>}
      {choice !== original && <Alert color="orange" title="Identity change">
        Previous Sighting Note · {face.notes || "None"}<br />Previous mentions · {face.mentioned_person_ids.map(id => names.get(id) || id).join(", ") || "None"}
        <Checkbox mt="xs" checked={confirmed} onChange={e => setConfirmed(e.currentTarget.checked)} label="I reviewed the identity change and its sighting information" />
      </Alert>}
      {choice !== "exclude" && <>
        <Textarea label="Sighting Notes" value={notes} onChange={e => setNotes(e.currentTarget.value)} />
        <MultiSelect label="People mentioned" searchable data={mentionOptions} value={mentions} onChange={setMentions} />
        {face.quality_status === "bad" && <Select label="Low-quality face" allowDeselect={false} value={quality} onChange={setQuality} data={[{ value: "PROOF_ONLY", label: "Keep as proof only" }, { value: "POOR_ACCEPTED", label: "Use for recognition" }]} />}
      </>}
      {duplicates.length > 0 && <Alert color="orange" title="Possible proof-only match">{duplicates.map(p => p.name).join(", ")}<Button ml="sm" variant="light" disabled={busy} onClick={() => save(true)}>Create anyway</Button></Alert>}
      {error && <Alert role="alert" color="red">{error}</Alert>}
      <Group justify="flex-end"><Button disabled={busy} variant="default" onClick={onClose}>Cancel</Button>
        <Button type="submit" disabled={busy || (choice !== original && !confirmed)}>Save face decision</Button></Group>
    </Stack></form>
    <TemporaryNameDialog {...temporary.dialogProps} />
  </Modal>;
}
