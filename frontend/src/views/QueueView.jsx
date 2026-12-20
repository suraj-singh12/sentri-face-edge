import { useRankCountry } from "../hooks/useProductProfile.js";
import { ReviewShortcutScope } from "../components/ReviewShortcutScope.jsx";
import { ReviewSuggestion } from "../components/ReviewSuggestion.jsx";
import { PhotoPreparation } from "../components/PhotoPreparation.jsx";
import { ReviewReceipt } from "../components/ReviewReceipt.jsx";
import { ReviewPeoplePicker } from "../components/ReviewPeoplePicker.jsx";
import { ReviewPhoto, facesInPhoto, reviewPhotoPath } from "../components/ReviewPhoto.jsx";
import { ReviewSteps } from "../components/ReviewSteps.jsx";
import { SfNote } from "../components/R4Layout.jsx";
import { Kbd } from "../components/Kbd.jsx";
import { afterMenuReturnsFocus } from "../utils/menuFocus.js";
import { FaceDecisionSummary } from "../components/FaceDecisionSummary.jsx";
import { ReviewFinish } from "../components/ReviewFinish.jsx";
import { ReviewFaces, faceLabel, Portrait } from "../components/ReviewFaces.jsx";
import { fileDateHint } from "../fileDates.js";
import { groupingDetailPlan } from "../groupingDraft.js";
import { useEffect, useId, useMemo, useRef, useState } from "react";

import {
  ActionIcon,
  Badge,
  Box,
  Button,
  Card,
  FileButton,
  Grid,
  Group,
  Image,
  Loader,
  Menu,
  Modal,
  NumberInput,
  Paper,
  Progress,
  ScrollArea,
  Select,
  SimpleGrid,
  Stack,
  Switch,
  Text,
  TextInput,
  ThemeIcon,
  Title,
} from "@mantine/core";
import {
  IconAlertTriangle,
  IconArrowLeft,
  IconArrowRight,
  IconArrowsHorizontal,
  IconCheck,
  IconClock,
  IconDots,
  IconChevronLeft,
  IconChevronRight,
  IconCopy,
  IconExternalLink,
  IconFolderOpen,
  IconPhotoUp,
  IconRefresh,
  IconSearch,
  IconInfoCircle,
  IconMaximize,
  IconMinus,
  IconPlus,
  IconTrash,
  IconUserPlus,
  IconX,
  IconUsers,
} from "@tabler/icons-react";

import { RecognitionFollowupForm } from "../components/RecognitionFollowupForm.jsx";
import { ExistingSightingPanel } from "../components/ExistingSightingPanel.jsx";
import { DraftEventDetails, EncounterDetailsModal } from "../components/EncounterDetailsModal.jsx";
import { ConfirmDialog } from "../components/ConfirmDialog.jsx";
import { useIntentionalFormScroll } from "../hooks/useIntentionalFormScroll.js";
import { EmptyCard, PersonName } from "../components/Shared.jsx";
import { formatEventWhen, formatSystemDate, formatSystemTime, isNewPersonSuggestion, matchDisplay, mediaUrl, plural, qualityColor, recognitionText } from "../utils.js";

const ATTACHMENT_RECOVERY_MESSAGES = {
  scanning: "Preparing the photos for the selected Event.",
  preparation_failed: "The photos could not be prepared. Retry checks them again for the selected Event.",
  retryable: "Photos are still waiting to be reviewed for the selected Event.",
  already_attached: "These photos are already attached to the selected Event. You can dismiss this draft.",
  other_event: "Some of these photos already belong to another Event. There are no new photos to attach.",
  excluded: "The remaining photos were left out of this attachment.",
  unknown: "There are no photos available to retry in this draft. You can cancel it and choose photos again.",
};

