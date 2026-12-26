import { useEffect, useRef, useState } from "react";
import { ActionIcon, Box, Button, Group, MantineProvider, Modal, PasswordInput, Stack, Text, Title, Tooltip, useComputedColorScheme, useMantineColorScheme } from "@mantine/core";
import { IconAlertTriangle, IconChevronLeft, IconChevronRight, IconMoon, IconSearch, IconSun } from "@tabler/icons-react";

import { useMediaQuery } from "@mantine/hooks";
import { ShellNotifications } from "./components/ShellNotifications.jsx";
import { ShellSidebar } from "./components/ShellSidebar.jsx";
import { usePersistentState } from "./hooks/usePersistentState.js";
import { AuthGate } from "./components/AuthGate.jsx";
import { ConfirmDialog } from "./components/ConfirmDialog.jsx";
import { DraftRecoveryGate } from "./components/DraftRecoveryGate.jsx";
import { FindPalette } from "./components/FindPalette.jsx";
import { ToastStack } from "./components/ToastStack.jsx";
import { ModelGate } from "./components/ModelGate.jsx";
import { RecoveryGate } from "./components/RecoveryGate.jsx";
import { RestoreBackupDialog } from "./components/RestoreBackupDialog.jsx";
import { VIEWS } from "./constants.js";
import { sentriFaceTheme } from "./theme.js";
import { useSentriFaceController } from "./hooks/useSentriFaceController.js";
import { FormDraftContext, ProductProfileContext } from "./hooks/useProductProfile.js";
import { useLicenseController } from "./hooks/useLicenseController.js";
import { backupLabel, backupReminderDue, formatBackupDateTime, tabLabel } from "./utils.js";
import { worldEventReturnTarget } from "./utils/world.js";
import { DebugView } from "./views/DebugView.jsx";
import { EventsView } from "./views/EventsView.jsx";
import { PeopleView } from "./views/PeopleView.jsx";
import { QueueView } from "./views/QueueView.jsx";
import { RecognizeView } from "./views/RecognizeView.jsx";
import { WorldModeControl, WorldWorkspace } from "./views/WorldWorkspace.jsx";

function ShellNotice({ color, title, children, action }) {
  return (
    <Box role="alert" className="shell-notice" data-color={color}>
      <IconAlertTriangle className="shell-notice-icon" size={16} aria-hidden="true" />
      <Text component="div" size="xs" className="shell-notice-copy">
        <Text component="span" inherit fw={700}>{title}</Text>
        <Text component="span" inherit c="dimmed"> — {children}</Text>
      </Text>
      {action}
    </Box>
  );
}

export default function SentriFaceApp() {
  return (
    <MantineProvider
      defaultColorScheme="light"
      theme={sentriFaceTheme}
    >
      <ToastStack />
      <AuthGate>{(auth) => (
        <ModelGate user={auth.user} logout={auth.logout}>
          <RecoveryGate user={auth.user} logout={auth.logout}>
            <DraftRecoveryGate user={auth.user}>
              <SentriFaceShell {...auth} />
            </DraftRecoveryGate>
          </RecoveryGate>
        </ModelGate>
      )}</AuthGate>
    </MantineProvider>
  );
}

function RetainedWorkspace({ name, active, children }) {
  const [visited, setVisited] = useState(active);
  useEffect(() => { if (active) setVisited(true); }, [active]);
  if (!active && !visited) return null;
  return <div className="shell-retained-workspace" data-workspace={name} hidden={!active}>{children}</div>;
}

function SentriFaceShell(props) {
  const license = useLicenseController();
  if (license.loading && !license.status) return <Text p="md" role="status">Checking the license…</Text>;
  const rankCountry = Boolean(license.status?.rank_country);
  const policy = !license.status || (license.status.enforced && !license.status.licensed)
    ? "restricted" : rankCountry ? "defence" : "civilian";
  return <ProductProfileContext.Provider value={rankCountry}>
    <FormDraftContext.Provider value={props.draftPublicKey}>
      <LicensedWorkspace key={[policy, props.user.user_id, props.user.capabilities.includes("add")].join("/")} {...props} license={license} />
    </FormDraftContext.Provider>
  </ProductProfileContext.Provider>;
}

