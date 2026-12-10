import { useRef, useState } from "react";
import { Button, SegmentedControl } from "@mantine/core";
import { IconArrowBackUp, IconArrowRight, IconCheck } from "@tabler/icons-react";
import { FaceDecisionSummary } from "./FaceDecisionSummary.jsx";
import { SightingNoteField } from "./SightingNoteField.jsx";
import { SfNote } from "./R4Layout.jsx";
import { Portrait } from "./ReviewFaces.jsx";

const LOW_QUALITY_OPTIONS = [{ value: "PROOF_ONLY", label: "Keep as proof only" }, { value: "POOR_ACCEPTED", label: "Also use for recognition" }];
const lowQualityCaption = value => value === "POOR_ACCEPTED"
  ? "It will be used to suggest this person in future. Poor photos can cause wrong suggestions."
  : "It is kept with the Event as proof, and is not used to suggest this person.";

// Issue #122 A11: r4 identify.js stFaces after "This is …" for an existing person, in place of the
// separate Record sighting dialog. The decision draft is the existing follow-up state, so its note,
// mentions and quality choices persist across navigation and reload; "Next face" submits it through
// the existing staging write, and finalization still happens only when the review is completed.
export function ExistingSightingPanel({ values, people = [], face, person, onChange: change, onSubmit, onEdit, nextLabel = "Next face", qualityChoice = null }) {
  const [busy, setBusy] = useState(false);
  const saving = useRef(false);
  const name = values.name || person?.name || "";
  // A person drafted earlier in this review is chosen like an existing one but stays "new".
  const draft = values.action === "draft";
  const detail = draft ? ["New person", values.rank].filter(Boolean).join(" · ") : [person?.metadata?.rank, person?.metadata?.country].filter(Boolean).join(" · ");
  const submit = async event => {
    event.preventDefault();
    if (saving.current) return;
    saving.current = true;
    setBusy(true);
    try { await onSubmit(event); } finally { saving.current = false; setBusy(false); }
  };
  const poorFaces = values.poorFaces || [];
  return <form className="review-sighting-inline" onSubmit={submit} noValidate aria-label={`Sighting of ${name}`}>
    <div className="review-compare batch-face-compare">
      <figure>{face}<figcaption>This face</figcaption></figure>
      <IconCheck aria-hidden="true" size={16} />
      <figure>{draft ? face : <Portrait path={person?.representative_image || null} label={name} />}
        <figcaption><b>{name}</b>{detail && <small>{detail}</small>}</figcaption></figure>
    </div>
    <FaceDecisionSummary kind={draft ? "new" : "existing"} name={name} firstPhoto={Boolean(!draft && person && !person.representative_image)}
      action={<Button variant="default" size="compact-sm" leftSection={<IconArrowBackUp size={14} />} disabled={busy}
        aria-label="Change this face decision" onClick={onEdit}>Change</Button>} />
    <SightingNoteField value={values.notes || ""} mentionIds={values.mentionedPersonIds || []} people={people}
      ownerId={values.personId} ownerName={name} disabled={busy}
      onChange={(text, ids) => { change("notes", text); change("mentionedPersonIds", ids); }} />
    {poorFaces.map((item, index) => <div key={item.id} className="review-lowq-choice">
      <SfNote tone="warn">{poorFaces.length > 1 ? `Face ${index + 1} is small or blurred.` : "This face is small or blurred."}</SfNote>
      <span className="review-lowq-label" id={`lowq-${item.id}`}>Use this low-quality face for recognition?</span>
      <SegmentedControl aria-labelledby={`lowq-${item.id}`} data={LOW_QUALITY_OPTIONS} disabled={busy}
        value={values.poorFaceChoices?.[item.id] || "PROOF_ONLY"}
        onChange={value => change("poorFaceChoices", { ...(values.poorFaceChoices || {}), [item.id]: value })} />
      <small>{lowQualityCaption(values.poorFaceChoices?.[item.id] || "PROOF_ONLY")}</small>
    </div>)}
    {qualityChoice && <div className="review-lowq-choice">
      <SfNote tone="warn">This face is small or blurred.</SfNote>
      <small>{lowQualityCaption(qualityChoice)}</small>
    </div>}
    <div className="review-sighting-next">
      <Button type="submit" loading={busy} rightSection={nextLabel === "Next face" ? <IconArrowRight size={14} /> : null}>{nextLabel}</Button>
    </div>
  </form>;
}