export function QueueView({
  active = true,
  people = [],
  queueSessions,
  recentReviews = [],
  onPreview,
  completion = null, onDismissReceipt,
  queueGroups,
  encounterMedia = [],
  encounterReviews = [],
  attachment = null,
  onRetryAttachment,
  onCancelAttachment,
  activeEncounter = null,
  visibleQueueGroups = [],
  queueSessionId,
  queueLoadedSessionId,
  queueLoadFailure = null,
  queueProgress,
  queueSelectedGroup,
  queueSelectedFaces,
  queueAccepted,
  queueFollowup,
  queueFollowupDone,
  queueDecisionPending = null,
  proofOnlyDuplicateCandidates = [],
  queueGallery,
  queueGalleryImage,
  queueReviewStats,
  qualityOnly = true,
  onQualityOnlyChange,
  eventDetails,
  eventDraft,
  onEventChange,
  onEventConfirm,
  onPlanEncounters,
  onMediaExcluded,
  onCompleteIdentities,
  onDecideRelation,
  onReopenIdentities,
  onEditFace,
  onOpenEvent,
  onCompleteEncounter,
  onDiscardEncounter,
  onDiscardPhoto,
  onFiles,
  onFolder,
  onDrop,
  onCancelProcessing,
  onRefresh,
  onSelectSession,
  onDiscardSession,
  onOpenGroup,
  onToggleFace,
  onSelectAllFaces,
  onClearFaces,
  onAcceptExisting,
  onNewPerson,
  onSelectExisting,
  onDiscard,
  onDiscardGroup,
  onSkip,
  onResumeSkipped,
  onRejectSuggestedMatch,
  onViewPeople,
  onLoadPeopleCandidates,
  onFollowupChange,
  onFollowupSubmit,
  onUseProofOnlyDuplicate,
  onCreateAfterProofOnlyCheck,
  onDismissProofOnlyCheck,
  onFollowupClear,
  onGallery,
  onOpenProfile,
  onGalleryImage,
  onGalleryBack,
  onBack,
  grouping,
  onLoadGrouping,
}) {
  const rankCountry = useRankCountry();
  const [photoDiscard, setPhotoDiscard] = useState(null);
  const [discardingPhoto, setDiscardingPhoto] = useState(false);
  const keepsDetectedFace = photoDiscard?.review.faces.some(face => face.source_image !== photoDiscard.photo.media_path);
  const [discardSessionId, setDiscardSessionId] = useState(null);
  const [discardEncounterOpen, setDiscardEncounterOpen] = useState(false);
  const reviewActions = useRef(null);

  function openReviewConfirmation(open) {
    afterMenuReturnsFocus(() => {
      // Fast keyboard selection can leave focus inside the closing menu.
      // Let the dialog remember the persistent button for Cancel and Escape.
      reviewActions.current?.focus({ preventScroll: true });
      open();
    });
  }

  const [groupPendingDiscard, setGroupPendingDiscard] = useState(null);
  const [attachmentToClose, setAttachmentToClose] = useState(null);
  const recoveryState = attachment?.session_id === queueSessionId ? attachment?.recovery_state : null;
  const canRetryAttachment = ["preparation_failed", "retryable"].includes(recoveryState);
  const dismissingAttachment = attachmentToClose?.recovery_state === "already_attached";
  const attachmentPhotoCount = encounterMedia.filter((item) => !item.finalized_encounter && !item.excluded).length;
  const eventMediaIds = new Set(activeEncounter?.media?.map(item => item.media_id));
  const eventDays = encounterMedia.filter(item => eventMediaIds.has(item.media_id)).flatMap(mediaDays);
  const attaching = Boolean(attachment || activeEncounter?.target_observation_id);
  const stepLabels = attaching ? ["Faces", "Relationships", "Finish"] : ["Group photos", "Event details", "Faces", "Relationships", "Finish"];
  const relations = activeEncounter?.phase === "RELATIONS";
  const step = attaching ? 0 : activeEncounter ? (activeEncounter.event_details_complete ? 2 : 1) : 0;
  const [librarySession, setLibrarySession] = useState(null);
  const [editingEvent, setEditingEvent] = useState(null);
  const [eventEditStarted, setEventEditStarted] = useState(false);
  const [groupingEditor, setGroupingEditor] = useState(null);
  const [loadingGrouping, setLoadingGrouping] = useState(false);
  const [groupingError, setGroupingError] = useState("");
  const viewingGrouping = groupingEditor?.sessionId === queueSessionId;
  const groupingEditable = grouping?.editable && encounterReviews.every(review => review.status === "IN_PROGRESS" && review.faces.every(face => face.decision == null));
  const openGrouping = async () => {
    if (loadingGrouping) return;
    setLoadingGrouping(true);
    setGroupingError("");
    try {
      const payload = await onLoadGrouping();
      if (payload?.session_id === queueSessionId) setGroupingEditor({ sessionId: queueSessionId,
        media: payload.media.map(item => ({ ...item, fileHints: encounterMedia.find(photo => photo.media_id === item.media_id)?.fileHints })),
        reviews: payload.reviews, grouping: payload.grouping });
    } catch (failure) { setGroupingError(failure.message); }
    finally { setLoadingGrouping(false); }
  };
  const revisiting = Boolean(editingEvent && editingEvent.review_id === activeEncounter?.review_id && !attaching && activeEncounter.phase === "IDENTITIES");
  const [focusedFaceId, setFocusedFaceId] = useState(null);
  const processing = ["running", "cancelling"].includes(queueProgress?.status);
  const recovering = recoveryState && recoveryState !== "active_review" && !processing;
  // SS25: an empty face queue alone is not "done". Return to the landing only when the server no
  // longer lists the batch as open and nothing remains here: no Event in progress or waiting, no
  // photos awaiting grouping, no legacy groups, no attachment, processing or failure to show.
  const sessionListed = !Array.isArray(queueSessions) || queueSessions.some(session => session.session_id === queueSessionId);
  // A3: nothing is concluded from collections that have not loaded yet. Until this batch's groups
  // and Events arrive the screen says it is opening it; a failed read keeps a Retry here.
  const sessionLoaded = !queueSessionId || queueLoadedSessionId === undefined || queueLoadedSessionId === queueSessionId;
  const loadFailed = queueLoadFailure?.sessionId === queueSessionId ? queueLoadFailure : null;
  const opening = Boolean(queueSessionId) && !sessionLoaded && !loadFailed && !processing && !recovering;
  const legacyGroups = !activeEncounter && !attachment && !encounterMedia.length && !encounterReviews.length
    && (queueGroups || []).some(group => ["pending", "skipped"].includes(group.status) && group.faces?.length);
  const sessionFinished = Boolean(queueSessionId) && sessionLoaded && !sessionListed && !processing && queueProgress?.status !== "failed"
    && !attachment && !recovering && !encounterReviews.some(review => review.status === "IN_PROGRESS")
    && !(encounterMedia.length && !encounterReviews.length)
    && !(queueGroups || []).some(group => ["pending", "skipped"].includes(group.status) && group.faces?.length);
  // A loaded batch with nothing left to group, describe or decide returns to the Review photos
  // landing (its row there keeps Continue and Discard). There is no separate empty queue screen.
  const nothingToReview = Boolean(queueSessionId) && sessionLoaded && !loadFailed && !processing && queueProgress?.status !== "failed"
    && !attachment && !recovering && !activeEncounter && !viewingGrouping && !queueSelectedGroup
    && !(encounterMedia.length && !encounterReviews.length) && !legacyGroups;
  const inLibrary = Boolean(queueSessionId) && librarySession === queueSessionId;
  const showLibrary = !(loadFailed && !inLibrary) && (recovering || processing || sessionFinished || nothingToReview
    || (queueProgress?.status !== "failed" && (!queueSessionId || inLibrary)));
  // SS24: the Event details step shows its form; it no longer waits for a face group to be opened.
  const showEventForm = !attaching && activeEncounter?.phase === "EVENT" && eventDetails?.reviewId !== activeEncounter.review_id
    && (Boolean(queueSelectedGroup) || eventDraft?.reviewId === activeEncounter.review_id);
  const faceReview = activeEncounter?.phase === "IDENTITIES" && !revisiting && !viewingGrouping;
  // Issue #124: a decision for this batch (Skip for now) is still being saved and read back. Its
  // conflicting controls stay disabled; moving between faces and leaving the batch stay available.
  const decisionPending = Boolean(queueDecisionPending && queueDecisionPending.sessionId === queueSessionId);
  // If the batch could not be read back after that decision, the existing recovery state (Try
  // again) stays in front: no face opens over it from an out-of-date list.
  const readBackFailed = decisionPending && Boolean(loadFailed);
  const Stage = faceReview ? ReviewShortcutScope : "div";
  const loadFailedState = loadFailed && <QueueState tone="crit" title="This batch could not be opened" action={<Button onClick={onRefresh}>Try again</Button>}>
    {loadFailed.message} Your photos and decisions are kept.
  </QueueState>;
  const groupFaces = queueSelectedGroup?.faces || [];
  const selectedId = groupFaces.some(face => face.init_face_id === focusedFaceId)
    ? focusedFaceId : groupFaces.find(face => queueSelectedFaces.includes(face.init_face_id))?.init_face_id || groupFaces[0]?.init_face_id || focusedFaceId;
  const openSession = async id => { await onSelectSession(id); setLibrarySession(null); };
  // SS11 / r4 stFaces: the Faces step opens on the next face that needs a decision,
  // beside its photograph, instead of a separate queue of group cards.
  // Issue #122 A7: "next" follows r4 nextFace(), the first undecided face in photo and face order,
  // not the server's group order. A face the operator has just reopened is preferred.
  const pendingGroups = visibleQueueGroups.filter(group => group.status === "pending" && group.faces.length);
  const faceOrder = useMemo(() => {
    if (!activeEncounter) return new Map();
    const paths = [...new Set([...(activeEncounter.media || []).map(item => item.media_path), ...activeEncounter.faces.map(face => face.source_image)])];
    return new Map(paths.flatMap(path => facesInPhoto(activeEncounter, path)).map((face, index) => [face.face_id, index]));
  }, [activeEncounter]);
  const groupRank = group => Math.min(...group.faces.map(face => faceOrder.get(face.init_face_id) ?? Number.MAX_SAFE_INTEGER));
  const pendingFaceIds = new Set(pendingGroups.flatMap(group => group.faces.map(face => face.init_face_id)));
  // r4: selecting a decided or skipped face shows that decision; Next face continues.
  const [viewingFaceId, setViewingFaceId] = useState(null);
  useEffect(() => {
    setViewingFaceId(null);
    setPhotoDiscard(null);
  }, [activeEncounter?.review_id, activeEncounter?.phase]);
  const viewingFace = faceReview && viewingFaceId && !pendingFaceIds.has(viewingFaceId)
    ? activeEncounter.faces.find(face => face.face_id === viewingFaceId) || null : null;
  // While a decision is settling the face list may be out of date, so the next face opens after it.
  const nextPendingGroup = faceReview && !queueSelectedGroup && !queueFollowup && !viewingFace && !decisionPending
    ? pendingGroups.find(group => focusedFaceId && group.faces.some(face => face.init_face_id === focusedFaceId))
      || [...pendingGroups].sort((left, right) => groupRank(left) - groupRank(right))[0] || null
    : null;
  useEffect(() => {
    if (active && nextPendingGroup) onOpenGroup(nextPendingGroup, focusedFaceId && nextPendingGroup.faces.some(face => face.init_face_id === focusedFaceId) ? focusedFaceId : undefined);
  }, [active, nextPendingGroup?.group_id, nextPendingGroup?.session_id]);
  const reopen = async faceId => { await onReopenIdentities(); setFocusedFaceId(faceId || null); };
  const inspect = face => {
    if (queueFollowup) return;
    setFocusedFaceId(face.face_id);
    const group = pendingGroups.find(g => g.faces.some(f => f.init_face_id === face.face_id));
    if (group) { setViewingFaceId(null); onOpenGroup(group, face.face_id); return; }
    setViewingFaceId(face.face_id);
    if (queueSelectedGroup) onBack();
  };
  const pendingFaceCount = pendingGroups.reduce((total, group) => total + group.faces.length, 0);
  const skippedFaceCount = visibleQueueGroups.filter(group => group.status === "skipped" && group.faces.length).reduce((total, group) => total + group.faces.length, 0);
  const recoveryPanel = recovering && (
            <div className="attach-recovery" role="status">
              <Title order={3} size="h4">Attach Media draft</Title>
              {attachment.event_occasion && <Text fw={600} size="sm">{[attachment.event_occasion, attachment.date, attachment.place_seen].filter(Boolean).join(" · ")}</Text>}
              <Text size="sm" mt="xs">{ATTACHMENT_RECOVERY_MESSAGES[recoveryState]}</Text>
              {recoveryState !== "scanning" && <Group mt="md">
                {canRetryAttachment && <Button onClick={onRetryAttachment}>Retry Attach Media</Button>}
                <Button variant="default" onClick={() => setAttachmentToClose(attachment)}>
                  {recoveryState === "already_attached" ? "Dismiss draft" : "Cancel Attach Media"}
                </Button>
              </Group>}
            </div>
  );
  if (completion && !completion.attached) return <ReviewReceipt completion={completion} people={people} onOpen={onOpenEvent} onOpenProfile={onOpenProfile}
    onContinue={onDismissReceipt} continueLabel={activeEncounter ? "Continue to next Event" : "Back to Review photos"} />;
  return (
    <Modal.Stack>
      <Modal opened={active && processing} title="Preparing photos" size={560} centered
        classNames={{ overlay: "review-sheet-overlay", content: "review-sheet" }}
        onClose={() => {}} withCloseButton={false} closeOnClickOutside={false} closeOnEscape={false}>
        <Stack gap="md"><Text size="sm">Finding faces and grouping people who appear more than once.</Text>
          <PhotoPreparation progress={queueProgress} onCancel={onCancelProcessing} />
        </Stack>
      </Modal>
      <Modal opened={active && proofOnlyDuplicateCandidates.length > 0} stackId="proof-only-check" onClose={onDismissProofOnlyCheck}
        title="Possible existing profile" centered closeOnClickOutside={false} closeButtonProps={{ "aria-label": "Back to person details" }}>
        <Stack gap="md">
          <Text size="sm">A proof-only face may match an existing Person. It was not used in normal recognition.</Text>
          {proofOnlyDuplicateCandidates.map((candidate) => (
            <Card key={candidate.person_id} withBorder radius="md">
              <Group wrap="nowrap" align="center">
                {candidate.representative_image
                  ? <Image src={mediaUrl(candidate.representative_image)} alt={candidate.name} w={64} h={64} radius="sm" fit="cover" />
                  : <ThemeIcon size={64} variant="light" color="gray"><IconUsers size={30} /></ThemeIcon>}
                <Box style={{ flex: 1 }}><Group justify="space-between"><Text fw={700}>{candidate.name}</Text>{candidate.draft_created && <Badge>Drafted</Badge>}</Group><Text size="xs" c="dimmed">{rankCountry && `${candidate.metadata?.rank || "No role"} · ${candidate.metadata?.country || "Country unknown"} · `}Proof-only face</Text></Box>
                <Button size="xs" variant="light" onClick={() => onUseProofOnlyDuplicate(candidate)}>Use Existing Person</Button>
              </Group>
            </Card>
          ))}
          <Button variant="default" onClick={onCreateAfterProofOnlyCheck}>Create new Person anyway</Button>
        </Stack>
      </Modal>
      <section className={showLibrary ? "batch-library" : "batch-workspace"}>
        {!showLibrary && <div className="batch-nav">
          <Button size="compact-sm" variant="subtle" leftSection={<IconArrowLeft size={15} />}
            disabled={processing || Boolean(queueFollowup) || revisiting} onClick={() => { setGroupingEditor(null); setLibrarySession(queueSessionId); }}>Batches</Button>
          {!attaching && faceReview && <Button size="compact-sm" variant="default" disabled={Boolean(queueFollowup) || decisionPending}
            onClick={() => { setEventEditStarted(false); setEditingEvent(activeEncounter); }}>Event details</Button>}
          {!attaching && encounterReviews.length > 0 && !viewingGrouping && <Button size="compact-sm" variant="default" loading={loadingGrouping} disabled={Boolean(queueFollowup) || decisionPending || (revisiting && eventEditStarted)}
            title={revisiting && eventEditStarted ? "Confirm or cancel your Event details edit first" : undefined}
            onClick={openGrouping}>
            {groupingEditable ? "Back to grouping" : "View grouping"}</Button>}
          {groupingError && <Text size="sm" c="red" role="alert">{groupingError}</Text>}
          {activeEncounter && !viewingGrouping && <span>Event {activeEncounter.sequence_number + 1} of {encounterReviews.length}</span>}
          {/* Issue #122 review: r4 review header "More actions". Discard Event and Cancel attachment stay
              reachable during Event details and Faces; both keep their existing confirmations. */}
          {activeEncounter && !viewingGrouping && activeEncounter.phase !== "RELATIONS" && <Menu position="bottom-end" returnFocus>
            <Menu.Target><ActionIcon ref={reviewActions} variant="subtle" color="gray" size="sm" aria-label="More review actions" title="More" disabled={Boolean(queueFollowup) || processing || decisionPending}><IconDots size={15} /></ActionIcon></Menu.Target>
            <Menu.Dropdown>
              {faceReview && !attaching && activeEncounter.media?.length > 1 &&
                <Menu.Item color="red" leftSection={<IconTrash size={14} />} onClick={() => {
                  const path = reviewPhotoPath(activeEncounter, selectedId);
                  const photo = activeEncounter.media.find(item => item.media_path === path);
                  openReviewConfirmation(() => setPhotoDiscard({ review: activeEncounter, photo: photo || activeEncounter.media[0] }));
                }}>Discard photo…</Menu.Item>}
              <Menu.Item color="red" leftSection={<IconTrash size={14} />} onClick={() => openReviewConfirmation(() => attaching ? setAttachmentToClose(attachment) : setDiscardEncounterOpen(true))}>
                {attaching ? "Cancel attachment…" : "Discard Event…"}
              </Menu.Item>
            </Menu.Dropdown>
          </Menu>}
        </div>}
        {!showLibrary && queueSessionId && !opening && !loadFailed && (!relations || viewingGrouping) && <ReviewSteps labels={stepLabels} current={viewingGrouping ? 0 : revisiting ? 1 : step} />}
        {showLibrary && <>
          <div className="batch-intro"><h2>Review photos</h2><p>Group photos by Event, then review who was there. You can return to an unfinished batch at any time.</p></div>
            <QueueInputPanel
              sessions={queueSessions} recoveryPanel={recoveryPanel}
              qualityOnly={qualityOnly} onQualityOnlyChange={onQualityOnlyChange}
              recentReviews={recentReviews}
              onPreview={onPreview}
              people={people}
              onOpenEvent={onOpenEvent}
              sessionId={queueSessionId}
              onFiles={onFiles}
              onFolder={onFolder}
              onDrop={onDrop}
              onRefresh={onRefresh}
              onSelectSession={openSession}
              onDiscardSession={setDiscardSessionId}
            />
        </>}
        {!showLibrary && <Stage className={"batch-stage" + (faceReview ? " review-finish-work" : "")}>
          {faceReview && <ReviewPhoto review={activeEncounter} people={people} annotations
            selectedId={selectedId}
            disabled={Boolean(queueFollowup) || readBackFailed} onFace={inspect} />}
          <div className={faceReview ? "batch-inspector" : "batch-stage-content"}>
          {viewingGrouping ? <EncounterGrouping key={`regroup-${queueSessionId}`} media={groupingEditor.media}
            initialReviews={groupingEditor.reviews} grouping={groupingEditor.grouping} onConfirm={async (...args) => {
              await onPlanEncounters(...args); setGroupingEditor(null); setEditingEvent(null);
            }} onCancel={() => setGroupingEditor(null)} onReload={async () => { await onRefresh(); setGroupingEditor(null); }} /> :
          !attachment && encounterMedia.length > 0 && encounterReviews.length === 0 && !["running", "cancelling"].includes(queueProgress?.status) ? (
            <EncounterGrouping key={queueSessionId} media={encounterMedia} onConfirm={onPlanEncounters} onExclude={onMediaExcluded} />
          ) : activeEncounter?.phase === "RELATIONS" ? (
            <ReviewFinish key={activeEncounter.review_id} review={activeEncounter} people={people} steps={stepLabels} onBack={reopen} onDecide={onDecideRelation} onComplete={onCompleteEncounter} onDiscard={() => attaching ? setAttachmentToClose(attachment) : setDiscardEncounterOpen(true)} />
          ) : showEventForm || revisiting ? (
            <div className="batch-event-editor">
              <h2>Describe the Event</h2>
              <p>Confirm when and where these photos were taken.</p>
              <div className="batch-event-card"><span>Event {activeEncounter.sequence_number + 1} · {photoCountLabel(activeEncounter.media.length)}</span><div className="batch-event-photos">{activeEncounter.media.map(item => <img key={item.media_id} src={mediaUrl(item.media_path)} alt="Event photograph" />)}</div>
              {revisiting ? <DraftEventDetails snapshot={editingEvent} heading="" dateHint={fileDateHint(eventDays)} people={people}
                onConfirm={onEventConfirm} onEdit={() => setEventEditStarted(true)} onClose={() => setEditingEvent(null)} /> :
                <EncounterDetailsModal inline heading="" opened values={eventDraft} dateHint={fileDateHint(eventDays)} people={people} onChange={onEventChange} onConfirm={onEventConfirm}
                  onClose={queueSelectedGroup ? onBack : undefined} />}</div>
            </div>
          ) : readBackFailed ? (
            loadFailedState
          ) : queueSelectedGroup ? (
            <QueueGroupReview key={faceReview ? JSON.stringify([queueSelectedGroup.group_id, selectedId]) : queueSelectedGroup.group_id}
              active={active}
              review={faceReview ? activeEncounter : null} focusedId={selectedId}
              people={people}
              group={queueSelectedGroup}
              selectedFaces={queueSelectedFaces}
              accepted={queueAccepted}
              decisionPending={decisionPending}
              skipping={decisionPending && queueDecisionPending.kind === "skip" && queueDecisionPending.groupId === queueSelectedGroup.group_id}
              followup={queueFollowup}
              followupDone={queueFollowupDone}
              gallery={queueGallery}
              galleryImage={queueGalleryImage}
              groups={visibleQueueGroups.filter((group) => group.status === "pending" && group.faces.length)}
              onOpenGroup={onOpenGroup}
              onToggleFace={onToggleFace}
              onSelectAllFaces={onSelectAllFaces}
              onClearFaces={onClearFaces}
              onAcceptExisting={onAcceptExisting}
              onNewPerson={onNewPerson}
              onSelectExisting={onSelectExisting}
              onDiscard={onDiscard}
              onDiscardGroup={() => setGroupPendingDiscard(queueSelectedGroup)}
              eventDetailsIncomplete={Boolean(activeEncounter && !activeEncounter.event_details_complete)}
              onSkip={onSkip}
              onRejectSuggestedMatch={onRejectSuggestedMatch}
              onFollowupChange={onFollowupChange}
              onFollowupSubmit={onFollowupSubmit}
              onFollowupClear={onFollowupClear}
              onOpenProfile={onOpenProfile}
              onGallery={onGallery}
              onGalleryImage={onGalleryImage}
              onGalleryBack={onGalleryBack}
              onLoadPeopleCandidates={onLoadPeopleCandidates}
              onBack={onBack}
              targetDetails={activeEncounter?.target_observation_id ? activeEncounter.event_details : null}
            />
          ) : opening ? (
            <QueueState loading title="Opening this batch…">Reading its photos and Events on this computer.</QueueState>
          ) : loadFailed ? (
            loadFailedState
          ) : queueProgress?.status === "failed" ? (
            <QueueState tone="crit" title="Processing stopped" action={<Button variant="default" onClick={onCancelProcessing}>Dismiss</Button>}>
              {queueProgress.error || "The folder could not be processed. Select it again to retry."}
            </QueueState>
          ) : activeEncounter?.phase === "EVENT" ? (
            <QueueState loading title="Opening Event details…" />
          ) : viewingFace ? (
            <DecidedFace review={activeEncounter} face={viewingFace} people={people} pendingCount={pendingFaceCount} decisionPending={decisionPending}
              onEditFace={onEditFace} onNext={() => setViewingFaceId(null)} onAll={() => { setViewingFaceId(null); setFocusedFaceId(null); }}
              onDecideNow={async () => { await onResumeSkipped(); setViewingFaceId(null); }} />
          ) : activeEncounter ? (
            <ReviewDecisions review={activeEncounter} people={people} attaching={attaching}
              pendingCount={pendingFaceCount} decisionPending={decisionPending}
              skippedCount={skippedFaceCount}
              onEditFace={onEditFace} onResumeSkipped={onResumeSkipped} onComplete={onCompleteIdentities}
              onDiscard={() => attaching ? setAttachmentToClose(attachment) : setDiscardEncounterOpen(true)} />
          ) : (
            // Batches saved before Event review: their face groups are reviewed from this list.
            <QueueGroupList
              groups={queueGroups}
              progress={queueProgress}
              sessionId={queueSessionId}
              stats={queueReviewStats}
              onCancelProcessing={onCancelProcessing}
              onOpen={group => { setFocusedFaceId(null); onOpenGroup(group); }}
              onDiscardGroup={setGroupPendingDiscard}
              onResumeSkipped={onResumeSkipped}
              onViewPeople={onViewPeople}
              decisionPending={decisionPending}
            />
          )}
          </div>
        </Stage>}
      </section>
      {photoDiscard && <ConfirmDialog
        opened={active && photoDiscard.review.review_id === activeEncounter?.review_id && faceReview}
        title="Discard this photo?"
        message="This removes the photo, its face decisions and draft sighting notes from the Event. Review affected Relations again. You can reimport the photo. Saved people and the original file stay."
        actionLabel="Discard photo"
        confirmDisabled={decisionPending || !keepsDetectedFace}
        onClose={() => setPhotoDiscard(null)}
        onConfirm={async () => {
          setDiscardingPhoto(true);
          try {
            await onDiscardPhoto(photoDiscard.review, photoDiscard.photo.media_id);
          } finally {
            setDiscardingPhoto(false);
          }
          setViewingFaceId(null);
          setPhotoDiscard(null);
        }}
      >
        <Select label="Event photo" disabled={discardingPhoto} comboboxProps={{ withinPortal: false }} allowDeselect={false} value={photoDiscard.photo.media_id}
          data={photoDiscard.review.media.map((item, index) => ({ value: item.media_id, label: `Photo ${index + 1}` }))}
          onChange={id => setPhotoDiscard({ ...photoDiscard, photo: photoDiscard.review.media.find(item => item.media_id === id) })} />
        <Image key={photoDiscard.photo.media_id} src={mediaUrl(photoDiscard.photo.media_path)} alt="Photo to discard" h={180} fit="contain" />
        {!keepsDetectedFace &&
          <Text size="sm">Keep a photo with a detected face or discard the Event draft.</Text>}
      </ConfirmDialog>}
      <ConfirmDialog
        opened={active && Boolean(discardSessionId)}
        title="Discard this session?"
        message="All pending photos in this session are removed. Saved people stay."
        actionLabel="Discard session"
        onClose={() => setDiscardSessionId(null)}
        onConfirm={async () => {
          await onDiscardSession(discardSessionId);
          setDiscardSessionId(null);
        }}
      />
      <ConfirmDialog
        opened={active && Boolean(groupPendingDiscard)}
        title="Discard this group?"
        message={activeEncounter ? "Only the faces in this group are excluded. The photos stay in the Event." : (groupPendingDiscard?.faces?.length || 0) === 1
          ? "The 1 pending face in this group is removed. Saved people stay."
          : `The ${groupPendingDiscard?.faces?.length || 0} pending faces in this group are removed. Saved people stay.`}
        actionLabel="Discard group"
        onClose={() => setGroupPendingDiscard(null)}
        onConfirm={async () => {
          await onDiscardGroup(groupPendingDiscard);
          setGroupPendingDiscard(null);
        }}
      />
      <ConfirmDialog
        opened={active && discardEncounterOpen}
        title="Discard this Event draft?"
        message="Pending review decisions for this Event are removed. Uploaded photos and saved people stay on this device."
        actionLabel="Discard Event"
        onClose={() => setDiscardEncounterOpen(false)}
        onConfirm={async () => {
          await onDiscardEncounter();
          setDiscardEncounterOpen(false);
        }}
      />
      <ConfirmDialog
        opened={active && Boolean(attachmentToClose)}
        title={dismissingAttachment ? "Dismiss this attachment draft?" : attachmentPhotoCount ? `Cancel attaching ${photoCountLabel(attachmentPhotoCount)}?` : "Cancel attaching these photos?"}
        message={dismissingAttachment ? "The photos stay on the Event. Only this draft is removed." : attachmentPhotoCount
          ? `${attachmentPhotoCount === 1 ? "This photo won't" : `These ${attachmentPhotoCount} photos won't`} be added. The Event stays as it is.`
          : "These photos won't be added. The Event stays as it is."}
        cancelLabel="Keep draft"
        actionLabel={dismissingAttachment ? "Dismiss draft" : "Cancel attachment"}
        onClose={() => setAttachmentToClose(null)}
        onConfirm={async () => {
          await onCancelAttachment(attachmentToClose);
          setAttachmentToClose(null);
        }}
      />
    </Modal.Stack>
  );
}

