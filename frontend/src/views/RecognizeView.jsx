import { ReviewShortcutScope } from "../components/ReviewShortcutScope.jsx";
import { ReviewSuggestion } from "../components/ReviewSuggestion.jsx";
import { ReviewReceipt } from "../components/ReviewReceipt.jsx";
import { ReviewPeoplePicker } from "../components/ReviewPeoplePicker.jsx";
import { finalDecision, resolvedRecognitionPerson } from "../reviewState.js";
import { useEffect, useMemo, useState } from "react";
import {
  Alert,
  Badge,
  Box,
  Button,
  Card,
  Group,
  Loader,
  Modal,
  Progress,
  Select,
  Stack,
  Switch,
  Text,
  ThemeIcon,
} from "@mantine/core";
import {
  IconAlertTriangle,
  IconCheck,
  IconClock,
  IconInfoCircle,
  IconPhoto,
  IconAdjustmentsHorizontal,
  IconSearch,
  IconUserPlus,
  IconArrowRight,
  IconCalendarEvent,
  IconUsers,
  IconX,
} from "@tabler/icons-react";

import { fileDateHint } from "../fileDates.js";
import { ReviewSteps } from "../components/ReviewSteps.jsx";
import { ReviewFinish } from "../components/ReviewFinish.jsx";
import { FaceDecisionSummary } from "../components/FaceDecisionSummary.jsx";
import { Kbd } from "../components/Kbd.jsx";
import { ReviewFaces } from "../components/ReviewFaces.jsx";
import { ConfirmDialog } from "../components/ConfirmDialog.jsx";
import { SfNote } from "../components/R4Layout.jsx";
import { RecognitionFollowupForm } from "../components/RecognitionFollowupForm.jsx";
import { ExistingSightingPanel } from "../components/ExistingSightingPanel.jsx";
import { DraftEventDetails, EncounterDetailsModal } from "../components/EncounterDetailsModal.jsx";
import { useIntentionalFormScroll } from "../hooks/useIntentionalFormScroll.js";
import { GalleryPanel, PersonName } from "../components/Shared.jsx";
import { isNewPersonSuggestion, matchDisplay, mediaUrl, qualityColor } from "../utils.js";

const FACE_COLORS = ["#35d6d0", "#bd83ff", "#f5a623", "#59a7ff", "#f472b6", "#a3e635"];