function LicensedWorkspace({ user, logout, lock, changePassword, license }) {
  const { state, refs, actions } = useSentriFaceController({
    capabilities: user?.capabilities || [],
    queueLicensed: Boolean(license.status && (!license.status.enforced || license.status.licensed)),
  });
  const { guarded } = actions;
  const { setColorScheme } = useMantineColorScheme();
  const computedColorScheme = useComputedColorScheme("light", { getInitialValueInEffect: true });
  const nextColorScheme = computedColorScheme === "dark" ? "light" : "dark";
  const capabilities = new Set(user?.capabilities || []);
  const can = (capability) => capabilities.has(capability);
  const licenseRestricted = !license.status || Boolean(license.status.enforced && !license.status.licensed);
  const visibleViews = (licenseRestricted ? ["debug"] : VIEWS)
    .filter((view) => view !== "queue" || can("add"));
  const selectedView = visibleViews.includes(state.activeView) ? state.activeView : visibleViews[0];
  const compactWindow = useMediaQuery("(max-width: 999px)");
  const [collapsePreference, setCollapsePreference] = usePersistentState("sentriface.sidebarCollapsed", null);
  const collapsed = collapsePreference ?? compactWindow;
  const accountRef = useRef(null);
  const passwordReturnFocus = useRef(null);
  const mainRef = useRef(null);
  const [profileToolbar, setProfileToolbar] = useState(null);
  const [peopleToolbar, setPeopleToolbar] = useState(null);
  const [peopleCollection, setPeopleCollection] = useState("all");
  const [returnTrail, setReturnTrail] = useState([]);
  const [forwardTrail, setForwardTrail] = useState([]);
  const [eventsRestore, setEventsRestore] = useState(null);
  const eventsNavigation = useRef(null);
  const findButton = useRef(null);
  const [findOpen, setFindOpen] = useState(false);
  const [worldFocusRequest, setWorldFocusRequest] = useState(null);
  const [worldProofReturn, setWorldProofReturn] = useState(null);
  const navigationGeneration = useRef(0);
  const captureOrigin = (entryProfileId = null, verifyWorld = null, contextualReturn = false) => ({
    peopleContext: selectedView === "people" ? { person: state.peopleGallery?.person, history: state.peopleProfileHistory, image: state.peopleGalleryImage } : null,
    peopleCollection,
    view: selectedView, scroll: mainRef.current?.scrollTop || 0,
    observationId: selectedView === "encounters" ? state.encounterDetail?.observation_id : null,
    eventFilters: selectedView === "encounters" ? eventsNavigation.current : null,
    focus: document.activeElement?.closest(".find-palette") ? findButton.current : document.activeElement,
    entryProfileId,
    verifyWorld,
    contextualReturn,
  });
  const traverseHistory = guarded(async (forward = false) => {
    const generation = ++navigationGeneration.current;
    const previous = (forward ? forwardTrail : returnTrail).at(-1);
    if (!previous || !visibleViews.includes(previous.view)) return;
    const origin = forward ? captureOrigin(previous.backEntryProfileId, previous.backVerifyWorld, previous.backContextualReturn) : {
      ...captureOrigin(), backEntryProfileId: previous.entryProfileId, backVerifyWorld: previous.verifyWorld,
      backContextualReturn: previous.contextualReturn,
    };
    if (previous.verifyWorld) await previous.verifyWorld(() => generation === navigationGeneration.current);
    if (previous.observationId && !await actions.loadEncounterDetail(previous.observationId)) return;
    if (previous.eventFilters && previous.eventFilters !== eventsNavigation.current) {
      const { applied, pageCursors } = previous.eventFilters;
      if (!await actions.loadEncounters({ ...applied, cursor: pageCursors.at(-1) })) return;
    }
    if (previous.peopleContext && !await actions.restorePeopleContext(
      previous.peopleContext, () => generation === navigationGeneration.current,
    )) return;
    if (generation !== navigationGeneration.current) return;
    if (previous.view === "encounters") {
      if (!previous.observationId) actions.closeEncounterDetail();
      if (previous.eventFilters) setEventsRestore({ ...previous.eventFilters });
    }
    if (previous.view === "people") setPeopleCollection(previous.peopleCollection);
    const [remove, append] = forward ? [setForwardTrail, setReturnTrail] : [setReturnTrail, setForwardTrail];
    remove(current => current.slice(0, -1));
    append(current => [...current, origin]);
    if (previous.worldEventOrigin) {
      let pending = true;
      const request = {
        key: previous.worldEventOrigin,
        isCurrent: () => pending && generation === navigationGeneration.current,
        finish: () => {
          pending = false;
          setWorldProofReturn(current => current === request ? null : current);
        },
      };
      setWorldProofReturn(request);
    } else {
      setWorldProofReturn(null);
    }
    actions.setActiveView(previous.view);
    requestAnimationFrame(() => requestAnimationFrame(() => {
      if (generation !== navigationGeneration.current) return;
      if (mainRef.current) mainRef.current.scrollTop = previous.scroll;
      const visible = node => node?.isConnected && !node.closest("[hidden], [inert]") && node.getClientRects().length;
      const target = previous.worldEventOrigin
        ? worldEventReturnTarget(document, previous.worldEventOrigin)
        : visible(previous.focus) ? previous.focus : null;
      if (target) {
        target.focus({ preventScroll: true });
      } else if (previous.view === "world") {
        const findVisible = selector => Array.from(document.querySelectorAll(selector)).find(visible);
        const fallback = findVisible(".world-proof-body") || findVisible("[data-world-return-notice]");
        fallback?.focus({ preventScroll: true });
      }
    }));
  });
  const returnToOrigin = () => traverseHistory();
  const appendOrigin = origin => {
    setReturnTrail(current => [...current.slice(-29), origin]);
    setForwardTrail([]);
  };
  const retainOrigin = (entryProfileId = null, verifyWorld = null, contextualReturn = false) => {
    appendOrigin(captureOrigin(entryProfileId, verifyWorld, contextualReturn));
  };
  const profileReturnsToOrigin = returnTrail.at(-1)?.entryProfileId === state.peopleGallery?.person?.person_id && Boolean(state.peopleGallery);
  const historyBackLabel = returnTrail.at(-1)?.contextualReturn && !profileReturnsToOrigin
    ? `Back to ${tabLabel(returnTrail.at(-1).view)}` : "Back";
  const selectView = view => {
    actions.setActiveView(view);
    if (mainRef.current) mainRef.current.scrollTop = 0;
  };
  const navigate = view => {
    ++navigationGeneration.current;
    if (view !== selectedView || (view === "people" && state.peopleGallery)) retainOrigin();
    setWorldFocusRequest(null);
    // Issue #122 A9: People in the sidebar returns to the list (as in r4), also from the Connections graph.
    if (view === "people") { actions.closePersonGraph(); actions.peopleBack({ clear: true }); setPeopleCollection("all"); }
    selectView(view);
  };
  const [passwordOpen, setPasswordOpen] = useState(false);
  const [passwordError, setPasswordError] = useState("");
  const [currentPassword, setCurrentPassword] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [notificationsOpen, setNotificationsOpen] = useState(false);
  const canFind = Boolean(license.status && !licenseRestricted && can("view"));
  const openFind = () => {
    if (!canFind || passwordOpen || state.backupModalOpen) return false;
    const dialogs = document.querySelectorAll('[role="dialog"][aria-modal="true"]');
    if (Array.from(dialogs).some(dialog => dialog.getClientRects().length && getComputedStyle(dialog).visibility === "visible")) return false;
    setNotificationsOpen(false);
    setFindOpen(true);
    return true;
  };
  useEffect(() => {
    if (!canFind || findOpen) return undefined;
    const shortcut = event => {
      if (!event.defaultPrevented && !event.repeat && !event.isComposing && event.code === "Space"
        && event.ctrlKey && !event.metaKey && !event.altKey && !event.shiftKey && openFind()) event.preventDefault();
    };
    window.addEventListener("keydown", shortcut);
    return () => window.removeEventListener("keydown", shortcut);
  }, [canFind, findOpen, passwordOpen, state.backupModalOpen]);
  const canBackups = can("backups");
  const showBackupReminder = canBackups && !licenseRestricted && backupReminderDue(state.lastDataChange, state.backups);
  const canOpenSettings = visibleViews.includes("debug");
  const showRecoveryWarning = canBackups && state.profile?.recovery_readiness && !state.profile.recovery_readiness?.ready;
  // The server reports a simulated profile only for unenforced source development (#242).
  const developmentProfile = !license.status?.enforced && { civilian: "Civilian", defence: "Defence" }[license.status?.development_profile];
  const shellNotifications = [
    showRecoveryWarning ? { id: "safety-copy", color: "red", title: "Your safety copy needs attention", body: "Your latest external backup is unavailable. The owner can check it in Settings.", actionLabel: "Settings", action: canOpenSettings ? () => navigate("debug") : null } : null,
    showBackupReminder ? { id: "backup", color: "blue", title: "Backup recommended", body: "You have changes since your last backup.", actionLabel: "Back up", action: actions.requestBackup } : null,
    state.profile?.runtime === "dev" ? { id: "demo", color: "yellow", title: "Demo mode", body: "Results are simulated for testing and are not real face matches." } : null,
    developmentProfile ? { id: "development-profile", color: "gray", title: `${developmentProfile} development profile`, body: "Simulated for source development. No license is active." } : null,
    state.profile?.model_usage?.research_only ? { id: "model", color: "orange", title: "Non-commercial research use", body: "The selected recognition files are not approved here for business or paid use." } : null,
    state.profile?.index?.degraded_reason ? { id: "compatibility", color: "yellow", title: "Compatibility mode", body: "Face search is still available, but may be slower than usual." } : null,
  ].filter(Boolean);
  const { loadBackups } = actions;
  useEffect(() => {
    if (!canBackups) return undefined;
    const refreshBackups = () => loadBackups({ silent: true, background: true }).catch(() => {});
    refreshBackups();
    const timer = window.setInterval(refreshBackups, 120000);
    return () => window.clearInterval(timer);
  }, [canBackups, loadBackups]);
  useEffect(() => {
    if (notificationsOpen && canBackups) loadBackups({ silent: true }).catch(() => {});
  }, [notificationsOpen, canBackups, loadBackups]);
  useEffect(() => {
    if (license.status && licenseRestricted && state.activeView !== "debug") actions.setActiveView("debug");
  }, [actions, license.status, licenseRestricted, state.activeView]);
  const openReviewPerson = guarded(async (id, verifyWorld, remember = false) => {
    const generation = ++navigationGeneration.current;
    const opened = await actions.peopleOpen(id, {
      keepHistory: selectedView === "people" || returnTrail.some(entry => entry.view === "people"),
      isCurrent: () => generation === navigationGeneration.current,
    });
    if (!opened || generation !== navigationGeneration.current) return;
    actions.closePersonGraph();
    if (selectedView !== "people" || remember) retainOrigin(opened.person.person_id, selectedView === "world" ? verifyWorld : null, !remember);
    selectView("people");
  });
  const openSavedEvent = guarded(async (id, verifyWorld, remember = false, trigger = null) => {
    const generation = ++navigationGeneration.current;
    const worldOrigin = selectedView === "world" ? captureOrigin(null, verifyWorld, !remember) : null;
    if (worldOrigin && trigger) {
      worldOrigin.focus = trigger;
      worldOrigin.worldEventOrigin = trigger.dataset.worldEventOrigin;
    }
    const detail = await actions.loadEncounterDetail(id);
    if (!detail?.observation_id) return;
    if (generation !== navigationGeneration.current) return;
    if (worldOrigin) appendOrigin(worldOrigin);
    else if (selectedView !== "encounters" || remember) retainOrigin(null, null, !remember);
    selectView("encounters");
    return detail;
  });
  const chooseFindResult = guarded(async item => {
    if (item.kind === "destination") return navigate(item.id);
    if (item.kind === "person") return openReviewPerson(item.id, null, true);
    if (item.kind === "event") return openSavedEvent(item.id, null, true);
    const generation = ++navigationGeneration.current;
    const filters = { location: item.id };
    if (!await actions.loadEncounters(filters) || generation !== navigationGeneration.current) return;
    retainOrigin();
    actions.closeEncounterDetail();
    setEventsRestore({ filters, applied: filters, pageCursors: [""] });
    selectView("encounters");
  });
  const showInWorld = person => {
    retainOrigin(null, null, true);
    setWorldFocusRequest({ mode: state.worldMode, personId: person.canonical_person_id || person.person_id, id: crypto.randomUUID() });
    selectView("world");
  };
  const submitPassword = guarded(async () => {
    setPasswordError("");
    try {
      await changePassword(currentPassword, newPassword);
    } catch (error) {
      setPasswordError(error.message || "Password change failed");
      throw error;
    }
    setPasswordOpen(false);
    setCurrentPassword("");
    setNewPassword("");
    setConfirmPassword("");
  });

  return (
    <div className="sentriface-shell" data-collapsed={Boolean(collapsed)}>
      <ShellSidebar
        visibleViews={visibleViews}
        selectedView={selectedView}
        onNavigate={navigate}
        peopleCollection={peopleCollection}
        onPeopleCollection={value => { navigate("people"); setPeopleCollection(value); }}
        people={state.people}
        peopleCounts={state.peopleCounts}
        archivedPeople={state.archivedPeople}
        removedFaceCount={state.deletedFaces.length}
        canDestroy={can("destroy")}
        collapsed={collapsed}
        onToggle={() => setCollapsePreference(!collapsed)}
        backupAttention={showRecoveryWarning || showBackupReminder}
        unresolvedFaceCount={state.unresolvedFaceCount}
        user={user}
        accountRef={accountRef}
        onChangePassword={() => { setPasswordError(""); setPasswordOpen(true); }}
        onLogout={logout}
      />
      <header className="shell-toolbar">
        {!licenseRestricted && <Group gap={0} wrap="nowrap" className="shell-history">
          <ActionIcon variant="subtle" onClick={returnToOrigin} disabled={!returnTrail.length}
            aria-label={historyBackLabel}
            title={historyBackLabel}><IconChevronLeft size={17} /></ActionIcon>
          <ActionIcon variant="subtle" onClick={() => traverseHistory(true)} disabled={!forwardTrail.length} aria-label="Forward" title="Forward"><IconChevronRight size={17} /></ActionIcon>
        </Group>}
        {selectedView === "people" && state.peopleGallery && !state.personGraph?.active
          ? <div ref={setProfileToolbar} className="shell-profile-toolbar" />
          : <>
            <Title order={1}>{tabLabel(selectedView)}</Title>
            {selectedView === "people" && !state.personGraph?.active && <div ref={setPeopleToolbar} className="shell-people-toolbar" />}
          </>}
        {selectedView === "world" && <WorldModeControl mode={state.worldMode} onMode={actions.setWorldMode} />}
        <div className="shell-actions">
          {canFind && <Button ref={findButton} size="compact-sm" variant="default" className="shell-find"
            aria-label="Find" aria-haspopup="dialog" aria-keyshortcuts="Control+Space" title="Find (Ctrl+Space)" onClick={openFind}>
            <IconSearch size={15} aria-hidden="true" /><span>Find</span><kbd>Ctrl+Space</kbd>
          </Button>}
          <Tooltip floatingStrategy="fixed" label={`Switch to ${nextColorScheme} mode`}>
            <ActionIcon
              variant="subtle"
              size={36}
              onClick={() => setColorScheme(nextColorScheme)}
              aria-label={`Switch to ${nextColorScheme} mode`}
            >
              {computedColorScheme === "dark" ? <IconSun size={18} /> : <IconMoon size={18} />}
            </ActionIcon>
          </Tooltip>
          <ShellNotifications notices={shellNotifications} opened={notificationsOpen} onChange={setNotificationsOpen} />
        </div>
      </header>
      {canFind && <FindPalette opened={findOpen} onClose={() => setFindOpen(false)} onChoose={chooseFindResult}
        search={actions.find} views={visibleViews} />}
      <main ref={mainRef} className="shell-main" data-world-active={selectedView === "world" || undefined} data-settings-active={selectedView === "debug" || undefined} data-graph-active={(selectedView === "people" && state.personGraph?.active) || undefined} aria-label={tabLabel(selectedView)}>
        {state.connectionError && (
          <div className="shell-notices">
            <ShellNotice color="red" title="SentriFace is not responding"
              action={<Button variant="subtle" color="red" size="compact-xs" loading={state.refreshing}
                onClick={guarded(actions.reloadAppData)}>Retry</Button>}>
              Make sure SentriFace is still running, then try again.
            </ShellNotice>
          </div>
        )}
        <RetainedWorkspace name="recognize" active={selectedView === "recognize"}>
          <RecognizeView
            active={selectedView === "recognize"}
            people={state.people}
            canAdd={can("add")}
            recognizeFileRef={refs.recognizeFileRef}
            unresolvedFaceCount={state.unresolvedFaceCount}
            onOpenQueue={() => navigate("queue")}
            onOpenProfile={openReviewPerson}
            recognition={state.recognition}
            checkingPhoto={state.checkingPhoto}
            onCancelCheck={actions.cancelPhotoCheck}
            completion={state.recognitionCompletion}
            onDismissReceipt={actions.dismissRecognitionReceipt} onOpenEvent={openSavedEvent}
            selectedFaceIndex={state.selectedRecognitionFace}
            recognitionGallery={state.recognitionGallery}
            recognitionGalleryImage={state.recognitionGalleryImage}
            recognitionAcceptedFaces={state.recognitionAcceptedFaces}
            recognitionFaceDecisions={state.recognitionFaceDecisions}
            recognitionReviewReady={state.recognitionReviewReady}
            recognitionFollowup={state.recognitionFollowup}
            recognitionFollowupDone={state.recognitionFollowupDone}
            proofOnlyDuplicateCandidates={state.recognitionProofOnlyDuplicateCandidates}
            targetPerson={state.recognitionTargetPerson}
            qualityOnly={state.recognitionQualityOnly}
            onQualityOnlyChange={actions.setRecognitionQualityOnly}
            eventDraft={state.recognitionEventDraft}
            onEventChange={actions.updateRecognitionEvent}
            onEventStart={actions.beginRecognitionEvent}
            onEventConfirm={guarded(actions.confirmRecognitionEvent)}
            onEditEvent={actions.confirmRecognitionEvent}
            onReviewIdentities={guarded(actions.reviewRecognitionIdentities)}
            onReopenIdentities={actions.reopenRecognitionIdentities}
            onEditFace={actions.editRecognitionFace}
            onDecideRelation={actions.decideRecognitionRelation}
            onRecognizeFile={guarded(actions.recognizeLoadedImage)}
            onLoadAnother={() => refs.recognizeFileRef.current?.click()}
            onSelectFace={actions.selectRecognitionFace}
            onAccept={guarded(actions.recognitionAccept)}
            onEnrollTarget={guarded(actions.enrollTargetFace)}
            onNew={guarded(actions.recognitionNew)}
            onSelectExisting={actions.recognitionSelectExisting}
            onSkip={guarded(actions.skipRecognitionFace)}
            onDiscard={guarded(actions.discardRecognitionFace)}
            onComplete={actions.completeRecognitionReview}
            onClear={actions.recognitionClear}
            onClearResult={guarded(actions.recognitionClear)}
            onGallery={guarded(actions.openRecognitionGallery)}
            onGalleryImage={actions.setRecognitionGalleryImage}
            onGalleryBack={actions.recognitionGalleryBack}
            onLoadPeopleCandidates={guarded(actions.loadRecognitionPeopleCandidates)}
            onFollowupChange={actions.updateRecognitionFollowup}
            onFollowupSubmit={guarded(actions.confirmRecognitionFollowup)}
            onUseProofOnlyDuplicate={actions.useProofOnlyDuplicatePerson}
            onCreateAfterProofOnlyCheck={guarded(actions.createAfterProofOnlyDuplicateCheck)}
            onDismissProofOnlyCheck={actions.dismissRecognitionProofOnlyCheck}
            onFollowupClear={actions.clearRecognitionFollowupForm}
            onCancelTarget={guarded(actions.cancelExistingPersonEnrollment)}
          />
        </RetainedWorkspace>

        <RetainedWorkspace name="queue" active={selectedView === "queue"}>
          <QueueView
            active={selectedView === "queue"}
            people={state.people}
            completion={state.queueCompletion} onDismissReceipt={actions.dismissQueueReceipt}
            onOpenProfile={openReviewPerson}
            queueSessions={state.queueSessions}
            recentReviews={state.recentReviews}
            onPreview={actions.previewQueueSession}
            queueGroups={state.queueGroups}
            encounterMedia={state.queueEncounterMedia}
            encounterReviews={state.queueEncounterReviews}
            attachment={state.queueAttachment}
            onRetryAttachment={guarded(actions.retryQueueAttachment)}
            onCancelAttachment={actions.cancelQueueAttachment}
            activeEncounter={state.queueActiveEncounter}
            visibleQueueGroups={state.queueVisibleGroups}
            queueSessionId={state.queueSessionId}
            queueLoadedSessionId={state.queueLoadedSessionId}
            queueLoadFailure={state.queueLoadFailure}
            queueProgress={state.queueProgress}
            queueSelectedGroup={state.queueSelectedGroup}
            queueSelectedFaces={state.queueSelectedFaces}
            queueAccepted={state.queueAccepted}
            queueFollowup={state.queueFollowup}
            queueFollowupDone={state.queueFollowupDone}
            queueDecisionPending={state.queueDecisionPending}
            proofOnlyDuplicateCandidates={state.queueProofOnlyDuplicateCandidates}
            queueGallery={state.queueGallery}
            queueGalleryImage={state.queueGalleryImage}
            queueReviewStats={state.queueReviewStats}
            qualityOnly={state.queueQualityOnly}
            onQualityOnlyChange={guarded(actions.setQueueQualityOnly)}
            eventDetails={state.queueEvent}
            eventDraft={state.queueEventDraft}
            onEventChange={actions.updateQueueEvent}
            onEventConfirm={actions.confirmQueueEvent}
            onPlanEncounters={actions.planQueueEncounters}
            grouping={state.queueGrouping}
            onLoadGrouping={actions.loadQueueGrouping}
            onMediaExcluded={guarded(actions.setQueueMediaExcluded)}
            onCompleteIdentities={guarded(actions.completeQueueIdentities)}
            onDecideRelation={actions.decideQueueRelation}
            onReopenIdentities={actions.reopenQueueIdentities}
            onEditFace={actions.editQueueFace}
            onOpenEvent={openSavedEvent}
            onCompleteEncounter={async () => {
              const result = await actions.completeQueueEncounter();
              if (state.queueActiveEncounter?.target_observation_id) await openSavedEvent(result.observation_id);
            }}
            onDiscardPhoto={actions.discardQueuePhoto}
            onDiscardEncounter={guarded(actions.discardQueueEncounter)}
            onFiles={guarded((files) => actions.scanQueueFiles(Array.from(files || [])))}
            onFolder={guarded((files) => actions.scanQueueFiles(Array.from(files || [])))}
            onDrop={guarded(actions.queueDrop)}
            onCancelProcessing={actions.cancelQueueProcessing}
            onRefresh={guarded(() => actions.loadQueueSessions(state.queueSessionId))}
            onSelectSession={guarded(actions.selectQueueSession)}
            onDiscardSession={actions.discardQueueSession}
            onOpenGroup={actions.openQueueGroup}
            onToggleFace={actions.toggleQueueFace}
            onSelectAllFaces={actions.selectAllQueueFaces}
            onClearFaces={actions.clearQueueFaces}
            onAcceptExisting={guarded(actions.queueAcceptExisting)}
            onNewPerson={guarded(actions.queueNewPerson)}
            onSelectExisting={actions.queueSelectExisting}
            onDiscard={guarded(actions.queueDiscard)}
            onDiscardGroup={actions.discardQueueGroup}
            onSkip={guarded(actions.queueSkipGroup)}
            onResumeSkipped={guarded(actions.queueResumeSkipped)}
            onRejectSuggestedMatch={guarded(actions.queueRejectSuggestedMatch)}
            onViewPeople={() => navigate("people")}
            onLoadPeopleCandidates={guarded(actions.loadQueuePeopleCandidates)}
            onFollowupChange={actions.updateQueueFollowup}
            onFollowupSubmit={guarded(actions.confirmQueueFollowup)}
            onUseProofOnlyDuplicate={actions.useQueueProofOnlyDuplicatePerson}
            onCreateAfterProofOnlyCheck={guarded(actions.createQueueAfterProofOnlyDuplicateCheck)}
            onDismissProofOnlyCheck={actions.dismissQueueProofOnlyCheck}
            onFollowupClear={actions.clearQueueFollowupForm}
            onGallery={guarded(actions.openQueueGallery)}
            onGalleryImage={actions.setQueueGalleryImage}
            onGalleryBack={actions.queueGalleryBack}
            onBack={actions.closeQueueReview}
          />
        </RetainedWorkspace>

        <RetainedWorkspace name="people" active={selectedView === "people"}>
          <PeopleView
            active={selectedView === "people"}
            profileToolbar={profileToolbar}
            peopleToolbar={peopleToolbar}
            onAddFromPhoto={() => navigate("recognize")}
            backLabel={profileReturnsToOrigin ? `Back to ${tabLabel(returnTrail.at(-1).view)}` : "Back to People"}
            collection={peopleCollection}
            onCollection={setPeopleCollection}
            peopleProfileHistory={state.peopleProfileHistory}
            canEdit={can("add")}
            canDestroy={can("destroy")}
            people={state.people}
            archivedPeople={state.archivedPeople}
            peopleReadModel={state.peopleReadModel}
            deletedFaces={state.deletedFaces}
            peopleGallery={state.peopleGallery}
            peopleGalleryImage={state.peopleGalleryImage}
            personGraph={state.personGraph}
            onRefresh={guarded(() => actions.refreshAll({ force: true }))}
            onPeopleRefresh={guarded(() => actions.loadPeople({ dedupe: false }))}
            onCopyId={guarded(actions.copyPeopleId)}
            onOpen={guarded(actions.peopleOpen)}
            onCreateIdentifiedPerson={guarded(actions.createIdentifiedPerson)}
            onOpenGraph={guarded(actions.openPersonGraph)}
            onOpenGraphNode={guarded(actions.openPersonGraphNode)}
            onRefreshGraph={guarded(actions.refreshPersonGraph)}
            onCloseGraph={actions.closePersonGraph}
            onImage={actions.setPeopleGalleryImage}
            onBack={profileReturnsToOrigin ? returnToOrigin : guarded(() => actions.peopleBack())}
            onSave={actions.savePeopleProfile}
            onSaveNotes={guarded(actions.savePersonNotes)}
            onQueryEncounters={actions.queryEncounters}
            onOpenEncounter={openSavedEvent}
            onShowInWorld={showInWorld}
            onCreateAssociation={actions.createManualAssociation}
            onRetireAssociation={actions.retireManualAssociation}
            referenceActions={{prepare: actions.referencePrepare, confirm: actions.referenceConfirm,
              cancel: actions.referenceCancel, lifecycle: actions.referenceLifecycle}}
            onFavorite={guarded(actions.setPeopleFavorite)}
            onSetRepresentative={guarded(actions.setRepresentativePhoto)}
            onArchive={actions.archivePerson}
            onRestore={actions.restorePerson}
            onDelete={actions.permanentlyDeletePerson}
            onPreviewMerge={actions.previewMergePeople}
            onMerge={actions.mergePeople}
            onPreviewMovePhoto={actions.previewPersonPhotoMove}
            onMovePhoto={actions.movePersonPhoto}
            onDeletePhoto={actions.deletePersonPhoto}
            onRestoreDeletedFace={actions.restoreDeletedFace}
            onPermanentlyDeleteFace={actions.permanentlyDeleteFace}
          />
        </RetainedWorkspace>

        <RetainedWorkspace name="world" active={selectedView === "world"}>
          <WorldWorkspace apiGet={actions.worldApiGet} active={selectedView === "world"} mode={state.worldMode} onMode={actions.setWorldMode} modeInHeader
            onOpenSavedEvent={openSavedEvent} onCloseProof={actions.closeWorldProof} onSetProofEntry={actions.setWorldProofEntry} onValidateRevision={actions.validateWorldRevision} onPrepareReturn={actions.prepareWorldReturn}
            focusRequest={worldFocusRequest} proofReturn={worldProofReturn}
            onOpenProfile={openReviewPerson}
            state={state.world}
            onRefresh={guarded(actions.refreshWorld)}
            onApplyScope={guarded(actions.applyWorldScope)}
            onCollection={guarded(actions.selectWorldCollection)}
            onNextPage={guarded(actions.nextWorldPage)}
            onPreviousPage={guarded(actions.previousWorldPage)}
            onFirstPage={guarded(actions.firstWorldPage)}
            onOpenCluster={guarded(actions.openWorldCluster)}
            onCloseCluster={actions.closeWorldCluster}
            onRefreshCluster={guarded(actions.refreshWorldCluster)}
            onClusterCollection={guarded(actions.selectWorldClusterCollection)}
            onNextClusterPage={guarded(actions.nextWorldClusterPage)}
            onOpenPerson={guarded(actions.openWorldPerson)}
            onClosePerson={actions.closeWorldPerson}
            onRefreshPerson={guarded(actions.refreshWorldPerson)}
            onPersonCollection={guarded(actions.selectWorldPersonCollection)}
            onNextPersonPage={guarded(actions.nextWorldPersonPage)}
            onOpenEvent={guarded(actions.openWorldEvent)}
            onCloseEvent={actions.closeWorldEvent}
            onRefreshEvent={guarded(actions.refreshWorldEvent)}
            onEventCollection={guarded(actions.selectWorldEventCollection)}
            onNextEventPage={guarded(actions.nextWorldEventPage)}
            onOpenEvidence={guarded(actions.openWorldEvidence)}
            onCloseEvidence={actions.closeWorldEvidence}
            onRefreshEvidence={guarded(actions.refreshWorldEvidence)}
            onEvidenceCollection={guarded(actions.selectWorldEvidenceCollection)}
            onNextEvidencePage={guarded(actions.nextWorldEvidencePage)}
            onValidateMediaOrigin={actions.validateWorldMediaOrigin}
          />
        </RetainedWorkspace>

        <RetainedWorkspace name="encounters" active={selectedView === "encounters"}>
          <EventsView
            onAddPhotos={() => navigate("queue")}
            onCheckPhoto={() => navigate("recognize")}
            active={selectedView === "encounters"}
            onOpenProfile={openReviewPerson}
            page={state.encounters}
            detail={state.encounterDetail}
            canAttach={can("add")}
            canCorrect={can("destroy")}
            onCorrect={actions.correctEncounter}
            onNoChanges={actions.notifyNoCorrectionChanges}
            attachMedia={{
              onPrepare: actions.prepareEncounterMedia, onReview: actions.reviewEncounterMedia,
              progress: state.queueProgress, onCancelProcessing: actions.cancelQueueProcessing,
              onCancelDraft: actions.cancelQueueAttachment,
            }}
            people={state.people}
            archivedPeople={state.archivedPeople}
            onQuery={actions.loadEncounters}
            peopleReady={state.peopleReadModel.contract_version === 1}
            loadFailed={Boolean(state.connectionError)}
            onOpen={actions.loadEncounterDetail}
            onClose={actions.closeEncounterDetail}
            navigationContext={eventsNavigation}
            restoreContext={eventsRestore}
          />
        </RetainedWorkspace>

        {selectedView === "debug" && (
          <DebugView
            capabilities={user.capabilities || []}
            currentUser={user}
            onChangePassword={(event) => {
              passwordReturnFocus.current = event.currentTarget;
              setPasswordError("");
              setPasswordOpen(true);
            }}
            onLock={lock}
            licenseRestricted={licenseRestricted}
            profile={state.profile}
            onRefreshProfile={guarded(() => actions.refreshAll({ includeProfile: true }))}
            onConfigureRecovery={can("recovery") ? actions.configureRecovery : undefined}
            events={state.events}
            backups={state.backups}
            backupsLoaded={state.backupsLoaded}
            backupCreating={state.backupCreating}
            backupImporting={state.backupImporting}
            onRefresh={guarded(actions.loadEvents)}
            onCreateBackup={guarded(actions.createBackup)}
            onDeleteBackup={actions.requestDeleteBackup}
            onImportBackup={actions.importBackup}
            onDownloadBackup={actions.downloadBackup}
            onRestoreBackup={actions.requestRestoreBackup}
            onExportSupportPackage={guarded(actions.downloadSupportPackage)}
            recovery={state.recovery}
            recoveryActions={actions.recovery}
            license={license}
          />
        )}
      </main>
      <ConfirmDialog
        opened={state.backupModalOpen}
        tone="safe"
        title="Create a backup?"
        message="Saves all people, photos and face data, then checks the backup is complete."
        actionLabel="Create backup"
        failureNote="Nothing changed."
        busy={state.backupCreating}
        onClose={actions.cancelBackup}
        onConfirm={actions.createBackup}
      />
      <ConfirmDialog
        opened={Boolean(state.duplicateImport)}
        tone="caution"
        title="Import a second copy?"
        message="This backup is already in your list. You can delete either copy later."
        item={backupItem(state.duplicateImport?.existing)}
        note={state.duplicateImport?.retentionRemoves?.length ? { tone: "caution", text: retentionWarning(state.duplicateImport) } : null}
        actionLabel="Import anyway"
        failureNote="Nothing was imported."
        busy={state.backupImporting}
        onClose={actions.cancelDuplicateImport}
        onConfirm={actions.confirmDuplicateImport}
      />
      <RestoreBackupDialog
        opened={Boolean(state.restoreBackupSelection)}
        item={backupItem(state.restoreBackupSelection)}
        busy={state.backupRestoring}
        onClose={actions.cancelRestoreBackup}
        onConfirm={actions.restoreBackup}
      />
      <ConfirmDialog
        opened={Boolean(state.backupDeleteTarget)}
        title="Delete this backup?"
        message={`The ${backupDeleteSummary(state.backupDeleteTarget)} is deleted from this computer. This can't be undone.`}
        note={backupDeleteNote(state.backupDeleteTarget)}
        typed="DELETE"
        actionLabel="Delete backup"
        failureNote="Nothing was deleted."
        onClose={actions.cancelDeleteBackup}
        onConfirm={actions.deleteBackup}
      />
      <Modal opened={passwordOpen} onClose={() => setPasswordOpen(false)} title="Change password" onExitTransitionEnd={() => {
        (passwordReturnFocus.current || accountRef.current)?.focus();
        passwordReturnFocus.current = null;
      }} centered>
        <Stack>
          <PasswordInput label="Current password" value={currentPassword} onChange={(event) => setCurrentPassword(event.currentTarget.value)} autoComplete="current-password" data-autofocus />
          <PasswordInput label="New password" description="At least 12 characters" value={newPassword} onChange={(event) => setNewPassword(event.currentTarget.value)} autoComplete="new-password" />
          <PasswordInput label="Confirm new password" value={confirmPassword} onChange={(event) => setConfirmPassword(event.currentTarget.value)} autoComplete="new-password" />
          {passwordError && <Text role="alert" c="red" size="sm">{passwordError}</Text>}
          {confirmPassword && newPassword !== confirmPassword ? <Text c="red" size="sm">Passwords do not match</Text> : null}
          <Group justify="flex-end"><Button variant="default" onClick={() => setPasswordOpen(false)}>Cancel</Button><Button disabled={newPassword.length < 12 || newPassword !== confirmPassword || !currentPassword} onClick={submitPassword}>Change password</Button></Group>
        </Stack>
      </Modal>
    </div>
  );
}

function backupDeleteSummary(backup) {
  if (!backup) return "backup";
  return backup.created_at ? `backup made ${formatBackupDateTime(backup.created_at)}` : "backup";
}

function backupItem(backup) {
  if (!backup) return null;
  return { name: backupLabel(backup), detail: backup.created_at ? formatBackupDateTime(backup.created_at) : "" };
}

function retentionWarning(duplicate) {
  const names = duplicate.retentionRemoves
    .map((backup) => [backupLabel(backup), backup.created_at ? formatBackupDateTime(backup.created_at) : ""].filter(Boolean).join(" · "))
    .join("; ");
  const full = duplicate.retentionLimit ? `The list is full (${duplicate.retentionLimit})` : "The list is full";
  return `${full}, so ${names} ${duplicate.retentionRemoves.length === 1 ? "is" : "are"} deleted.`;
}

function backupDeleteNote(target) {
  if (!target) return null;
  if (target.remainingRecovery === "usable") {
    return { tone: "caution", text: "Another backup passed verification. It may be empty or lack recent work. Check its date and contents before deleting this copy." };
  }
  return { tone: "danger", text: "Deleting this backup may leave no proven usable managed copy." };
}