function groupingFolder(item) {
  if (typeof item?.source_folder === "string") return item.source_folder;
  const parts = String(item?.media_path || "").replaceAll("\\", "/").split("/").filter(Boolean);
  const batchIndex = parts.lastIndexOf("batches");
  return batchIndex < 0 ? "" : parts.slice(batchIndex + 2, -1).join("/");
}

function mediaDays(item) {
  return item.fileHints?.length ? item.fileHints.map(hint => hint.day) : [null];
}

function EncounterGrouping({ media, onConfirm, onExclude, initialReviews = [], grouping, onCancel, onReload }) {
  const regrouping = initialReviews.length > 0;
  const readOnly = regrouping && !grouping?.editable;
  const [mode, setMode] = useState(initialReviews.length > 1 ? "multiple" : "one");
  const [assignment, setAssignment] = useState(() => Object.fromEntries(initialReviews.flatMap((review, index) => review.media.map(item => [item.media_id, index + 1]))));
  const [count, setCount] = useState(Math.max(2, initialReviews.length));
  const [exclusions, setExclusions] = useState({});
  const [detailChoices, setDetailChoices] = useState({});
  const [error, setError] = useState("");
  const request = useRef(null);
  const [busy, setBusy] = useState(false);
  const [inspectPhoto, setInspectPhoto] = useState(null);
  const togglePhoto = async (item, excluded) => {
    if (regrouping) { setExclusions(current => ({ ...current, [item.media_id]: excluded })); return; }
    setBusy(true);
    try { await onExclude(item.media_id, excluded); }
    finally { setBusy(false); }
  };
  const ordered = media.map(item => ({ ...item, excluded: exclusions[item.media_id] ?? item.excluded }))
    .sort((left, right) => String(left.media_path).localeCompare(String(right.media_path)));
  const usable = ordered.filter((item) => !item.excluded && !item.finalized_encounter);
  const fileDays = usable.flatMap(mediaDays);
  const faceMediaCount = usable.filter((item) => item.face_count === undefined || item.face_count > 0).length;
  const maxCount = Math.max(1, faceMediaCount);
  const encounterCount = Math.min(count, maxCount);
  const folders = [...new Set(usable.map((item) => groupingFolder(item)))];
  const canSuggest = folders.length > 1 && !folders.includes("") && folders.every((folder) =>
    usable.some((item) => groupingFolder(item) === folder && (item.face_count === undefined || item.face_count > 0)));
  const assigned = usable.map((item, index) => ({
    item,
    number: mode === "one" ? 1 : Math.min(encounterCount, Number(assignment[item.media_id] || (index % encounterCount) + 1)),
  }));
  const buckets = Array.from({ length: mode === "one" ? 1 : encounterCount }, (_, index) =>
    assigned.filter(({ number }) => number === index + 1).map(({ item }) => item));
  const validBuckets = buckets.every((bucket) => bucket.length && bucket.some((item) => item.face_count === undefined || item.face_count > 0));
  const details = groupingDetailPlan(buckets, initialReviews, detailChoices);
  const sources = details.map(item => item.source).filter(source => source && source !== "new");
  const validSources = details.every(item => item.source) && sources.length === new Set(sources).size;
  const removedDetails = initialReviews.filter(review => Object.keys(review.event_details || {}).length && !sources.includes(review.review_id));
  const confirm = async () => {
    if (busy || readOnly) return;
    setBusy(true);
    setError("");
    const groups = buckets.map(bucket => bucket.map(item => item.media_id));
    const values = regrouping ? { expected_grouping_revision: grouping.revision, detail_sources: details.map(item => item.source === "new" ? null : item.source) } : {};
    const key = JSON.stringify([groups, values]);
    if (request.current?.key !== key) request.current = { key, id: crypto.randomUUID() };
    try { await onConfirm(groups, regrouping ? { ...values, operation_id: request.current.id } : {}); }
    catch (failure) { setError(failure.message); }
    finally { setBusy(false); }
  };
  return <Stack gap="sm" className="batch-grouping">
    <Box><Title order={2} size="h3">{readOnly ? "View grouping" : "Group photos by Event"}</Title><Text size="sm" c="dimmed">{readOnly ? grouping.reason : "Confirm which photos belong to each real-world occurrence before reviewing people."}</Text></Box>
    {!readOnly && <div className="grouping-controls">
      <div className="sf-seg grouping-modes" role="group" aria-label="Event grouping">
        <button type="button" aria-pressed={mode === "one"} disabled={busy} onClick={() => setMode("one")}>One Event</button>
        <button type="button" aria-pressed={mode === "multiple"} disabled={busy || maxCount < 2}
          title={maxCount < 2 ? "At least two photos with detected faces are needed" : undefined} onClick={() => setMode("multiple")}>Multiple Events</button>
      </div>
      {mode === "multiple" && <label className="grouping-count-field">
        <span>How many</span>
        <NumberInput label="How many?" labelProps={{ className: "sr-only" }} className="grouping-count" size="xs" w={72} disabled={busy} aria-label="Number of Events" min={2} max={maxCount} clampBehavior="strict" allowDecimal={false} allowNegative={false} value={encounterCount} onChange={(value) => setCount(Number(value) || 2)} />
      </label>}
      <span className="sf-grow" />
      <Button size="xs" variant="default" leftSection={<IconFolderOpen size={13} />} disabled={busy || !canSuggest}
        title={canSuggest ? "Suggest Events from the uploaded folder structure" : "No distinct uploaded subfolders with detected faces are available for this batch"} onClick={() => {
          const folderNumbers = new Map(folders.map((folder, index) => [folder, index + 1]));
          setCount(folders.length);
          setAssignment(Object.fromEntries(usable.map((item) => [item.media_id, folderNumbers.get(groupingFolder(item))])));
          setMode("multiple");
        }}>{canSuggest ? `Suggest from ${folders.length} subfolders` : "Suggest from subfolders"}</Button>
    </div>}
    {!readOnly && !canSuggest && <Text size="xs" c="dimmed">Suggestions need distinct uploaded subfolders. You can group these photos manually.</Text>}
    {!readOnly && usable.length > 0 && (new Set(fileDays).size > 1 || fileDays.every(day => !day)) &&
      <Text size="sm" c="dimmed">{fileDateHint(fileDays)}</Text>}
    {!readOnly && ordered.some((item) => item.finalized_encounter) && <Text size="sm" c="red">Photos already in a finalized Event are automatically excluded. The other photos can continue.</Text>}
    {!readOnly && usable.length === 0 && <Text size="sm" c="orange">No usable photos remain for a new Event.</Text>}
    {!readOnly && usable.length > 0 && <div className="grouping-totals">{mode === "multiple"
      ? buckets.map((bucket, index) => <span key={index} data-bad={!bucket.some(item => item.face_count > 0) || undefined}><strong>Event {index + 1}</strong> <span className="sf-cap">{photoCountLabel(bucket.length)}</span></span>)
      : <span><strong>One Event</strong> <span className="sf-cap">{photoCountLabel(usable.length)}</span></span>}</div>}
    <div className="batch-allocation-list">
      {ordered.map((item, index) => {
        const name = item.fileHints?.[0]?.name || `Photo ${index + 1}`;
        return <div key={item.media_id} className="batch-allocation" data-conflict={Boolean(item.finalized_encounter)} data-removed={item.excluded || Boolean(item.finalized_encounter)}>
          <button type="button" className="batch-allocation-photo" aria-label={`Inspect ${name}`} onClick={() => setInspectPhoto({ item, name })}>
            <img src={mediaUrl(item.media_path)} alt="" />
          </button>
          <div className="batch-allocation-description"><strong>{name}</strong>
            <span>{[groupingFolder(item), fileDateHint(mediaDays(item)), item.face_count ? `${item.face_count} face${item.face_count === 1 ? "" : "s"}` : "No face found"].filter(Boolean).join(" · ")}</span>
            {item.finalized_encounter && <span>In finalized Event {item.finalized_encounter.occasion || item.finalized_encounter.observation_id} · {formatEventWhen(item.finalized_encounter.event_time || { date: item.finalized_encounter.observed_at })}</span>}
          </div>
          {readOnly ? <span>{assignment[item.media_id] ? `Event ${assignment[item.media_id]}` : "Left out"}</span> : item.finalized_encounter ? <span>Already finalized — excluded</span> : item.excluded
            ? <Button size="compact-sm" variant="default" disabled={busy} onClick={() => togglePhoto(item, false)}>Restore photo</Button>
            : <>
              {mode === "multiple" && <Select disabled={busy} aria-label={`Event for ${name}`} allowDeselect={false}
                value={String(assigned.find(entry => entry.item === item).number)}
                onChange={value => setAssignment(current => ({ ...current, [item.media_id]: Number(value) }))}
                data={buckets.map((_, i) => ({ value: String(i + 1), label: `Event ${i + 1}` }))} />}
              <Button size="compact-sm" variant="subtle" color="gray" disabled={busy} title="Leave this photo out of this Event. The photo file is not deleted." aria-label={`Leave photo ${index + 1} out of this Event`} onClick={() => togglePhoto(item, true)}>Leave out</Button>
            </>}
        </div>;
      })}
    </div>
    {regrouping && !readOnly && details.some(item => !item.exact) && <Stack gap="sm" className="grouping-details">
      <Text fw={600}>Confirm Event details after regrouping</Text>
      <Text size="sm" c="dimmed">Changed Events will return to Event details. Choose which entered details to retain. Each draft can supply details to one Event.</Text>
      {details.filter(item => !item.exact).map(item => {
        const index = details.indexOf(item);
        return <Select disabled={busy} key={item.key || index} label={`Event ${index + 1} details`} placeholder="Choose the details to retain" allowDeselect={false}
          value={item.source || null} onChange={value => setDetailChoices(current => ({ ...current, [item.key]: value }))}
          data={[...item.candidates.map(review => ({ value: review.review_id, label: `From Event ${review.sequence_number + 1}${review.event_details?.event_occasion ? ` · ${review.event_details.event_occasion}` : ""}` })), { value: "new", label: "Enter new Event details" }]} />;
      })}
      {!validSources && <Text size="sm" c="red">Choose a distinct detail source for each Event.</Text>}
      {removedDetails.map(review => <div key={review.review_id}><Text size="sm" c="orange">The entered details from Event {review.sequence_number + 1} will be removed when you confirm this grouping.</Text>
        <details><summary>Review entered details</summary><dl>{Object.entries(review.event_details).map(([key, value]) => <div key={key}><dt>{key.replaceAll("_", " ")}</dt><dd>{Array.isArray(value) ? value.join(", ") : String(value)}</dd></div>)}</dl></details></div>)}
    </Stack>}
    <Modal opened={Boolean(inspectPhoto)} onClose={() => setInspectPhoto(null)} title={inspectPhoto?.name} size="lg" centered>
      {inspectPhoto && <Image src={mediaUrl(inspectPhoto.item.media_path)} alt={inspectPhoto.name} fit="contain" mah="65dvh" />}
    </Modal>
    {!readOnly && !validBuckets && usable.length > 0 && <Text size="sm" c="red">Each Event needs a photo with a detected face. Adjust the allocations or Event count.</Text>}
    {error && <Text role="alert" size="sm" c="red">{error}</Text>}
    <Group justify="flex-end" className="batch-grouping-footer"><Text size="xs" c="dimmed">{readOnly ? `${ordered.length} photographs` : `${usable.length} of ${ordered.length} photos will be reviewed`}</Text>
      {onCancel && <Button variant="default" disabled={busy} onClick={onCancel}>{readOnly ? "Back to review" : "Cancel"}</Button>}
      {error && onReload && <Button variant="default" disabled={busy} onClick={onReload}>Reload grouping</Button>}
      {!readOnly && <Button onClick={confirm} loading={busy} disabled={!usable.length || !validBuckets || (regrouping && !validSources) || (mode === "multiple" && encounterCount < 2)}>Confirm Event grouping</Button>}</Group>
  </Stack>;
}