export function RecognizeView({
  active = true,
  people = [],
  canAdd = false,
  unresolvedFaceCount = 0, onOpenQueue, onOpenProfile,
  recognizeFileRef,
  checkingPhoto,
  onCancelCheck,
  recognition,
  selectedFaceIndex,
  recognitionGallery,
  recognitionGalleryImage,
  recognitionAcceptedFaces = [],
  recognitionFaceDecisions = {},
  recognitionReviewReady = false,
  recognitionFollowup,
  recognitionFollowupDone,
  completion, onOpenEvent, onDismissReceipt,
  proofOnlyDuplicateCandidates = [],
  targetPerson,
  qualityOnly = true,
  onQualityOnlyChange,
  eventDraft,
  onEventStart,
  onEventChange,
  onEventConfirm,
  onEditEvent,
  onReviewIdentities,
  onReopenIdentities,
  onEditFace,
  onDecideRelation,
  onRecognizeFile,
  onLoadAnother,
  onSelectFace,
  onAccept,
  onEnrollTarget,
  onNew,
  onSelectExisting,
  onSkip,
  onDiscard,
  onComplete,
  onClear,
  onGallery,
  onGalleryImage,
  onGalleryBack,
  onLoadPeopleCandidates,
  onFollowupChange,
  onFollowupSubmit,
  onUseProofOnlyDuplicate,
  onCreateAfterProofOnlyCheck,
  onDismissProofOnlyCheck,
  onFollowupClear,
  onCancelTarget,
  onClearResult,
}) {
  const faces = recognition?.faces || [];
  const selectedFace = faces.find((face) => face.index === selectedFaceIndex) || faces[0] || null;
  const [clearRequested, setClearRequested] = useState(false);
  const [savingPhoto, setSavingPhoto] = useState(false);
  const [editingEvent, setEditingEvent] = useState(null);
  const [manualMatches, setManualMatches] = useState({});
  const [peoplePickerFace, setPeoplePickerFace] = useState(null);
  const [peopleLoading, setPeopleLoading] = useState(false);
  const [peopleQuery, setPeopleQuery] = useState("");
  const [peoplePickerMode, setPeoplePickerMode] = useState("biometric");
  const [peopleCandidates, setPeopleCandidates] = useState({});
  const selectedManualMatch = manualMatches[selectedFace?.index] || null;
  const decision = recognitionFaceDecisions[selectedFace?.index];
  const accepted = recognitionAcceptedFaces.includes(selectedFace?.index);
  const selectedMatch = accepted
    ? resolvedRecognitionPerson(recognition?.faceResolutions?.[selectedFace?.index], selectedFace?.matches)
    : selectedManualMatch || (selectedFace?.decision !== "unknown" ? selectedFace?.matches?.[0] : null);
  const selectedDecided = finalDecision(decision);
  const reviewFaces = recognition?.faces || [];
  const undecidedCount = reviewFaces.filter((face) => !finalDecision(recognitionFaceDecisions[face.index])).length;
  // Issue #122 A11: an existing person is recorded inline; New person and Add Face keep their forms.
  const inlineSighting = Boolean(recognitionFollowup && recognitionFollowup.action !== "new" && !targetPerson && recognition?.encounterMetadata);
  const nextUndecided = [...reviewFaces].sort((left, right) => left.index - right.index)
    .find(face => face.index !== selectedFace?.index && !recognitionFaceDecisions[face.index]) || null;
  const completeHint = recognitionReviewReady || !reviewFaces.length ? ""
    : undecidedCount ? `${undecidedCount} face${undecidedCount === 1 ? " still needs" : "s still need"} Accept or Discard. Skipped faces stay undecided.`
      : "Every face is discarded, so there is nothing to save. Use Clear to finish with this photo.";
  const selectedIsKnown = Boolean(selectedMatch && !isNewPersonSuggestion(selectedMatch));
  const selectedProfile = selectedIsKnown ? people.find(person => person.person_id === selectedMatch.person_id) : null;
  const referenceImage = selectedMatch?.representative_image || selectedProfile?.representative_image;
  const imageSrc = recognition?.inputPath ? mediaUrl(recognition.inputPath) : null;
  const imageSize = useImageSize(imageSrc);
  const [draggingPhoto, setDraggingPhoto] = useState(false);
  const [sort, setSort] = useState("index");
  const [qualityOverride, setQualityOverride] = useState(null);
  const [targetConflict, setTargetConflict] = useState(null);
  const [followupRef, scrollToFollowup] = useIntentionalFormScroll(recognitionFollowup?.identityOperationId);
  const sortedFaces = useMemo(() => [...faces].sort((left, right) => {
    if (sort === "quality") return (right.quality?.score || 0) - (left.quality?.score || 0) || left.index - right.index;
    if (sort === "confidence") return (right.box?.confidence || 0) - (left.box?.confidence || 0) || left.index - right.index;
    return left.index - right.index;
  }), [faces, sort]);
  useEffect(() => {
    setSavingPhoto(false);
    setQualityOverride(null);
    setManualMatches({});
    setPeoplePickerFace(null);
    setPeopleQuery("");
    setPeopleCandidates({});
  }, [recognition?.inputPath]);

  const conflictingMatch = (face) => {
    const match = face?.matches?.[0];
    return face?.decision !== "unknown" && match?.person_id && match.person_id !== targetPerson?.person_id
      ? match
      : null;
  };
  const continueTargetEnrollment = (face, forceBadQuality = false) => {
    const conflict = conflictingMatch(face);
    if (conflict) {
      setTargetConflict({ face, conflict, forceBadQuality });
      return;
    }
    onEnrollTarget(face.index, forceBadQuality);
  };
  const requestFaceAction = (action, faceIndex, chosenPerson = null) => {
    if (!canAdd) return;
    const face = faces.find((item) => item.index === faceIndex);
    if (!face) return;
    const person = chosenPerson || manualMatches[faceIndex] || null;
    onSelectFace(faceIndex);
    if (targetPerson) {
      if (face.quality?.status === "bad") {
        setQualityOverride({ action: "target", face, selectedPerson: targetPerson });
        return;
      }
      scrollToFollowup();
      continueTargetEnrollment(face);
      return;
    }
    if (face.quality?.status === "bad") {
      setQualityOverride({ action, face, selectedPerson: person });
      return;
    }
    scrollToFollowup();
    if (action === "accept") onAccept(faceIndex, false, person);
    else onNew(faceIndex);
  };

  const confirmQualityOverride = (acceptForRecognition = true) => {
    if (!qualityOverride) return;
    const { action, face, selectedPerson } = qualityOverride;
    setQualityOverride(null);
    scrollToFollowup();
    if (action === "target") continueTargetEnrollment(face, acceptForRecognition);
    else if (action === "accept") onAccept(face.index, acceptForRecognition, selectedPerson || null);
    else onNew(face.index, acceptForRecognition);
  };

  const openPeoplePicker = async (faceIndex) => {
    setPeoplePickerFace(faceIndex);
    setPeopleQuery("");
    setPeoplePickerMode("biometric");
    if (peopleCandidates[faceIndex]) return;
    setPeopleLoading(true);
    try {
      const payload = await onLoadPeopleCandidates(faceIndex);
      setPeopleCandidates((current) => ({ ...current, [faceIndex]: payload.candidates || [] }));
    } finally {
      setPeopleLoading(false);
    }
  };

  const choosePerson = (person) => {
    const faceIndex = peoplePickerFace;
    const chosen = { ...person, classification: "manual", is_known: true, manual_selection: true };
    onSelectExisting();
    setManualMatches((current) => ({ ...current, [faceIndex]: chosen }));
    setPeoplePickerFace(null);
    setPeopleQuery("");
    onGalleryBack();
    // Issue #122 A11: r4 browse() "Choose" is the decision; the sighting note follows inline.
    if (recognition?.encounterMetadata) requestFaceAction("accept", faceIndex, chosen);
  };

  const chooseNewPerson = () => {
    const faceIndex = peoplePickerFace;
    setManualMatches((current) => {
      const next = { ...current };
      delete next[faceIndex];
      return next;
    });
    setPeoplePickerFace(null);
    setPeopleQuery("");
    onGalleryBack();
    requestFaceAction("new", faceIndex);
  };

  if (targetPerson) return <Alert color="orange" title="Use Reference Photos">
    <Text>This older Add Face draft cannot be confirmed through Check a photo. Cancel it, then open {targetPerson.name}'s Reference Photos to upload a cropped single-face image and acknowledge that no reliable Event context is available.</Text>
    <Button mt="sm" variant="default" onClick={onCancelTarget}>Cancel older enrollment draft</Button>
  </Alert>;

  const fileInput = <input ref={recognizeFileRef} className="hidden-file" type="file" accept="image/*" onChange={onRecognizeFile} />;
  const progress = checkingPhoto && <Modal opened size={560} classNames={{ overlay: "review-sheet-overlay" }} title="Checking the photo" centered onClose={onCancelCheck} closeOnClickOutside={false}>
    <Stack><Text size="sm" role="status">{checkingPhoto}</Text><progress aria-label="Checking your photo" className="review-indeterminate" />
      <Group justify="flex-end"><Button variant="default" onClick={onCancelCheck}>Cancel</Button></Group>
    </Stack>
  </Modal>;
  const qualitySwitch = <Switch labelPosition="left" description="Clear faces can be used for recognition. You decide whether a low-quality face is kept as proof only." checked={qualityOnly} onChange={(event) => onQualityOnlyChange?.(event.currentTarget.checked)} label="Prefer quality photos for recognition" />;
  const steps = ["Results", "Event", "Faces", "Relationships", "Finish"];
  if (completion && !recognition && !checkingPhoto) return <>
    {fileInput}<ReviewReceipt completion={completion} people={people} onOpen={onOpenEvent} onOpenProfile={onOpenProfile}
      onContinue={onDismissReceipt} continueLabel="Check another photo" />
  </>;
  if (checkingPhoto || !recognition || !faces.length) return <section className="identify-start">
    {fileInput}{progress}
    <h2>Who is in this photo?</h2><p>SentriFace finds each face and shows who it resembles. You can look, or record the photo as an Event.</p>
    {!checkingPhoto && recognition && <Alert color="orange" title="No faces were detected">
      Choose a clearer photo to try again. <Button variant="subtle" onClick={onClearResult}>Clear</Button>
    </Alert>}
    <div className="identify-drop" onClick={onLoadAnother} data-dragging={draggingPhoto || undefined}
      onDragOver={event => { event.preventDefault(); setDraggingPhoto(true); }}
      onDragLeave={() => setDraggingPhoto(false)} onDrop={(event) => {
      event.preventDefault();
      setDraggingPhoto(false);
      if (event.dataTransfer.files.length === 1) onRecognizeFile(event.dataTransfer.files[0]);
    }}>
      <span className="identify-drop-icon"><IconPhoto size={26} aria-hidden="true" /></span><h3>Drop a photo here</h3><p>One photo, with one person or several.</p>
      <Button className="identify-choose" type="button">Choose a photo…</Button>
      <Text size="sm" c="dimmed">Checking a photo adds nothing to People or Events.</Text>
    </div>
    <div className="review-how">
      <div><IconSearch size={18} /><strong>Look</strong><span>Inspect possible matches for each face.</span></div>
      <div><IconUsers size={18} /><strong>Decide</strong><span>Confirm who was there or add a new Person.</span></div>
      <div><IconCalendarEvent size={18} /><strong>Record</strong><span>Add Event details and finish when you are ready.</span></div>
    </div>
    {canAdd && qualitySwitch}
    {canAdd && unresolvedFaceCount > 0 && <div className="review-context identify-resume">
      <IconInfoCircle size={17} /><span>{unresolvedFaceCount} {unresolvedFaceCount === 1 ? "face is" : "faces are"} waiting for a decision.</span>
      <Button variant="subtle" size="compact-sm" onClick={onOpenQueue}>Continue in Review photos</Button>
    </div>}
    {!qualityOnly && <Text size="sm" c="dimmed">Low-quality samples may reduce recognition accuracy.</Text>}
  </section>;

  const canvas = <section className="photo-review-canvas" aria-label="Photo and detected faces">
        <div className="review-lightbox"><AnnotatedImage src={imageSrc} faces={faces} imageSize={imageSize} selectedFaceIndex={selectedFace?.index} onSelectFace={index => { if (!recognitionFollowup) onSelectFace(index); }} /></div>
        <div className="review-face-strip" aria-label="Detected faces">
          {sortedFaces.map(face => {
            const record = recognition?.faceResolutions?.[face.index];
            const value = recognitionFaceDecisions[face.index];
            const person = resolvedRecognitionPerson(record, face.matches);
            const status = value === "EXCLUDE" ? "Discarded" : value === "SKIP" ? "Skipped" : finalDecision(value) ? "Accepted" : "Undecided";
            const label = recognition.encounterMetadata ? [`Face ${face.index}`, person?.name, status].filter(Boolean).join(" · ") : `Face ${face.index}`;
            return <button key={face.index} data-review-face aria-label={label} title={label} aria-pressed={selectedFace?.index === face.index} disabled={Boolean(recognitionFollowup)} onClick={() => onSelectFace(face.index)}>
              <FaceCrop src={imageSrc} face={face} imageSize={imageSize} /><span>{face.index}</span>
              {value && <i aria-hidden="true" data-decision={value}>{({ACCEPT_EXISTING_PERSON:"✓", ACCEPT_NEW_PERSON:"+", EXCLUDE:"×", SKIP:"…"})[value]}</i>}
            </button>;
          })}
          <small className="review-strip-count">{faces.length-undecidedCount} of {faces.length} decided</small>
        </div>
      </section>;

  const qualityOptions = <details>
    <summary>Face quality and detection</summary>
    <FaceQualityCard src={imageSrc} face={selectedFace} imageSize={imageSize} />
    {qualitySwitch}
    {!qualityOnly && <Text size="xs">Low-quality samples may reduce recognition accuracy. Re-run recognition to apply this choice.</Text>}
    {faces.length > 1 && <Select label="Sort detected faces" value={sort} onChange={setSort}
      data={[{ value: "index", label: "Face order" }, { value: "quality", label: "Quality" }, { value: "confidence", label: "Detection" }]}
      leftSection={<IconAdjustmentsHorizontal size={14} />} allowDeselect={false} />}
  </details>;

  const compare = <div className="review-compare">
    <figure><FaceCrop src={imageSrc} face={selectedFace} imageSize={imageSize} /><figcaption>This face</figcaption></figure>
    <IconArrowRight size={17} aria-hidden="true" />
    <figure>{decision === "EXCLUDE" ? <div className="review-no-portrait">Not used</div> : referenceImage && selectedIsKnown
      ? <img src={mediaUrl(referenceImage)} alt={selectedMatch.name} />
      : selectedMatch?.staged_new ? <FaceCrop src={imageSrc} face={selectedFace} imageSize={imageSize} /> : <div className="review-no-portrait">{accepted && !selectedMatch ? "Loading saved decision…" : selectedIsKnown ? "Photograph unavailable" : "Nobody on file looks similar"}</div>}
      <figcaption>{decision === "EXCLUDE" ? "Left out of this Event" : selectedIsKnown ? selectedMatch.name : "No suggestion"}
        {decision !== "EXCLUDE" && selectedProfile && <small>{[selectedProfile.metadata?.rank, selectedProfile.metadata?.country].filter(Boolean).join(" · ")}</small>}</figcaption></figure>
  </div>;
  const inspectSuggestion = selectedIsKnown && <ReviewSuggestion key={selectedFace.index}
    match={selectedMatch} candidates={selectedFace.matches.filter(item => item.person_id)}
    people={people} face={<FaceCrop src={imageSrc} face={selectedFace} imageSize={imageSize} original />}
    onOpenProfile={onOpenProfile} onGallery={() => onGallery(selectedMatch.person_id)}
    onSelect={item => {
      if (!item.is_known) return onGallery(item.person_id);
      setManualMatches(current => ({ ...current, [selectedFace.index]: item }));
    }} />;
  if (!recognition.encounterMetadata || !canAdd) return <>
    {fileInput}
    <ReviewSteps labels={canAdd ? steps : ["Results"]} current={savingPhoto && canAdd ? 1 : 0} />
    <ReviewShortcutScope className="photo-review-work">
      {canvas}
      <section className="photo-review-inspector" aria-label="Recognition results">
        {savingPhoto && canAdd ? <div className="review-body"><EncounterDetailsModal inline opened values={eventDraft} dateHint={fileDateHint([recognition.fileDay])} people={people} onChange={onEventChange} onConfirm={onEventConfirm} onClose={() => setSavingPhoto(false)} /></div> : <><div className="review-body">
        {recognitionGallery ? <GalleryPanel payload={recognitionGallery} selectedImage={recognitionGalleryImage} onImage={onGalleryImage} onBack={onGalleryBack} /> : <>
          <h2>Face {selectedFace.index} of {faces.length}</h2>{compare}
          {inspectSuggestion || <div className="review-context"><IconInfoCircle size={17} aria-hidden="true" /><span>Nobody on file looks similar to this face.</span></div>}
          {!selectedIsKnown && selectedFace.matches?.some(match => match.person_id) && <section><h3>Possible matches</h3>
            {selectedFace.matches.filter(match => match.person_id).map(match => <button className="review-candidate" key={match.person_id} onClick={() => onGallery(match.person_id)}>
              {match.representative_image && <img alt="" src={mediaUrl(match.representative_image)} />}
              <PersonName name={match.name} fw={600} /><span>{matchDisplay(match).badge}</span>
            </button>)}
          </section>}
        <Button variant="default" leftSection={<IconUsers size={16} />} onClick={() => { setPeopleQuery(""); setPeoplePickerMode("biometric"); setPeoplePickerFace(selectedFace.index); }}>Browse People…</Button>
        {qualityOptions}
      </>}</div>
        <footer><Button variant="default" onClick={onClearResult}>Check another photo</Button>{canAdd && <Button onClick={() => { onEventStart(); setSavingPhoto(true); }}>Save as an Event…</Button>}</footer></>}
      </section>
    </ReviewShortcutScope>

    {peoplePickerFace && <ReviewPeoplePicker active={active} face={<FaceCrop src={imageSrc} face={selectedFace} imageSize={imageSize} />} loadProfile={onGallery} onOpenProfile={onOpenProfile} inspection suggestions={selectedFace.matches} allPeople={people} mode={peoplePickerMode} onMode={setPeoplePickerMode}
      query={peopleQuery} onQuery={setPeopleQuery} onClose={() => setPeoplePickerFace(null)}
      />}
  </>;

  if (recognition.eventReview?.phase === "RELATIONS") return <>
    <ReviewFinish key={recognition.reviewId} review={recognition.eventReview} people={people} steps={steps} onBack={async faceId => { await onReopenIdentities(); if (faceId) onSelectFace(Number(faceId.replace("face-", ""))); }} onDecide={onDecideRelation} onComplete={onComplete} />
  </>;

  if (editingEvent && editingEvent.review_id === recognition.reviewId) return <>
    <ReviewSteps labels={steps} current={1} />
    <div className="photo-review-work">{canvas}<section className="photo-review-inspector"><div className="review-body">
      <DraftEventDetails snapshot={editingEvent} people={people} dateHint={fileDateHint([recognition.fileDay])}
        onConfirm={onEditEvent} onClose={() => setEditingEvent(null)} />
    </div></section></div>
  </>;

  return (
    <Modal.Stack>
      {fileInput}
      <ReviewSteps labels={steps} current={2} />
      <ReviewShortcutScope className="photo-review-work">
        {canvas}
        <section className="photo-review-inspector" aria-label="Face decisions">
          <div className="review-body">
          <Text size="sm" c="dimmed"><span>{faceCountLabel(faces.length)}</span> · {recognition.encounterMetadata.eventOccasion}</Text>
          <h2>{recognitionFollowup && !inlineSighting ? (recognitionFollowup.action === "new" ? "New Person" : recognitionFollowup.name) : `Face ${selectedFace.index} of ${faces.length}`}</h2>
          {recognitionGallery ? <GalleryPanel payload={recognitionGallery} selectedImage={recognitionGalleryImage} onImage={onGalleryImage} onBack={onGalleryBack} /> :
            !recognitionFollowup && <>
              {compare}
              {selectedDecided ? <>
                {decision !== "EXCLUDE" && !selectedMatch ? <div className="review-context"><Loader size={14} /><span>Reloading saved decision</span></div> :
                  <FaceDecisionSummary kind={decision === "EXCLUDE" ? "exclude" : selectedMatch?.staged_new ? "new" : "existing"} name={selectedMatch?.name}
                    firstPhoto={Boolean(selectedProfile && !selectedProfile.representative_image)}
                    action={<ReviewFaces review={recognition.eventReview} people={people} selectedId={`face-${selectedFace.index}`} onSave={onEditFace} editLabel="Change" />} />}
                {selectedMatch?.person_id && decision !== "EXCLUDE" && <Group gap="xs">
                  <Button variant="default" onClick={() => onOpenProfile(selectedMatch.person_id)}>Open profile</Button>
                  <Button variant="subtle" onClick={() => onGallery(selectedMatch.person_id)}>Reference gallery</Button>
                </Group>}
              </> : <>
                {decision === "SKIP" && <SfNote tone="warn" className="review-lowq">Left for later. This Event cannot be saved until every face has a decision.</SfNote>}
                {inspectSuggestion || <div className="review-context"><IconInfoCircle size={17} /><span>Nobody on file looks similar to this face. Add them as a new person, or look through People yourself.</span></div>}
                {selectedFace.quality?.status === "bad" && <SfNote tone="warn" className="review-lowq">This face is small or blurred, so suggestions are less reliable.</SfNote>}
                {/* Issue #122 A7: r4 decision stack. A low-quality face still asks how it may be used. */}
                <div className="review-decide" role="group" aria-label="Decide this face">
                  {selectedIsKnown && <Button className="review-decide-primary" aria-keyshortcuts="Enter" leftSection={<IconCheck size={17} />} onClick={() => requestFaceAction("accept", selectedFace.index)}>Yes, this is {selectedMatch.name}<Kbd>↩</Kbd></Button>}
                  <div className="review-decide-row">
                    <Button aria-keyshortcuts="N" variant={selectedIsKnown ? "default" : "filled"} leftSection={<IconUserPlus size={16} />} onClick={() => requestFaceAction("new", selectedFace.index)}>Create new person<Kbd>N</Kbd></Button>
                    <Button aria-keyshortcuts="B" variant="default" leftSection={<IconUsers size={16} />} onClick={() => openPeoplePicker(selectedFace.index)}>Browse People<Kbd>B</Kbd></Button>
                  </div>
                  <div className="review-decide-row" data-tone="quiet">
                    <Button aria-keyshortcuts="S" variant="subtle" color="gray" leftSection={<IconClock size={15} />} onClick={() => onSkip(selectedFace.index)}>Skip for now<Text component="span" className="review-accessible-detail">Come back to this face later</Text><Kbd>S</Kbd></Button>
                    <Button variant="subtle" color="gray" leftSection={<IconX size={15} />} onClick={() => onDiscard(selectedFace.index)}>Discard Face</Button>
                  </div>
                </div>
              </>}
              {qualityOptions}
            </>}
          {completeHint && <Text className="recognize-complete-hint" size="xs" c="dimmed" role="status">{completeHint}</Text>}
      {inlineSighting && <Box ref={followupRef} className="followup-scroll-target recognize-followup-anchor">
        <ExistingSightingPanel values={recognitionFollowup} people={people}
          person={people.find(item => item.person_id === recognitionFollowup.personId) || null}
          face={<FaceCrop src={imageSrc} face={selectedFace} imageSize={imageSize} />}
          qualityChoice={selectedFace?.quality?.status === "bad" ? (recognitionFollowup.forceBadQuality ? "POOR_ACCEPTED" : "PROOF_ONLY") : null}
          onChange={onFollowupChange} onEdit={onSelectExisting} nextLabel={nextUndecided ? "Next face" : "Done"}
          onSubmit={async event => {
            const next = nextUndecided;
            await onFollowupSubmit(event);
            if (next) onSelectFace(next.index);
          }} />
      </Box>}
      {recognitionFollowup && !inlineSighting && <Box ref={followupRef} className="followup-scroll-target recognize-followup-anchor">
        <RecognitionFollowupForm
          people={people}
          values={recognitionFollowup}
          confirmed={recognitionFollowupDone}
          onChange={onFollowupChange}
          onSubmit={onFollowupSubmit}
          onClear={onFollowupClear}
          onCancel={onSelectExisting} face={<FaceCrop src={imageSrc} face={selectedFace} imageSize={imageSize} />}
          addFaceOnly={Boolean(targetPerson)}
        />
      </Box>}
          </div><footer>
            <Button variant="default" disabled={Boolean(recognitionFollowup) || !recognition.eventReview} onClick={() => setEditingEvent(recognition.eventReview)}>Event details</Button>
            <Button variant="subtle" onClick={() => setClearRequested(true)}>Clear</Button>
            <Button className="recognize-complete-button" leftSection={<IconCheck size={16} />} onClick={onReviewIdentities} disabled={!recognitionReviewReady}>Review decisions</Button>
          </footer>
        </section>
      </ReviewShortcutScope>
      <ConfirmDialog opened={active && clearRequested} title="Clear this photo review?"
        message="Your Event details and staged face decisions for this photo will be discarded."
        cancelLabel="Keep reviewing" actionLabel="Clear review" tone="danger"
        onClose={() => setClearRequested(false)} onConfirm={async () => { await onClear(); setClearRequested(false); }} />
      <ConfirmDialog
        opened={active && Boolean(qualityOverride)}
        tone="choice"
        icon={IconAlertTriangle}
        title="Use this low-quality face?"
        cancelLabel="Keep as proof only"
        actionLabel="Also use for recognition"
        size={480}
        onClose={() => setQualityOverride(null)}
        onCancel={() => confirmQualityOverride(false)}
        onConfirm={() => confirmQualityOverride(true)}
      >
        <div className="sf-lowq">
          <FaceCrop src={imageSrc} face={qualityOverride?.face} imageSize={imageSize} className="quality-override-thumb" />
          <div className="sf-lowq-copy">
            <SfNote tone="warn">{`Face ${faceNumber(qualityOverride?.face?.index)} ${qualityOverride?.face?.quality?.reasons?.length
              ? `is ${qualityOverride.face.quality.reasons.map((reason) => qualityReasonLabel(reason).toLowerCase()).join(", ")}`
              : "is small or blurred"}. Recognition may be less accurate.`}</SfNote>
            <dl className="sf-lowq-options">
              <dt>Keep as proof only</dt><dd>It is kept with the Event as proof, and is not used to suggest this person.</dd>
              <dt>Also use for recognition</dt><dd>It will be used to suggest this person in future. Poor photos can cause wrong suggestions.</dd>
            </dl>
          </div>
        </div>
      </ConfirmDialog>
      {peoplePickerFace && <ReviewPeoplePicker active={active} face={<FaceCrop src={imageSrc} face={selectedFace} imageSize={imageSize} />} loadProfile={onGallery} onOpenProfile={onOpenProfile}
        people={peopleCandidates[peoplePickerFace] || []}
        allPeople={people}
        mode={peoplePickerMode}
        onMode={setPeoplePickerMode}
        loading={peopleLoading}
        query={peopleQuery}
        onQuery={setPeopleQuery}
        onClose={() => setPeoplePickerFace(null)}
        onNewPerson={chooseNewPerson}
        onSelect={choosePerson}
      />}
      <Modal opened={active && proofOnlyDuplicateCandidates.length > 0} stackId="proof-only-check" onClose={onDismissProofOnlyCheck}
        title="Possible existing profile" centered closeOnClickOutside={false} closeButtonProps={{ "aria-label": "Back to person details" }}>
        <Stack gap="md">
          <Text size="sm">A proof-only face may match an existing Person. It was not used in normal recognition.</Text>
          {proofOnlyDuplicateCandidates.map((candidate) => (
            <Button key={candidate.person_id} variant="light" onClick={() => onUseProofOnlyDuplicate(candidate)}>Use existing {candidate.name}</Button>
          ))}
          <Button variant="default" onClick={onCreateAfterProofOnlyCheck}>Create new Person anyway</Button>
        </Stack>
      </Modal>
      <ConfirmDialog
        opened={active && Boolean(targetConflict)}
        tone="caution"
        title={`Add to ${targetPerson?.name || "this person"}?`}
        message={`This face looks more like ${targetConflict?.conflict?.name || "another person"}. Add only if you're sure.`}
        actionLabel={`Add to ${targetPerson?.name || "this person"}`}
        onClose={() => setTargetConflict(null)}
        onConfirm={() => {
          const pending = targetConflict;
          setTargetConflict(null);
          if (pending?.face) {
            scrollToFollowup();
            onEnrollTarget(pending.face.index, pending.forceBadQuality, true);
          }
        }}
      />
      {/* Developer metrics are retained for later diagnostics, but hidden from the operator UI. */}
    </Modal.Stack>
  );
}

