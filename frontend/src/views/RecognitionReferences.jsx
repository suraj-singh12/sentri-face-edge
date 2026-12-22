import { useEffect, useRef, useState } from "react";
import { Button, Group, Image, Modal, Select, Stack, Text } from "@mantine/core";
import { IconArrowLeft, IconPhoto, IconPlus } from "@tabler/icons-react";
import { mediaUrl } from "../utils.js";
import { usePersistentState } from "../hooks/usePersistentState.js";
import { SfNote, SfSheetSub } from "../components/R4Layout.jsx";

const QUALITY_NOTES = {
  too_blurry: "The photo looks blurry.",
  too_dark: "The photo looks dark.",
  too_bright: "The photo looks too bright.",
  face_too_small: "The face is small in this photo.",
  face_box_outside_image: "Part of the face may be out of view.",
  missing_landmarks: "Some facial features are hard to see.",
  low_detector_confidence: "The face is hard to see.",
};

export function ReferenceQuality({ draft }) {
  switch (String(draft.quality).toLowerCase()) {
    case "good":
      return <SfNote tone="pos">One face detected · good quality.</SfNote>;
    case "bad":
      return <SfNote tone="warn">One face detected · low quality. Decide how it may be used.</SfNote>;
    default: {
      const reason = draft.quality_reasons?.map(key => QUALITY_NOTES[key]).find(Boolean);
      return <SfNote tone="warn">One face detected · usable. {reason || "The face may be hard to recognize."} Choose a sharper photo if you have one.</SfNote>;
    }
  }
}

const REFERENCE_LIMIT = 4;
const STATE_CAPTIONS = {
  GOOD: "Reference Only · used for recognition",
  POOR_ACCEPTED: "Reference Only · low quality, used for recognition",
  PROOF_ONLY: "Reference Only · Proof Only",
};