function QueueInputPanel({ sessions, sessionId, recoveryPanel, qualityOnly, onQualityOnlyChange, recentReviews, onPreview, people, onOpenEvent, onFiles, onFolder, onDrop, onRefresh, onSelectSession, onDiscardSession }) {
  const [preview, setPreview] = useState(null);
  const qualityId = useId();
  const previewFaces = preview?.preview_faces ?? preview?.reviews?.flatMap(review => review.faces.map(face => ({
    ...face, source_image: face.source_image || (review.media.length === 1 ? review.media[0].media_path : null),
  }))) ?? [];
  const previewRequest = useRef(0);
  const previewSession = async (session) => {
    const request = ++previewRequest.current;
    setPreview({ session, loading: true });
    try {
      const result = await onPreview(session.session_id);
      if (request === previewRequest.current) setPreview({ session, ...result });
    } catch (error) {
      if (request === previewRequest.current) setPreview({ session, error: error.message });
    }
  };
  const supportsFolder = typeof HTMLInputElement !== "undefined" && "webkitdirectory" in HTMLInputElement.prototype;
  const [uploadInputVersion, setUploadInputVersion] = useState(0);
  const chooseFiles = (handler) => (selection) => {
    const files = Array.from(selection || []);
    // Remount the native file input after every choice so selecting the same
    // image or folder again always emits a change event.
    setUploadInputVersion((current) => current + 1);
    if (files.length) handler(files);
  };
  return (
    <Stack className="queue-sidebar">
      <Modal opened={Boolean(preview)} onClose={() => { ++previewRequest.current; setPreview(null); }} title="Batch preview" classNames={{ overlay: "review-sheet-overlay", content: "review-sheet" }} size="min(54rem, 94vw)" centered>
        {preview?.loading && <Text>Loading photos…</Text>}
        {preview?.error && <Text role="alert">{preview.error}</Text>}
        {preview?.media && <Text size="sm" c="dimmed">Preview only · {photoCountLabel(preview.media.length)} · {previewFaces.length} faces</Text>}
        {preview?.reviews?.map(review => <Text key={review.review_id}>Event {review.sequence_number + 1} · {review.event_details.event_occasion || "Awaiting details"} · {review.identity_resolved} of {review.identity_total} faces decided</Text>)}
        <div className="batch-preview">{preview?.media?.map((item, i) => <div className="batch-preview-row" key={item.media_id}>
          <Image src={mediaUrl(item.media_path)} fit="contain" alt="Queued photograph" />
          <div><Text fw={600}>Photo {i + 1}</Text><Text size="sm">{item.face_count} detected · {item.finalized_encounter ? "Already finalized" : item.excluded ? "Removed" : "Selected"}</Text>
          <div className="review-chips">{previewFaces
            .filter(f => f.source_image === item.media_path).map(face => <span className="review-chip" key={face.face_id}>
              <Portrait path={face.crop_path} />{faceLabel(face, people)}
            </span>)}</div>
        </div></div>)}</div>
        {previewFaces.some(face => !face.source_image) && <div><Text size="sm">Photograph unavailable</Text>
          <div className="review-chips">{previewFaces.filter(face => !face.source_image).map(face =>
            <span className="review-chip" key={face.face_id}>{faceLabel(face, people)}</span>)}</div></div>}
        {preview && !preview.loading && !preview.error && <Group mt="md" justify="flex-end"><Button variant="default" onClick={() => setPreview(null)}>Close</Button><Button onClick={() => { setPreview(null); onSelectSession(preview.session.session_id); }}>Open review</Button></Group>}
      </Modal>
      <section aria-label="Unfinished batches" className="batch-unfinished" onDrop={onDrop} onDragOver={event => event.preventDefault()}>
        <div className="batch-section-heading"><h3>Unfinished batches</h3>
          {sessions?.length > 0 && <Button variant="subtle" size="compact-xs" leftSection={<IconRefresh size={14} />} onClick={onRefresh}>Refresh batches</Button>}
        </div>
        <div className={sessions?.length ? "batch-upload-actions" : "batch-empty-upload"}>
          {!sessions?.length && <><IconFolderOpen size={28} /><h3>Drop photos or a folder here</h3><p>Review several photos at once, including photos in subfolders.</p></>}
          <Group justify="center" gap="xs">
              <FileButton key={`images-${uploadInputVersion}`} onChange={chooseFiles(onFiles)} accept="image/*" multiple>
                {(props) => <Button {...props} size="sm" leftSection={<IconPhotoUp size={15} />}>Choose photos…</Button>}
              </FileButton>
              {supportsFolder ? <FileButton
                key={`folder-${uploadInputVersion}`}
                onChange={chooseFiles(onFolder)}
                multiple
                inputProps={{ webkitdirectory: "webkitdirectory" }}
              >
                {(props) => <Button {...props} size="sm" variant="default" leftSection={<IconFolderOpen size={15} />}>Choose a folder…</Button>}
              </FileButton> : <Text size="sm">Folder selection is unavailable here. Use Choose photos instead.</Text>}
          </Group>
          {!sessions?.length && <p>Nothing waiting. Unfinished batches appear here so you can pick up where you left off.</p>}
        </div>
      {sessions?.length > 0 && (
        <div className="sf-rows queue-session-card">
          {(sessions || []).map(session => {
            const title = session.target_observation_id ? "Adding photos to an Event" : session.photo_count ? photoCountLabel(session.photo_count) : "Photo batch";
            return <div className="sf-r batch-library-row" key={session.session_id}>
            <div className="batch-covers" aria-hidden="true">{session.cover_photos?.slice(0, 3).map(path => <img key={path} alt="" src={mediaUrl(path)} />)}</div>
            <div className="batch-library-copy">
              <div className="batch-library-title">{title}</div>
              <div className="sf-cap batch-library-meta">
                <span>{session.decided_faces || 0} of {session.total_faces || 0} faces decided{session.skipped_faces > 0 && ` · ${session.skipped_faces} skipped for now`}</span>
                {session.created_at ? <span> · added {formatSystemDate(session.created_at)} at {formatSystemTime(session.created_at)}</span> : null}
              </div>
              {session.total_faces > 0 && <div className="sf-progress" role="progressbar" aria-label="Face decisions" aria-valuemin={0} aria-valuemax={session.total_faces} aria-valuenow={session.decided_faces || 0}><i style={{ width: `${100 * (session.decided_faces || 0) / session.total_faces}%` }} /></div>}
              <div className="sf-cap">{session.unresolved_face_count == null ? "Loading face count…" : `${session.unresolved_face_count} unresolved faces`}{session.event_count ? ` · ${session.finished_events} of ${session.event_count} Events saved` : ""}</div>
            </div>
            <Group gap={4} wrap="nowrap" className="batch-library-actions">
              <Button size="compact-xs" variant="subtle" color="gray" onClick={() => previewSession(session)}>Preview</Button>
              <ActionIcon aria-label="Copy session ID" variant="subtle" color="gray" onClick={() => navigator.clipboard?.writeText(session.session_id)}><IconCopy size={15} /></ActionIcon>
              {!session.target_observation_id && <ActionIcon variant="subtle" color="red" aria-label="Discard session" onClick={() => onDiscardSession(session.session_id)}><IconTrash size={15} /></ActionIcon>}
              {!(recoveryPanel && sessionId === session.session_id) && <Button size="xs" aria-pressed={sessionId === session.session_id} onClick={() => onSelectSession(session.session_id )}>Continue</Button>}
            </Group>
            {sessionId === session.session_id && recoveryPanel ? <div className="batch-library-recovery">{recoveryPanel}</div> : null}
          </div>;
          })}
        </div>
      )}

        {!sessions?.some(session => session.session_id === sessionId) && recoveryPanel}
      </section>
      {/* A16: r4 identify.js Options row: title and caption on the left, the switch on the right. */}
      <section className="batch-options sf-section"><div className="sf-section-h"><h3>Options</h3></div>
        <div className="sf-rows compact">
          <div className="sf-r">
            <div className="sf-r-main">
              <div id={`${qualityId}-title`} className="batch-quality-title">Prefer good-quality photos for recognition</div>
              <div id={`${qualityId}-description`} className="sf-cap">When a person appears in several photos of a batch, the clearest face is the one used to recognise them later. The others are kept as proof.</div>
            </div>
            <Switch checked={qualityOnly} onChange={event => onQualityOnlyChange?.(event.currentTarget.checked)} className="batch-quality-switch"
              withThumbIndicator={false} aria-labelledby={`${qualityId}-title`} aria-describedby={`${qualityId}-description`} />
          </div>
        </div>
        {!qualityOnly && <Text size="xs" c="dimmed" mt={6}>Low-quality samples can produce less reliable matches.</Text>}
      </section>
      <section className="batch-recent sf-section"><div className="sf-section-h"><h3>Recently finished</h3></div>
        {recentReviews?.length > 0 ? <div className="sf-rows">
          {recentReviews.map(item => <button type="button" key={item.review_id} className="sf-r batch-recent-row" onClick={() => onOpenEvent(item.observation_id)}
            aria-label={item.occasion || "Unnamed Event"} aria-describedby={`recent-${item.review_id}`}>
            <IconCheck size={16} className="batch-recent-check" aria-hidden="true" />
            <span className="batch-recent-copy">
              <span className="batch-recent-title">{item.occasion || "Unnamed Event"}</span>
              <span className="sf-cap" id={`recent-${item.review_id}`}>{[item.target_observation_id ? "Photos added to this Event" : "Event saved", item.location, item.completed_at ? `finished ${formatSystemDate(item.completed_at)} at ${formatSystemTime(item.completed_at)}` : ""].filter(Boolean).join(" · ")}</span>
            </span>
            <IconChevronRight size={12} className="batch-recent-chevron" aria-hidden="true" />
          </button>)}
        </div> : <Text size="sm" c="dimmed">Finished reviews appear here.</Text>}
      </section>
    </Stack>
  );
}