function AnnotatedImage({ src, faces, imageSize, selectedFaceIndex, onSelectFace }) {
  const width = imageSize.width || 1;
  const height = imageSize.height || 1;
  return (
    <svg className="annotated-face-image" style={{ width, maxWidth:"100%", maxHeight:"100cqh", height:"auto", aspectRatio: width / height }} viewBox={`0 0 ${width} ${height}`} role="img" aria-label={`Input image with ${faceCountLabel(faces.length)}`}>
      <image href={src} width={width} height={height} preserveAspectRatio="xMidYMid meet" />
      {faces.map((face) => {
        const selected = face.index === selectedFaceIndex;
        const color = selected ? "#0a665a" : "#35835c";
        const labelHeight = Math.max(18, height * 0.035);
        const fontSize = Math.max(12, height * 0.022);
        return (
          <g key={face.index} className="face-overlay" data-selected={selected} onClick={() => onSelectFace(face.index)}>
            <rect x={face.box.x} y={face.box.y} width={face.box.width} height={face.box.height} fill="transparent" stroke={color} strokeWidth={selected ? 4 : 2.5} rx="2" vectorEffect="non-scaling-stroke" />
            <rect x={face.box.x} y={Math.max(0, face.box.y - labelHeight)} width={Math.max(labelHeight, fontSize * 1.8)} height={labelHeight} fill={color} rx="2" />
            <text x={face.box.x + 6} y={Math.max(labelHeight * 0.72, face.box.y - labelHeight * 0.25)} fill="white" fontSize={fontSize} fontWeight="700">{face.index}</text>
          </g>
        );
      })}
    </svg>
  );
}