// r4 library.js refsSheet() and addRef(): a management sheet and a dedicated add sheet.
// The server owns eligibility, quality, ownership, the active-source cap and lifecycle.
export function RecognitionReferences({ opened, onClose, person, data = {}, actions, canMutate, startAdding = false }) {
  const [adding, setAdding] = useState(startAdding);
  const [acknowledged, setAcknowledged] = useState(false);
  const [draft, setDraft] = useState(null);
  const [resumed, setResumed] = useState(false);
  const [quality, setQuality] = useState("PROOF_ONLY");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [commands, setCommands] = usePersistentState("sentriface.reference.commands", {});
  const focusTarget = useRef(null);
  useEffect(() => {
    if (opened) {
      const staged = data.drafts?.[0] || null;
      setAdding(startAdding || Boolean(staged));
      setDraft(staged);
      setResumed(Boolean(staged));
      setQuality("PROOF_ONLY");
      setAcknowledged(false);
      setError("");
      setNotice("");
    }
  }, [opened, person.person_id]);
  useEffect(() => {
    if (opened) requestAnimationFrame(() => focusTarget.current?.focus());
  }, [adding, opened]);
  const run = async (action) => {
    setBusy(true); setError("");
    try { await action(); }
    catch (e) { setError(e.message); }
    finally { setBusy(false); }
  };
  const references = data.references || [];
  const activeCount = data.active_count || 0;
  const full = activeCount >= REFERENCE_LIMIT;
  const poor = draft && String(draft.quality).toLowerCase() === "bad";
  const active = references.filter(reference => reference.active);
  const retired = references.filter(reference => !reference.active);
  const close = () => { if (!busy) onClose(); };
  const showList = () => { setAdding(false); setError(""); };

  const confirm = () => run(async () => {
    const id = commands[draft.review_id] || crypto.randomUUID();
    setCommands(c => ({ ...c, [draft.review_id]: id }));
    let result;
    try {
      result = await actions.confirm(person.person_id, draft, poor ? quality : "GOOD", acknowledged, id);
    } catch (e) {
      // A definitive rejected command needs a new ID after correction.
      // Keep the ID for a lost/network response so retry is exact.
      if (e.status >= 400 && e.status < 500) setCommands(c => ({ ...c, [draft.review_id]: crypto.randomUUID() }));
      throw e;
    }
    setDraft(null); setResumed(false); setAdding(false);
    setNotice(result.created_reference_ids?.length
      ? "Reference photo added."
      : "Already present, or no new biometric value. No additional Reference slot was used.");
  });
  const cancelUpload = () => run(async () => {
    await actions.cancel(person.person_id, draft.review_id);
    setDraft(null); setResumed(false);
    setNotice("Upload cancelled. The staged image was removed.");
    setAdding(false);
  });

  const tile = (reference) => (
    <div key={reference.reference_id} className="sf-ref-tile reference-photo-card" data-active={reference.active || undefined}>
      <Image src={mediaUrl(reference.crop_path || reference.source_image)} fit="cover" alt="Reference Only photograph" className="sf-ref-image" />
      <div className="sf-cap sf-ref-caption">{STATE_CAPTIONS[reference.recognition_state] || "Reference Only · quality unavailable"}</div>
      {reference.recognition_conflict && <SfNote tone="warn" className="sf-ref-conflict">Another person shares this face sample. It stays assigned here and is excluded from recognition until the conflict is resolved.</SfNote>}
      <Button size="xs" variant="default" fullWidth mt={6} disabled={!canMutate || busy || (!reference.active && full)}
        title={!reference.active && full ? "Four references are already in use. Retire one first." : undefined}
        onClick={() => run(async () => {
          await actions.lifecycle(person.person_id, reference.reference_id, !reference.active, crypto.randomUUID());
          setNotice(reference.active ? "Reference photo retired. Its history is kept." : "Reference photo in use again.");
        })}>
        {reference.active ? "Retire" : "Use again"}
      </Button>
    </div>
  );

  return <Modal opened={opened} onClose={close} centered size={adding ? 600 : 860}
    title={adding ? "Add a reference photo" : "Reference photos"}
    closeButtonProps={{ "aria-label": adding ? "Close Add a reference photo" : "Close Reference Photos", disabled: busy }}
    closeOnClickOutside={!busy} classNames={{ body: "sf-ref-body" }}>
    {adding ? <Stack gap={12}>
      <SfSheetSub>Reference Only · {person.name}</SfSheetSub>
      {resumed && draft ? <SfNote tone="warn">You chose this image earlier and have not added it yet. Confirm it, or cancel the upload.</SfNote> : null}
      <SfNote tone="info">A reference photo is for a known person when you cannot say where or when the picture was taken. Reference photos do not create sightings, Events, or connections.</SfNote>
      <Text size="sm">Use a cropped image containing only this person’s face. Do not upload group or scene photographs. A photo with no face, or with more than one, is refused.</Text>
      <label className="sf-check">
        <input ref={focusTarget} type="checkbox" checked={acknowledged} disabled={busy} onChange={e => setAcknowledged(e.currentTarget.checked)} />
        <span><b>No reliable Event context is available for this photo.</b><br /><span className="sf-muted">If you do know where and when it was taken, add it through Check a photo so the sighting is recorded.</span></span>
      </label>
      <Group gap={8}>
        <Button component="label" variant="default" leftSection={<IconPhoto size={14} />} disabled={!canMutate || !acknowledged || busy || (full && !draft)}>
          {draft ? "Choose a different image…" : "Choose cropped image…"}
          <input type="file" accept="image/*" hidden disabled={!canMutate || !acknowledged || busy || (full && !draft)}
            onChange={e => { const file = e.target.files?.[0]; e.target.value = ""; if (file) run(async () => {
              if (draft) { await actions.cancel(person.person_id, draft.review_id); setDraft(null); }
              const result = await actions.prepare(person.person_id, file); setDraft(result); setResumed(false); setQuality("PROOF_ONLY");
              setCommands(c => ({ ...c, [result.review_id]: crypto.randomUUID() }));
            }); }} />
        </Button>
        {busy ? <Text size="xs" c="dimmed" role="status">Checking the image…</Text> : null}
      </Group>
      {!draft ? null : <div className="sf-ref-selected">
        <Image src={mediaUrl(draft.image_path)} fit="cover" alt="Staged Reference Only image" className="sf-ref-staged" />
        <Stack gap={8} className="sf-grow">
          <ReferenceQuality draft={draft} />
          {poor && <Select allowDeselect={false} label="Poor-quality reference decision" value={quality} onChange={setQuality} disabled={busy}
            data={[{ value: "PROOF_ONLY", label: "Proof Only — kept, excluded from recognition" }, { value: "POOR_ACCEPTED", label: "Accept poor quality for recognition" }]} />}
        </Stack>
      </div>}
      {error && <SfNote tone="crit" role="alert">{error}</SfNote>}
      {full && !draft ? <SfNote tone="warn">Four references are already in use. Retire one before adding another.</SfNote> : null}
      <Group justify="space-between" gap={8} mt={4} wrap="wrap">
        <Button variant="subtle" color="gray" leftSection={<IconArrowLeft size={14} />} disabled={busy} onClick={showList}>Back to reference photos</Button>
        <Group gap={8}>
          <Button variant="default" disabled={busy || !draft} onClick={cancelUpload}>Cancel upload</Button>
          <Button disabled={!canMutate || !acknowledged || busy || !draft || (poor && !quality)} loading={busy && Boolean(draft)} onClick={confirm}>Confirm Reference Only</Button>
        </Group>
      </Group>
    </Stack> : <Stack gap={12}>
      <SfSheetSub>{person.name}</SfSheetSub>
      <SfNote tone="info">Reference photos only help recognize {person.name}. They are not sightings and do not create sightings, Events, or connections.</SfNote>
      {data.has_encounter_coverage && <Text size="sm" c="dimmed">Event photos already help recognize this person. Add a reference only if it contributes a useful face image and has no known Event.</Text>}
      {notice && <SfNote tone="pos" role="status">{notice}</SfNote>}
      {error && <SfNote tone="crit" role="alert">{error}</SfNote>}
      <Group justify="space-between" gap={8}>
        <h3 className="sf-ref-heading">In use ({activeCount} of {REFERENCE_LIMIT})</h3>
        <Button ref={focusTarget} variant="default" size="xs" leftSection={<IconPlus size={13} />} disabled={!canMutate || busy || full}
          title={full ? "Four is the most a person can have. Retire one first." : undefined}
          onClick={() => { setAdding(true); setAcknowledged(false); setNotice(""); setError(""); }}>
          {data.drafts?.length || draft ? "Resume staged photo…" : "Add reference photo…"}
        </Button>
      </Group>
      {active.length > activeCount && <Text size="sm" c="dimmed">Legacy history contains multiple assignments for an exact image. It counts as one active source; retire each active historical assignment to free that source's slot.</Text>}
      {active.length ? <div className="sf-ref-grid">{active.map(tile)}</div>
        : <Text size="sm" c="dimmed">No reference photos. Recognition uses the faces from this person’s Events.</Text>}
      {retired.length ? <>
        <h3 className="sf-ref-heading">Retired ({retired.length})</h3>
        <div className="sf-ref-grid" data-retired>{retired.map(tile)}</div>
      </> : null}
      <Group justify="flex-end" mt={4}><Button onClick={onClose} disabled={busy}>Done</Button></Group>
    </Stack>}
  </Modal>;
}