// A3: one quiet status panel for opening, failed and transitional states of a batch.
function QueueState({ loading = false, tone, title, children, action }) {
  return (
    <div className="queue-state" role={tone === "crit" ? "alert" : "status"} aria-busy={loading || undefined}>
      {loading ? <Loader size="sm" /> : null}
      <h2 className="queue-state-title">{title}</h2>
      {children ? <p className="sf-cap">{children}</p> : null}
      {action ? <div className="queue-state-action">{action}</div> : null}
    </div>
  );
}

// Issue #122 A7: r4 stFaces for a face that already has a decision (or was left for later):
// the face beside the chosen person, "You chose: …" with Change (the existing face editor),
// the saved Sighting Note, and Next face. A skipped face can be decided now.
function DecidedFace({ review, face, people, pendingCount, decisionPending = false, onEditFace, onNext, onAll, onDecideNow }) {
  const [busy, setBusy] = useState(false);
  const photoIndex = review.media.findIndex(item => item.media_path === face.source_image);
  const photoFaces = facesInPhoto(review, face.source_image);
  const number = photoFaces.findIndex(item => item.face_id === face.face_id) + 1;
  const skipped = Boolean(face.skipped || face.decision === "SKIP");
  const kind = skipped ? "skip" : face.decision === "EXCLUDE" ? "exclude" : face.decision === "ACCEPT_NEW_PERSON" ? "new" : "existing";
  const person = kind === "existing" ? people.find(item => item.person_id === face.person_id) : null;
  const name = faceLabel(face, people);
  const detail = kind === "new" ? ["New person", face.new_person_metadata?.rank].filter(Boolean).join(" · ")
    : [person?.metadata?.rank, person?.metadata?.country].filter(Boolean).join(" · ");
  const Mark = kind === "exclude" ? IconX : kind === "skip" ? IconClock : IconCheck;
  return (
    <Stack className="queue-group-review-v2"><div className="batch-face-body review-decided-face">
      <div className="batch-face-heading">
        <h2>Face {number} of {photoFaces.length}</h2>
        <span>{photoIndex >= 0 && `Photo ${photoIndex + 1} of ${review.media.length} · `}{review.event_details?.event_occasion}</span>
      </div>
      <div className="review-compare batch-face-compare">
        <figure><Portrait path={face.crop_path} label="Selected face" /><figcaption>This face</figcaption></figure>
        <Mark aria-hidden="true" size={16} />
        <figure>{kind === "exclude" ? <div className="review-no-portrait">Not used</div>
          : kind === "skip" ? <div className="review-no-portrait">Not decided yet</div>
            : <Portrait path={(kind === "existing" && person?.representative_image) || face.crop_path} label={name} />}
          <figcaption>{kind === "exclude" ? "Left out of this Event" : kind === "skip" ? "Left for later" : <><b>{name}</b>{detail && <small>{detail}</small>}</>}</figcaption></figure>
      </div>
      <FaceDecisionSummary kind={kind} name={name} firstPhoto={Boolean(person && !person.representative_image)}
        action={!skipped && <ReviewFaces review={review} people={people} selectedId={face.face_id} onSave={onEditFace} editLabel="Change" disabled={decisionPending} />} />
      {!skipped && kind !== "exclude" && face.notes && <dl className="review-decided-note"><dt>Sighting note</dt><dd>“{face.notes}”</dd></dl>}
      <Group gap="xs" className="review-decided-next">
        {skipped && <Button loading={busy} disabled={decisionPending} onClick={async () => { setBusy(true); try { await onDecideNow(); } finally { setBusy(false); } }}>Decide now</Button>}
        {pendingCount > 0
          ? <Button variant={skipped ? "default" : "filled"} rightSection={<IconArrowRight size={14} />} onClick={onNext}>Next face</Button>
          : <Button variant="default" onClick={onAll}>All faces</Button>}
      </Group>
    </div>
    <footer className="batch-face-footer"><span>{pendingCount ? `${pendingCount} ${pendingCount === 1 ? "face still needs" : "faces still need"} a decision` : review.identity_total - review.identity_resolved === 0 ? "Every face has a decision" : "Only faces left for later remain"}</span></footer>
    </Stack>
  );
}

// r4 stFaces when no face is open: the decided faces stay reviewable and the footer action
// continues once every face has a decision. Skipped faces are offered again here.
function ReviewDecisions({ review, people, attaching, pendingCount, skippedCount, decisionPending = false, onEditFace, onResumeSkipped, onComplete, onDiscard }) {
  const ready = review.event_details_complete && review.identity_resolved === review.identity_total;
  const target = review.target_observation_id ? review.event_details : null;
  const title = ready ? "Every face has a decision"
    : pendingCount ? `${pendingCount} face${pendingCount === 1 ? " still needs" : "s still need"} a decision`
      : skippedCount ? `${skippedCount} face${skippedCount === 1 ? "" : "s"} left for later` : "Faces";
  return (
    <div className="review-decisions">
      {target && <Text size="sm" fw={600}>Attaching media to {target.event_occasion || "the selected Event"}{target.date ? ` · ${target.date}` : ""}{target.place_seen ? ` · ${target.place_seen}` : ""}</Text>}
      <h2 className="review-decisions-title">{title}</h2>
      <Text size="sm" c="dimmed">{review.identity_resolved} of {review.identity_total} faces resolved{skippedCount ? ` · ${skippedCount} skipped` : ""}. Event details are saved once for this Event.</Text>
      {skippedCount > 0 && <SfNote tone="warn" className="review-decisions-skipped">
        Faces left for later come back when the others are decided. This Event cannot be saved until every face has a decision.
        <div><Button size="xs" variant="default" mt={8} leftSection={<IconRefresh size={14} />} disabled={decisionPending} onClick={onResumeSkipped}>Review skipped now ({skippedCount})</Button></div>
      </SfNote>}
      <ReviewFaces key={review.review_id} review={review} people={people} onSave={onEditFace} disabled={decisionPending} />
      <Group justify="space-between" className="review-decisions-actions">
        <Button variant="subtle" color="red" disabled={decisionPending} onClick={onDiscard}>{attaching ? "Cancel attachment" : "Discard Event"}</Button>
        <Button disabled={!ready || decisionPending} title={ready ? undefined : "Decide every face first"} onClick={onComplete}>Continue to Relations</Button>
      </Group>
    </div>
  );
}

function QueueGroupList({ groups, progress, sessionId, stats, onCancelProcessing, onOpen, onDiscardGroup, eventDetailsIncomplete = false, onResumeSkipped, onViewPeople, encounterReview = false, decisionPending = false }) {
  const [filter, setFilter] = useState("all");
  const [sort, setSort] = useState("confidence");
  const pendingGroups = groups.filter((group) => group.status === "pending" && group.faces.length);
  const skippedGroups = groups.filter((group) => group.status === "skipped" && group.faces.length);
  const visibleGroups = useMemo(() => {
    const filtered = pendingGroups.filter((group) => {
      const classification = group.matches?.[0]?.classification || "unknown";
      const strongSimilarity = ["strong", "duplicate"].includes(classification);
      if (filter === "high") return strongSimilarity;
      if (filter === "review") return !strongSimilarity;
      return true;
    });
    return [...filtered].sort((left, right) => {
      if (sort === "faces") return right.faces.length - left.faces.length;
      if (sort === "oldest") return String(left.group_id).localeCompare(String(right.group_id));
      return (right.matches?.[0]?.score || 0) - (left.matches?.[0]?.score || 0);
    });
  }, [filter, pendingGroups, sort]);

  if (!encounterReview && sessionId && progress?.status !== "failed" && pendingGroups.length === 0 && (stats?.totalGroups || skippedGroups.length)) {
    return <QueueReviewComplete stats={stats} skippedCount={skippedGroups.length || stats?.skippedGroups || 0} onResumeSkipped={onResumeSkipped} onViewPeople={onViewPeople} />;
  }

  return (
    <Stack className="queue-review-list" gap="md">
      <Group align="flex-start" justify="space-between" gap="md">
        <Group align="center" gap="md">
          <Box>
            <Title order={2} size="h3">Review Queue</Title>
            <Text size="sm" c="dimmed">Review each face group and confirm who it belongs to.</Text>
          </Box>
          <Badge variant="light" color="teal" size="lg">{`${pendingGroups.length} group${pendingGroups.length === 1 ? "" : "s"}`}</Badge>
        </Group>
      </Group>
      <Box className="queue-list-divider" />
      {progress?.status === "failed" && (
        <Paper withBorder p="md" className="queue-processing-error">
          <Group justify="space-between" align="flex-start" wrap="nowrap">
            <Box>
              <Text fw={700} c="red.4">Processing stopped</Text>
              <Text size="sm" c="dimmed" mt={3}>{progress.error || "The folder could not be processed. Select it again to retry."}</Text>
            </Box>
            <Button size="xs" variant="default" onClick={onCancelProcessing}>Dismiss</Button>
          </Group>
        </Paper>
      )}
      <Group justify="space-between" className="queue-filter-bar">
        <Group gap={6}>
          {[["all", "All"], ["high", "Strong similarity"], ["review", "Needs review"]].map(([value, label]) => (
            <Button key={value} size="xs" variant={filter === value ? "filled" : "subtle"} color={filter === value ? "teal" : "gray"} onClick={() => setFilter(value)}>{label}</Button>
          ))}
        </Group>
        <Select
          size="xs"
          value={sort}
          onChange={(value) => setSort(value || "confidence")}
          data={[
            { value: "confidence", label: "Highest similarity" },
            { value: "faces", label: "Most photos" },
            { value: "oldest", label: "Oldest first" },
          ]}
          w={185}
        />
      </Group>
      <Box className="queue-groups-scroll">
        <Stack gap="sm">
          {visibleGroups.length ? visibleGroups.map((group) => {
            const best = group.matches?.[0] || null;
            const score = best?.score || 0;
            const display = matchDisplay(best);
            return (
              <Card key={`${group.session_id}-${group.group_id}`} withBorder radius="md" p="md" className="queue-group-row" onClick={() => onOpen(group)}>
                <Group justify="space-between" wrap="nowrap" align="center">
                  <Group gap="lg" wrap="nowrap" className="queue-row-media">
                    <QueuePreviewMosaic faces={group.faces} />
                    <Box miw={0} className="queue-row-copy">
                      <Group gap="xs">
                        <Text fw={800} size="lg" className="queue-row-title">{recognitionText(best)}</Text>
                        <Badge color={best ? display.color : "orange"} variant="light">{best ? display.badge : "Needs review"}</Badge>
                      </Group>
                      <Text size="sm" c="dimmed">{group.faces.length} photo{group.faces.length === 1 ? "" : "s"} grouped together</Text>
                      <Group gap="sm" mt="sm">
                        <Text size="xs" c="dimmed">Suggested identity</Text>
                        <Text size="sm" fw={700}>{best && !isNewPersonSuggestion(best) ? best.name : "Unknown person"}</Text>
                        {best && <Badge color={display.color} variant="outline">{display.badge}</Badge>}
                      </Group>
                    </Box>
                  </Group>
                  <Group gap="xs" wrap="nowrap" className="queue-row-actions">
                    {best?.draft_created && <Badge>Drafted</Badge>}
                    {eventDetailsIncomplete
                      ? <Text size="xs" c="dimmed">Complete Event details before discarding</Text>
                      : <Button color="red" variant="light" leftSection={<IconTrash size={16} />} disabled={decisionPending} onClick={(event) => { event.stopPropagation(); onDiscardGroup(group); }}>Discard</Button>}
                    <Button className="queue-row-action" variant="default" rightSection={<IconChevronRight size={17} />} onClick={(event) => { event.stopPropagation(); onOpen(group); }}>Review</Button>
                  </Group>
                </Group>
              </Card>
            );
          }) : <EmptyCard text={skippedGroups.length ? "Skipped groups come back after the other groups are decided, or review them now." : "No groups match this filter."} />}
        </Stack>
      </Box>
      <Group justify="space-between" gap="sm">
        <Text size="sm" c="dimmed">Showing {visibleGroups.length} of {pendingGroups.length} pending groups{skippedGroups.length ? ` · ${skippedGroups.length} skipped` : ""}</Text>
        {encounterReview && skippedGroups.length > 0 && <Button size="xs" variant="default" leftSection={<IconRefresh size={15} />} disabled={decisionPending} onClick={onResumeSkipped}>Review skipped now ({skippedGroups.length})</Button>}
      </Group>
    </Stack>
  );
}