function FaceCrop({ src, face, imageSize, className = "", original = false }) {
  if (!src || !face) return null;
  if (face.box?.crop_path && (!original || !imageSize.width)) return <img className={`face-crop ${className}`} src={mediaUrl(face.box.crop_path)} alt={`Face ${faceNumber(face.index)}`} />;
  const width = imageSize.width || 1;
  const height = imageSize.height || 1;
  const padX = face.box.width * 0.22;
  const padY = face.box.height * 0.18;
  const x = Math.max(0, face.box.x - padX);
  const y = Math.max(0, face.box.y - padY);
  const cropWidth = Math.min(width - x, face.box.width + padX * 2);
  const cropHeight = Math.min(height - y, face.box.height + padY * 2);
  return (
    <svg preserveAspectRatio="xMidYMid slice" className={`face-crop ${className}`} viewBox={`${x} ${y} ${Math.max(1, cropWidth)} ${Math.max(1, cropHeight)}`} role="img" aria-label={`Face ${faceNumber(face.index)}`}>
      <image href={src} width={width} height={height} preserveAspectRatio="none" />
    </svg>
  );
}

function FaceQualityCard({ face, src, imageSize }) {
  const quality = face.quality || {};
  const color = qualityColor(quality.status);
  const status = quality.status === "warn" ? "Fair" : quality.status === "bad" ? "Poor" : "Good";
  const reason = qualityReasonLabel(quality.reasons?.[0]);
  return (
    <Card withBorder p="xs" className="face-quality-card" data-face-index={face.index} data-face-color={color}>
      <Group gap="sm" wrap="nowrap" align="flex-start">
        <FaceCrop src={src} face={face} imageSize={imageSize} className="face-quality-thumb" />
        <Stack gap={4} miw={0} className="face-quality-copy">
          <Text fw={700} size="sm" style={{ color: faceColor(face.index) }}>Face {faceNumber(face.index)}</Text>
          <Group gap={6} wrap="nowrap">
            <ThemeIcon size="sm" radius="xl" color={color}>{quality.status === "bad" ? <IconAlertTriangle size={13} /> : <IconCheck size={13} />}</ThemeIcon>
            <Text size="sm" fw={600}>{status}</Text>
            <Text size="xs" c="dimmed">{Math.round((quality.score || 0) * 100)}</Text>
          </Group>
          {reason && <Badge size="xs" color={color} variant="light" className="quality-reason-badge">{reason}</Badge>}
        </Stack>
      </Group>
      <Group grow gap="xs" mt="xs">
        <QualityMeter label="Quality" value={(quality.score || 0) * 100} color={color} />
        <QualityMeter label="Detection" value={(face.box?.confidence || 0) * 100} color={(face.box?.confidence || 0) > 0.75 ? "green" : "yellow"} />
      </Group>
    </Card>
  );
}