function QueueReviewComplete({ stats, skippedCount, onResumeSkipped, onViewPeople }) {
  const activities = stats?.activities || [];
  return (
    <Stack align="center" justify="center" className="queue-complete-shell">
      <ThemeIcon size={72} radius="xl" color="teal" variant="light"><IconCheck size={38} /></ThemeIcon>
      <Box ta="center">
        <Title order={2}>Review complete</Title>
        <Text c="dimmed" mt={5}>Every active face group has been handled.</Text>
      </Box>
      <SimpleGrid cols={{ base: 2, sm: 4 }} className="queue-complete-stats">
        <QueueCompleteStat value={stats?.reviewedGroups || 0} label="Groups reviewed" />
        <QueueCompleteStat value={stats?.processedFaces || 0} label="Photos processed" />
        <QueueCompleteStat value={stats?.personsUpdated || 0} label="People updated" />
        <QueueCompleteStat value={skippedCount} label="Skipped" />
      </SimpleGrid>
      {activities.length > 0 && (
        <Card withBorder radius="md" className="queue-complete-activity">
          <Text fw={800} mb="xs">Recent activity</Text>
          {activities.slice(-4).reverse().map((activity, index) => (
            <Group key={`${activity.label}-${index}`} justify="space-between"><Text size="sm">{activity.label}</Text><Text size="xs" c="dimmed">{activity.detail}</Text></Group>
          ))}
        </Card>
      )}
      <Group>
        <Button leftSection={<IconUsers size={17} />} onClick={onViewPeople}>View People</Button>
        {skippedCount > 0 && <Button variant="default" leftSection={<IconRefresh size={17} />} onClick={onResumeSkipped}>Review skipped ({skippedCount})</Button>}
      </Group>
    </Stack>
  );
}

function QueueCompleteStat({ value, label }) {
  return (
    <Card withBorder radius="md" ta="center">
      <Text size="xl" fw={900}>{value}</Text>
      <Text size="xs" c="dimmed">{label}</Text>
    </Card>
  );
}

function QueuePreviewMosaic({ faces }) {
  const primary = faces[0];
  const thumbnails = faces.slice(1, 5);
  const overflowCount = Math.max(0, faces.length - 5);
  return (
    <Group gap="md" wrap="nowrap" className="queue-preview-mosaic">
      <Image src={mediaUrl(primary.image_path || primary.crop_path || primary.source_image)} alt="group preview" fit="cover" className="queue-preview-main" radius="sm" />
      <Box className="queue-preview-thumbs">
        {thumbnails.map((face, index) => (
          <Box key={face.init_face_id} className="queue-thumb-wrap">
            <Image src={mediaUrl(face.image_path || face.crop_path || face.source_image)} alt="group thumbnail" fit="cover" radius="sm" />
            {overflowCount > 0 && index === thumbnails.length - 1 && <Box className="queue-thumb-more">+{overflowCount}</Box>}
          </Box>
        ))}
      </Box>
    </Group>
  );
}

function QueueGroupReview({ active, targetDetails = null, review, focusedId,
  people,
  group,
  groups,
  selectedFaces,
  accepted: acceptedDecision,
  decisionPending = false,
  skipping = false,
  followup,
  followupDone,
  gallery,
  onOpenGroup,
  onToggleFace,
  onSelectAllFaces,
  onClearFaces,
  onAcceptExisting,
  onNewPerson,
  onSelectExisting,
  onDiscard,
  onDiscardGroup,
  eventDetailsIncomplete = false,
  onSkip,
  onRejectSuggestedMatch,
  onFollowupChange,
  onFollowupSubmit,
  onFollowupClear,
  onGallery,
  onOpenProfile,
  onGalleryBack,
  onLoadPeopleCandidates,
  onBack,
}) {
  const [followupRef, scrollToFollowup] = useIntentionalFormScroll(followup?.identityOperationId);
  // Issue #124: while a decision for this batch is being saved, its decision controls are locked
  // exactly as they are while a decision is open; Skip shows that it is in progress.
  const accepted = acceptedDecision || decisionPending;
  const galleryEndRef = useRef(null);
  const [mode, setMode] = useState("summary");
  const [focused, setFocused] = useState(false);
  const [incomingIndex, setIncomingIndex] = useState(0);
  const [referenceIndex, setReferenceIndex] = useState(0);
  const [zoom, setZoom] = useState(1);
  const [syncZoom, setSyncZoom] = useState(true);
  const [peoplePickerOpen, setPeoplePickerOpen] = useState(false);
  const [clearFacesOpen, setClearFacesOpen] = useState(false);
  const [discardFacesOpen, setDiscardFacesOpen] = useState(false);
  const [peopleLoading, setPeopleLoading] = useState(false);
  const [peopleQuery, setPeopleQuery] = useState("");
  const [peoplePickerMode, setPeoplePickerMode] = useState("biometric");
  const [peopleCandidates, setPeopleCandidates] = useState([]);
  const [peopleCandidatesGroupId, setPeopleCandidatesGroupId] = useState("");
  const [manualPerson, setManualPerson] = useState(null);
  const automaticBest = group.matches?.[0] || null;
  const automaticKnown = automaticBest && !isNewPersonSuggestion(automaticBest);
  const best = manualPerson || (automaticKnown ? automaticBest : null);
  const weakMatch = automaticBest && !automaticKnown ? automaticBest : null;
  const selectedCount = selectedFaces.length;
  const currentIndex = Math.max(0, groups.findIndex((item) => item.group_id === group.group_id));
  const references = gallery?.embeddings || [];

  useEffect(() => {
    setMode("summary");
    setFocused(false);
    setIncomingIndex(0);
    setReferenceIndex(0);
    setZoom(1);
    setPeoplePickerOpen(false);
    setPeopleQuery("");
    setPeopleCandidates([]);
    setPeopleCandidatesGroupId("");
    setManualPerson(null);
  }, [group.group_id]);

  const openCompare = async () => {
    if (best?.draft) return;
    if (best?.person_id && gallery?.person?.person_id !== best.person_id) await onGallery(best.person_id);
    setMode("compare");
  };

  const openPeoplePicker = async () => {
    setPeoplePickerOpen(true);
    setPeoplePickerMode("biometric");
    if (peopleCandidatesGroupId === group.group_id) return;
    setPeopleLoading(true);
    try {
      const payload = await onLoadPeopleCandidates(group.session_id, group.group_id);
      setPeopleCandidates(payload.candidates || []);
      setPeopleCandidatesGroupId(group.group_id);
    } finally {
      setPeopleLoading(false);
    }
  };

  const choosePerson = (person) => {
    onSelectExisting();
    const chosen = { ...person, classification: "manual", is_known: true, manual_selection: true };
    setManualPerson(chosen);
    setPeoplePickerOpen(false);
    setPeopleQuery("");
    setMode("summary");
    setFocused(false);
    onGalleryBack();
    // Issue #122 A11: r4 browse() "Choose" is the decision; the sighting note follows inline.
    if (review && selectedFaces.length && !accepted) onAcceptExisting(chosen);
  };

  const face = group.faces.find(item => item.init_face_id === focusedId) || group.faces[0];
  const photoIndex = review?.media.findIndex(item => item.media_path === face?.source_image) ?? -1;
  const photoFaces = review ? facesInPhoto(review, face?.source_image) : [];
  const faceNumber = photoFaces.findIndex(item => item.face_id === face?.init_face_id) + 1;
  const matchPicture = best?.representative_image || best?.image_path;
  const bestPerson = best && people.find(item => item.person_id === best.person_id);
  const bestFacts = [bestPerson?.metadata?.rank, bestPerson?.metadata?.country].filter(Boolean).join(" · ");
  const lowQuality = face?.quality?.status === "bad";
  const compareAvailable = best && !best.draft && !isNewPersonSuggestion(best);
  // Issue #122 A11: an existing (or this-review draft) person is recorded inline; New person keeps its form.
  const inlineSighting = Boolean(review && followup && followup.action !== "new");
  const otherPending = groups.flatMap(item => item.faces).filter(item => !followup?.faceIds?.includes(item.init_face_id)).length;

  return (
    <Stack className="queue-group-review-v2" data-followup-open={Boolean(followup)}>
      <div className={review ? "batch-face-body" : "queue-legacy-body"}>
      {targetDetails && <Text size="sm" fw={700} c="teal">Attaching media to {targetDetails.event_occasion || "the selected Event"}{targetDetails.date ? ` · ${targetDetails.date}` : ""}{targetDetails.place_seen ? ` · ${targetDetails.place_seen}` : ""}</Text>}
      {review ? <div className="batch-face-heading">
        <h2>{followup && !inlineSighting ? followup.name || "New Person" : `Face ${faceNumber} of ${photoFaces.length}`}</h2>
        <span>{photoIndex >= 0 && `Photo ${photoIndex + 1} of ${review.media.length} · `}{review.event_details?.event_occasion}</span>
      </div> : <><Group justify="space-between" align="center" className="queue-review-header">
        <Group gap="md">
          <ActionIcon variant="default" size="lg" aria-label="Back to review queue" onClick={onBack}><IconArrowLeft size={18} /></ActionIcon>
          <Box>
            <Group gap="xs">
              <Title order={2} size="h3">Review this group</Title>
              <Badge color="teal" variant="light">{group.faces.length} photo{group.faces.length === 1 ? "" : "s"}</Badge>
            </Group>
            <Text size="sm" c="dimmed">Decide which photos belong to the suggested person.</Text>
          </Box>
        </Group>
        <Group gap="xs">
          {eventDetailsIncomplete
            ? <Text size="xs" c="dimmed">Complete Event details before discarding a group</Text>
            : <Button size="xs" color="red" variant="light" leftSection={<IconTrash size={15} />} onClick={onDiscardGroup} disabled={accepted}>Discard group</Button>}
          <Text size="sm" c="dimmed">Group {currentIndex + 1} of {groups.length}</Text>
          <ActionIcon variant="default" disabled={currentIndex <= 0} onClick={() => onOpenGroup(groups[currentIndex - 1])}><IconChevronLeft size={18} /></ActionIcon>
          <ActionIcon variant="default" disabled={currentIndex >= groups.length - 1} onClick={() => onOpenGroup(groups[currentIndex + 1])}><IconChevronRight size={18} /></ActionIcon>
        </Group>
      </Group>

      <Group className="queue-review-tabs" gap={4}>
        <Button size="xs" variant={mode === "summary" ? "filled" : "subtle"} color={mode === "summary" ? "teal" : "gray"} onClick={() => { setMode("summary"); setFocused(false); }}>Summary</Button>
        <Button size="xs" variant={mode === "compare" ? "filled" : "subtle"} color={mode === "compare" ? "teal" : "gray"} onClick={openCompare} disabled={!best || best.draft || isNewPersonSuggestion(best)}>Compare</Button>
      </Group>

      </>}
      {mode === "summary" && review ? <>
        {!followup && <><div className="review-compare batch-face-compare">
          <figure><Portrait path={face?.crop_path} label="Selected face"/><figcaption>This face</figcaption></figure>
          <IconArrowRight aria-hidden="true" size={16} />
          <figure>{matchPicture ? <Portrait path={matchPicture} label={best.name} /> :
            <div className="review-no-portrait">{best ? "Photograph unavailable" : "Nobody on file looks similar"}</div>}
            <figcaption>{best ? <><b>{best.name}</b>{bestFacts && <small>{bestFacts}</small>}</> : "No suggestion"}</figcaption></figure>
        </div>
        {best ? <ReviewSuggestion match={best} people={people} candidates={group.matches.filter(item => item.is_known)}
          face={<Portrait path={face?.crop_path} label="Selected face" large />} onOpenProfile={onOpenProfile}
          onSelect={setManualPerson} onGallery={compareAvailable ? openCompare : null}
          onReject={automaticKnown && !manualPerson && !automaticBest?.draft_created && !acceptedDecision ? onRejectSuggestedMatch : null} rejectDisabled={decisionPending} /> :
          <div className="review-context"><IconInfoCircle size={17} aria-hidden="true" /><span>{weakMatch ? "The closest match is too weak to suggest. Compare the face before choosing anyone." : "Nobody on file looks similar to this face. Add them as a new person, or look through People yourself."}</span></div>}
        {lowQuality && <SfNote tone="warn" className="review-lowq">This face is small or blurred, so suggestions are less reliable.</SfNote>}
        {group.faces.length > 1 && <details className="batch-group-selection"><summary>{selectedCount} of {group.faces.length} group faces selected</summary>
          <p>Each selected face receives this decision.</p>
          <Group gap={8}><Button size="compact-xs" variant="default" disabled={accepted} onClick={onSelectAllFaces}>Select all</Button>
            <Button size="compact-xs" variant="default" disabled={accepted || !selectedCount} onClick={() => setClearFacesOpen(true)}>Clear</Button></Group>
          <QueueIncomingGrid faces={group.faces} selectedFaces={selectedFaces} accepted={accepted} onToggleFace={onToggleFace} />
        </details>}</>}
      </> : mode === "summary" ? (
        <Grid gutter="md" className="queue-review-content">
          <Grid.Col span={{ base: 12, md: 7 }}>
            <Card withBorder radius="md" className="queue-review-panel queue-incoming-panel">
              <Group justify="space-between" mb="md">
                <Box>
                  <Text fw={800}>Incoming photos</Text>
                  <Text size="xs" c="dimmed">Only selected photos are included in your decision.</Text>
                </Box>
                <Group gap={6}>
                  <Button size="compact-xs" variant="subtle" onClick={onSelectAllFaces} disabled={accepted}>Select all</Button>
                  <Button size="compact-xs" variant="subtle" color="gray" onClick={() => setClearFacesOpen(true)} disabled={accepted || !selectedCount}>Clear</Button>
                </Group>
              </Group>
              <QueueIncomingGrid faces={group.faces} selectedFaces={selectedFaces} accepted={accepted} onToggleFace={onToggleFace} />
            </Card>
          </Grid.Col>
          <Grid.Col span={{ base: 12, md: 5 }}>
            <QueueSuggestedMatch
              best={best}
              weakMatch={weakMatch}
              manual={Boolean(manualPerson)}
              onBrowse={openPeoplePicker}
              onCompare={openCompare}
            />
          </Grid.Col>
        </Grid>
      ) : focused ? (
        <QueueFocusedCompare
          faces={group.faces}
          references={references}
          incomingIndex={incomingIndex}
          referenceIndex={referenceIndex}
          zoom={zoom}
          syncZoom={syncZoom}
          onIncoming={setIncomingIndex}
          onReference={setReferenceIndex}
          onZoom={setZoom}
          onSyncZoom={setSyncZoom}
          onOverview={() => setFocused(false)}
          galleryEndRef={galleryEndRef}
        />
      ) : (
        <QueueCompareOverview
          best={best}
          faces={group.faces}
          references={references}
          onFocusIncoming={(index) => { setIncomingIndex(index); setFocused(true); }}
          onFocusReference={(index) => { setReferenceIndex(index); setFocused(true); }}
        />
      )}

      {review && mode !== "summary" && <Button variant="default" onClick={() => { setMode("summary"); setFocused(false); }}>Back to face</Button>}
      {inlineSighting && <div ref={followupRef} className="followup-scroll-target">
        <ExistingSightingPanel values={followup} people={people} person={people.find(item => item.person_id === followup.personId) || null}
          face={<Portrait path={face?.crop_path} label="Selected face" />} onChange={onFollowupChange} onSubmit={onFollowupSubmit}
          onEdit={onSelectExisting} nextLabel={otherPending > 0 ? "Next face" : "Done"} />
      </div>}
      {followup && !inlineSighting && (
        <Card withBorder radius="md" ref={followupRef} className="queue-followup-card followup-scroll-target">
          {!review && <Text fw={700}>{followup.name || "New person"}</Text>}
          <Text size="xs" c="dimmed" mb="sm">{followup.faceIds.length} photo{followup.faceIds.length === 1 ? "" : "s"}</Text>
          <RecognitionFollowupForm people={people} onCancel={review ? onSelectExisting : undefined} face={review && <Portrait path={face?.crop_path} label="Selected face" large />} values={followup} confirmed={followupDone} onChange={onFollowupChange} onSubmit={onFollowupSubmit} onClear={onFollowupClear} embedded />
        </Card>
      )}

      {review && !followup && <div className="review-decide" role="group" aria-label="Decide this face">
        {best && <Button className="review-decide-primary" aria-keyshortcuts="Enter" leftSection={<IconCheck size={17} />} disabled={!selectedCount || accepted}
          onClick={() => { scrollToFollowup(); onAcceptExisting(best); }}>
          {selectedCount > 1 ? `Yes, these ${selectedCount} faces are ${best.name}` : `Yes, this is ${best.name}`}<Kbd>↩</Kbd>
        </Button>}
        <div className="review-decide-row">
          <Button aria-keyshortcuts="N" variant={best ? "default" : "filled"} leftSection={<IconUserPlus size={16} />} onClick={() => { scrollToFollowup(); onNewPerson(); }} disabled={!selectedCount || accepted}>Create new person<Kbd>N</Kbd></Button>
          <Button aria-keyshortcuts="B" variant="default" leftSection={<IconSearch size={15} />} onClick={openPeoplePicker} disabled={!selectedCount || accepted}>Browse People<Kbd>B</Kbd></Button>
        </div>
        <div className="review-decide-row" data-tone="quiet">
          <Button aria-keyshortcuts={group.faces.length === 1 ? "S" : undefined} variant="subtle" color="gray" leftSection={<IconClock size={15} />} onClick={onSkip} loading={skipping} disabled={accepted}>{group.faces.length > 1 ? "Skip group for now" : "Skip for now"}{group.faces.length === 1 && <Kbd>S</Kbd>}</Button>
          <Button variant="subtle" color="gray" leftSection={<IconX size={15} />} onClick={() => setDiscardFacesOpen(true)} disabled={!selectedCount || accepted} title="Removes only the selected faces from this group. Unselected faces stay.">{selectedCount ? `Discard ${plural(selectedCount, "selected face")}` : "Discard selected faces"}</Button>
        </div>
      </div>}
      {!review && <Group grow className="queue-review-actionbar">
        <Button aria-keyshortcuts={best ? "Enter" : "B"} variant={best ? "filled" : "default"} leftSection={best ? <IconCheck size={18} /> : <IconSearch size={16} />} onClick={() => {
          if (!best) {
            openPeoplePicker();
            return;
          }
          scrollToFollowup();
          onAcceptExisting(best);
        }} disabled={!selectedCount || accepted}>
          {best ? `Accept ${selectedCount} as ${best.name}` : "Choose a person to accept"}
        </Button>
        <Button aria-keyshortcuts="N" title="New person (N)" variant={review && !best ? "filled" : "default"} leftSection={<IconUserPlus size={18} />} onClick={() => { scrollToFollowup(); onNewPerson(); }} disabled={!selectedCount || accepted}>Create new person</Button>
        {best && review && <Button aria-keyshortcuts="B" title="Browse People (B)" variant="default" size="sm" onClick={openPeoplePicker}>Browse People</Button>}
        <Button variant="subtle" color="gray" leftSection={<IconTrash size={16} />} onClick={() => setDiscardFacesOpen(true)} disabled={!selectedCount || accepted} title="Removes only the selected faces from this group. Unselected faces stay.">{selectedCount ? `Discard ${plural(selectedCount, "selected face")}` : "Discard selected faces"}</Button>
        {(!review || automaticKnown) && <Button variant="default" color="orange" leftSection={<IconX size={18} />} onClick={onRejectSuggestedMatch} disabled={!automaticKnown || automaticBest?.draft_created || Boolean(manualPerson) || accepted} title="Stops suggesting this person for this group. No faces or people are deleted.">{automaticKnown && automaticBest?.name ? `Not ${automaticBest.name}` : "Reject suggested match"}</Button>}
        <Button aria-keyshortcuts={group.faces.length === 1 ? "S" : undefined} variant="subtle" color="gray" rightSection={<IconChevronRight size={17} />} onClick={onSkip} loading={skipping} disabled={accepted}>{review && group.faces.length > 1 ? "Skip group for now" : "Skip for now"}</Button>
      </Group>}
      </div>
      {review && <footer className="batch-face-footer">
        <span>{review.identity_total - review.identity_resolved === 0 ? "Every face has a decision" : `${review.identity_total - review.identity_resolved} ${review.identity_total - review.identity_resolved === 1 ? "face still needs" : "faces still need"} a decision`}</span></footer>}

      {peoplePickerOpen && <ReviewPeoplePicker active={active} face={<Portrait path={face?.crop_path} label="Selected face" large />} loadProfile={onGallery} onOpenProfile={onOpenProfile}
        people={peopleCandidates}
        allPeople={people}
        mode={peoplePickerMode}
        onMode={setPeoplePickerMode}
        loading={peopleLoading}
        query={peopleQuery}
        onQuery={setPeopleQuery}
        onClose={() => setPeoplePickerOpen(false)}
        onNewPerson={() => {
          setManualPerson(null);
          setPeoplePickerOpen(false);
          setPeopleQuery("");
          setMode("summary");
          setFocused(false);
          onGalleryBack();
          scrollToFollowup();
          onNewPerson();
        }}
        onSelect={choosePerson}
      />}
      <ConfirmDialog
        opened={clearFacesOpen}
        title="Clear selected photos?"
        message="Only the current photo selection is cleared. No photos, faces, or people are deleted."
        actionLabel="Clear selection"
        onClose={() => setClearFacesOpen(false)}
        onConfirm={() => {
          onClearFaces();
          setClearFacesOpen(false);
        }}
      />
      <ConfirmDialog
        opened={discardFacesOpen}
        title={selectedCount === 1 ? "Discard 1 selected face?" : `Discard ${selectedCount} selected faces?`}
        message={review ? "Only the selected faces are excluded. The photos stay in the Event." : "Only the selected faces are removed from this group. Unselected faces and saved people stay."}
        actionLabel="Discard selected"
        onClose={() => setDiscardFacesOpen(false)}
        onConfirm={async () => {
          await onDiscard();
          setDiscardFacesOpen(false);
        }}
      />
    </Stack>
  );
}

function QueueIncomingGrid({ faces, selectedFaces, accepted, onToggleFace }) {
  const [peek, setPeek] = useState(null);
  return (
    <>
    <Modal opened={Boolean(peek)} onClose={() => setPeek(null)} title="Face preview" centered size={300}>
      {peek && <QueueFacePeek face={peek} />}
    </Modal>
    <SimpleGrid cols={{ base: 2, sm: 3 }} className="queue-photo-selection-grid">
      {faces.map((face, index) => {
        const selected = selectedFaces.includes(face.init_face_id);
        return (
          <Card
            key={face.init_face_id}
            withBorder
            radius="md"
            p="xs"
            className="mantine-click-card queue-selection-card"
            data-selected={selected}
          >
            <Box component="button" type="button" disabled={accepted} onClick={() => onToggleFace(face.init_face_id)} pos="relative" className="queue-selection-image" style={{ border: 0, padding: 0, background: "transparent", width: "100%", cursor: "pointer" }} aria-label={`Select face ${index + 1}`}>
              <QueueFaceWithBox face={face} />
              <ThemeIcon className="queue-selection-check" color={selected ? "teal" : "gray"} radius="xl" size="sm">{selected ? <IconCheck size={14} /> : <IconX size={13} />}</ThemeIcon>
            </Box>
            <Group justify="space-between" mt={7}>
              <Text size="xs" fw={800}>{selected ? "Included" : "Excluded"}</Text>
              <Badge size="xs" variant="light" color={qualityColor(face.quality?.status)}>{face.quality?.status || "unknown"}</Badge>
            </Group>
            <Button size="compact-xs" variant="light" mt="xs" onClick={() => setPeek(face)}>Peek In</Button>
          </Card>
        );
      })}
    </SimpleGrid>
    </>
  );
}