function QualityMeter({ label, value, color }) {
  return (
    <Box>
      <Text size="10px" c="dimmed" mb={4}>{label}</Text>
      <Progress value={value} color={color} size={5} />
    </Box>
  );
}

function useImageSize(src) {
  const [size, setSize] = useState({ width: 1, height: 1 });
  useEffect(() => {
    if (!src) {
      setSize({ width: 1, height: 1 });
      return undefined;
    }
    const image = new window.Image();
    image.onload = () => setSize({ width: image.naturalWidth || 1, height: image.naturalHeight || 1 });
    image.src = src;
    return () => { image.onload = null; };
  }, [src]);
  return size;
}

function faceColor(index) {
  return FACE_COLORS[(Math.max(1, index) - 1) % FACE_COLORS.length];
}

function faceNumber(index) {
  return String(index || 0).padStart(2, "0");
}

function faceCountLabel(count) {
  return `${count} ${count === 1 ? "face" : "faces"} detected`;
}

function qualityReasonLabel(reason) {
  return {
    low_detector_confidence: "Low confidence",
    face_too_small: "Too small",
    face_box_outside_image: "Partly outside",
    invalid_face_crop: "Invalid crop",
    too_blurry: "Too blurry",
    too_dark: "Too dark",
    too_bright: "Too bright",
    missing_landmarks: "Missing landmarks",
  }[reason] || String(reason || "").replaceAll("_", " ");
}