function QueueFacePeek({ face }) {
  const box = face.box;
  const scale = box?.width > 0 && box?.height > 0 ? Math.min(250 / box.width, 250 / box.height) : null;
  return <Box w={250} h={250} mx="auto" style={{ position: "relative", overflow: "hidden", background: "var(--mantine-color-gray-1)" }}>
    {face.crop_path || !scale
      ? <Image src={mediaUrl(face.crop_path || face.image_path || face.source_image)} alt="Selected face" w={250} h={250} fit="contain" />
      : <Box style={{ position: "absolute", overflow: "hidden", width: box.width * scale, height: box.height * scale, left: (250 - box.width * scale) / 2, top: (250 - box.height * scale) / 2 }}><img src={mediaUrl(face.source_image)} alt="Selected face" style={{ position: "absolute", maxWidth: "none", transformOrigin: "top left", transform: `scale(${scale})`, left: -box.x * scale, top: -box.y * scale }} /></Box>}
  </Box>;
}

function QueueFaceWithBox({ face }) {
  const [dimensions, setDimensions] = useState(null);
  const source = mediaUrl(face.source_image || face.image_path || face.crop_path);
  const box = face.box;
  const hasBox = dimensions?.width > 0 && dimensions?.height > 0 && box?.width > 0 && box?.height > 0;
  return <span className="queue-face-image-wrap">
    <img src={source} alt="Incoming photo with current face marked" onLoad={(event) => setDimensions({ width: event.currentTarget.naturalWidth, height: event.currentTarget.naturalHeight })} />
    {hasBox && <span className="queue-face-boundary" aria-label="Current face boundary" style={{
      left: `${100 * box.x / dimensions.width}%`,
      top: `${100 * box.y / dimensions.height}%`,
      width: `${100 * box.width / dimensions.width}%`,
      height: `${100 * box.height / dimensions.height}%`,
    }} />}
  </span>;
}

function QueueSuggestedMatch({ best, weakMatch, manual, onBrowse, onCompare }) {
  const display = best ? matchDisplay(best) : null;
  const suggestionImage = best?.representative_image || best?.image_path;
  const score = Number.isFinite(best?.score) ? Math.round(best.score * 100) : null;
  const automaticCopy = {
    duplicate: "Same or duplicate reference photo",
    strong: "High-confidence automatic match",
    likely: "Probable match — confirm before accepting",
    possible: "Low-confidence candidate — verify photos",
  }[best?.classification] || display?.guidance;
  const statusBadge = manual
    ? { label: "Selected", color: "teal" }
    : best?.classification === "duplicate"
      ? { label: "Exact match", color: "green" }
      : best?.classification === "possible"
        ? { label: "Possible match", color: "yellow" }
        : { label: display?.badge, color: display?.color };

  if (!best) {
    const noCandidate = !weakMatch;
    return (
      <Card withBorder radius="md" className="queue-review-panel queue-suggestion-panel queue-suggestion-review">
        <Group justify="space-between" align="center" wrap="nowrap" mb="md">
          <Text fw={800}>Recognition review</Text>
          <Badge color={noCandidate ? "gray" : "orange"} size="lg">{noCandidate ? "No match" : "Weak match"}</Badge>
        </Group>
        <Stack className="queue-suggestion-empty" align="center" justify="center" gap={6}>
          <ThemeIcon size={46} radius="xl" variant="light" color={noCandidate ? "gray" : "orange"}><IconAlertTriangle size={25} /></ThemeIcon>
          <Text size="xl" fw={900} ta="center">{noCandidate ? "No match found" : "No reliable match"}</Text>
          <Text size="xs" c="dimmed" ta="center">
            {noCandidate ? "No candidate in People." : "The closest match is too weak to suggest."}
          </Text>
          <Text size="xs" c="dimmed" ta="center">
            {noCandidate ? "Browse manually or create a new person." : "Choose manually only if you already know this person."}
          </Text>
        </Stack>
        <Button fullWidth color="teal" leftSection={<IconUsers size={16} />} onClick={onBrowse}>Browse People</Button>
      </Card>
    );
  }

  if (manual && !suggestionImage) {
    const initials = best.name.split(/\s+/).map((part) => part[0]).filter(Boolean).slice(0, 2).join("").toUpperCase();
    return (
      <Card withBorder radius="md" className="queue-review-panel queue-suggestion-panel queue-suggestion-review">
        <Group justify="space-between" align="center" wrap="nowrap" mb="md">
          <Text fw={800}>Selected person</Text>
          <Badge color="teal" size="lg">Selected</Badge>
        </Group>
        <Stack className="queue-suggestion-empty" align="center" justify="center" gap={6}>
          <Box className="queue-suggestion-initials">{initials}</Box>
          <Text size="xl" fw={900} ta="center">{best.name}</Text>
          <Text size="xs" c="dimmed" ta="center">Chosen manually · no recognition score</Text>
          <Text size="xs" c="dimmed" ta="center">No reference photos</Text>
        </Stack>
        <Button fullWidth color="teal" variant="light" leftSection={<IconUsers size={16} />} onClick={onBrowse}>Change selection</Button>
      </Card>
    );
  }

  return (
    <Card withBorder radius="md" className="queue-review-panel queue-suggestion-panel">
      <Group justify="space-between" align="center" wrap="nowrap" mb="md">
        <Text fw={800}>{manual ? "Selected person" : "Suggested match"}</Text>
        <Button size="xs" variant="light" leftSection={<IconUsers size={16} />} onClick={onBrowse}>{manual ? "Change selection" : "Browse People"}</Button>
      </Group>
      <Group align="stretch" wrap="nowrap" className="queue-suggestion-body">
        {suggestionImage && <Box className="queue-suggestion-hero"><Image src={mediaUrl(suggestionImage)} alt={best.name} fit="contain" radius="md" /></Box>}
        <Stack gap={6} className="queue-suggestion-copy">
          <Group align="center" gap="xs" wrap="nowrap">
            <Text size="xl" fw={900} className="queue-suggestion-name">{best.name}</Text>
            <Badge color={statusBadge.color} size="lg">{statusBadge.label}</Badge>
            {best?.draft_created && <Badge>Drafted</Badge>}
          </Group>
          <Text size="xs" c="dimmed">
            {manual ? "Chosen manually · no recognition score" : automaticCopy}
          </Text>
          <Text size="xs" c="dimmed">
            {best.draft ? "Pending Person in this Event" : "Existing person in People"}{!manual && score !== null ? ` · score ${score}%` : ""}
          </Text>
          {!manual && score !== null && <Progress value={score} color={statusBadge.color} size={5} radius="xl" aria-label={`Recognition score ${score}%`} />}
          <Box style={{ flex: 1 }} />
          {!best.draft && suggestionImage && <Button variant="default" fullWidth leftSection={<IconArrowsHorizontal size={17} />} onClick={onCompare}>Compare photos</Button>}
        </Stack>
      </Group>
    </Card>
  );
}

function QueueCompareOverview({ best, faces, references, onFocusIncoming, onFocusReference }) {
  return (
    <Stack className="queue-compare-overview">
      <Card withBorder radius="md" className="queue-reference-person">
        <Group justify="space-between">
          <Group>
            <ThemeIcon size={42} radius="xl" color="teal"><IconUsers size={21} /></ThemeIcon>
            <Box><Text fw={900}>{best?.name}</Text><Text size="xs" c="dimmed">{references.length} saved reference photo{references.length === 1 ? "" : "s"}</Text></Box>
          </Group>
          <Badge color={matchDisplay(best).color} size="lg">{matchDisplay(best).badge}</Badge>
        </Group>
      </Card>
      <Grid gutter="xl" align="center">
        <Grid.Col span={{ base: 12, md: 5 }}>
          <Text fw={800} mb="sm">Incoming photos</Text>
          <SimpleGrid cols={{ base: 2, sm: 3 }}>
            {faces.map((face, index) => <CompareThumbnail key={face.init_face_id} src={face.crop_path || face.source_image} label={`Incoming ${index + 1}`} onClick={() => onFocusIncoming(index)} />)}
          </SimpleGrid>
        </Grid.Col>
        <Grid.Col span={{ base: 12, md: 2 }}><ThemeIcon className="queue-compare-arrow" size={54} radius="xl" variant="light"><IconArrowsHorizontal size={25} /></ThemeIcon></Grid.Col>
        <Grid.Col span={{ base: 12, md: 5 }}>
          <Text fw={800} mb="sm">Saved reference photos</Text>
          {references.length ? (
            <SimpleGrid cols={{ base: 2, sm: 3 }}>
              {references.map((reference, index) => <CompareThumbnail key={reference.embedding_id || index} src={reference.crop_path || reference.source_image} label={`Reference ${index + 1}`} onClick={() => onFocusReference(index)} />)}
            </SimpleGrid>
          ) : <EmptyCard text="No saved reference photos." />}
        </Grid.Col>
      </Grid>
    </Stack>
  );
}

function CompareThumbnail({ src, label, onClick }) {
  return (
    <Card component="button" withBorder radius="md" p={6} className="mantine-click-card queue-compare-thumb" onClick={onClick}>
      <Image src={mediaUrl(src)} alt={label} h={145} fit="cover" radius="sm" />
      <Text size="xs" fw={700} mt={5}>{label}</Text>
    </Card>
  );
}

function QueueFocusedCompare({
  faces,
  references,
  incomingIndex,
  referenceIndex,
  zoom,
  syncZoom,
  onIncoming,
  onReference,
  onZoom,
  onSyncZoom,
  onOverview,
  galleryEndRef,
}) {
  const incoming = faces[incomingIndex] || faces[0];
  const reference = references[referenceIndex] || references[0];
  return (
    <Stack className="queue-focused-shell">
      <Group justify="space-between" className="queue-focused-toolbar">
        <Button variant="subtle" leftSection={<IconArrowLeft size={16} />} onClick={onOverview}>Comparison overview</Button>
        <Group gap="xs">
          <ActionIcon variant="default" aria-label="Zoom out" onClick={() => onZoom(Math.max(0.7, zoom - 0.15))}><IconMinus size={17} /></ActionIcon>
          <Text size="sm" miw={48} ta="center">{Math.round(zoom * 100)}%</Text>
          <ActionIcon variant="default" aria-label="Zoom in" onClick={() => onZoom(Math.min(2, zoom + 0.15))}><IconPlus size={17} /></ActionIcon>
          <ActionIcon variant="default" aria-label="Fit images" onClick={() => onZoom(1)}><IconMaximize size={17} /></ActionIcon>
          <Switch checked={syncZoom} onChange={(event) => onSyncZoom(event.currentTarget.checked)} label="Sync" size="sm" />
        </Group>
      </Group>
      <Grid gutter="md">
        <Grid.Col span={{ base: 12, md: 6 }}>
          <FocusedImage title="Incoming photo" src={incoming?.crop_path || incoming?.source_image} zoom={zoom} />
          <Group className="queue-focused-thumbs" mt="sm">
            {faces.map((face, index) => <Image key={face.init_face_id} src={mediaUrl(face.crop_path || face.source_image)} alt={`incoming ${index + 1}`} data-active={index === incomingIndex} onClick={() => onIncoming(index)} />)}
          </Group>
        </Grid.Col>
        <Grid.Col span={{ base: 12, md: 6 }}>
          <FocusedImage title="Saved reference" src={reference?.crop_path || reference?.source_image} zoom={syncZoom ? zoom : 1} />
          <Group className="queue-focused-thumbs" mt="sm">
            {references.map((item, index) => <Image key={item.embedding_id || index} src={mediaUrl(item.crop_path || item.source_image)} alt={`reference ${index + 1}`} data-active={index === referenceIndex} onClick={() => onReference(index)} />)}
          </Group>
        </Grid.Col>
      </Grid>
      <Box ref={galleryEndRef} className="queue-gallery-scroll-anchor" aria-hidden="true" />
    </Stack>
  );
}

function FocusedImage({ title, src, zoom }) {
  return (
    <Card withBorder radius="md" className="queue-focused-stage">
      <Text fw={800} mb="sm">{title}</Text>
      {src ? <Box className="queue-focused-image"><Image src={mediaUrl(src)} alt={title} fit="contain" style={{ transform: `scale(${zoom})` }} /></Box> : <EmptyCard text="No reference image." />}
    </Card>
  );
}

function photoCountLabel(count) {
  return count === 1 ? "1 photo" : `${count} photos`;
}
