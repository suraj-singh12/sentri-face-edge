import { useRef, useState } from "react";
import { Alert, Button, FileButton, Group, Modal, Stack, Text } from "@mantine/core";
import { IconAlertTriangle, IconPhotoPlus } from "@tabler/icons-react";
import { mediaUrl, plural } from "../utils.js";
import { PhotoPreparation } from "./PhotoPreparation.jsx";
import { ConfirmDialog } from "./ConfirmDialog.jsx";

export function AttachMediaButton({ opened, onOpen, onClose, origin, active = true, detail, disabled, onError, onPrepare, onReview, onCancelDraft, onCancelProcessing, progress }) {
  const cancelButton = useRef(null);
  const resumePreview = useRef(false);
  const [jobId, setJobId] = useState(null);
  const [preview, setPreview] = useState(null);
  const [confirmCancel, setConfirmCancel] = useState(false);
  const [working, setWorking] = useState(false);
  const [error, setError] = useState("");
  const usable = preview?.media.filter(item => !item.excluded && !item.finalized_encounter) || [];
  const leftOut = preview?.media.filter(item => item.excluded || item.finalized_encounter) || [];
  const currentProgress = jobId && progress?.jobId === jobId ? progress : null;
  const context = [detail.occasion || "Unnamed Event", detail.event_details?.date, detail.location].filter(Boolean).join(" · ");
  const close = () => {
    onClose();
    setPreview(null);
    setConfirmCancel(false);
    setError("");
  };
  const choose = async files => {
    if (!files.length) return;
    const id = crypto.randomUUID();
    setJobId(id);
    setError("");
    try {
      const prepared = await onPrepare(detail, files, id);
      setPreview(prepared || null);
      if (!prepared) close();
    } catch (failure) {
      close();
      onError(failure.message);
    } finally {
      setJobId(null);
    }
  };
  const cancelDraft = async () => {
    await onCancelDraft(preview);
    close();
  };
  const act = async action => {
    setWorking(true);
    setError("");
    try { await action(); }
    catch (failure) { setError(failure.message); }
    finally { setWorking(false); }
  };
  const dismiss = () => {
    if (jobId || working) return;
    if (preview && usable.length) setConfirmCancel(true);
    else if (preview) void act(cancelDraft);
    else close();
  };
  let title = "Add photos to this Event";
  if (jobId) title = "Preparing photos";
  else if (preview) title = usable.length ? plural(preview.media.length, "photo") + " chosen" : "No new photos to add";
  return <>
    <Button variant="default" leftSection={<IconPhotoPlus size={15} />} disabled={disabled} onClick={onOpen}>Attach Media</Button>
    <Modal opened={active && opened && !confirmCancel} centered size={560} title={title} onClose={dismiss}
      classNames={{ overlay: "review-sheet-overlay", content: "review-sheet" }} closeOnClickOutside={false} closeOnEscape={!jobId && !working}
      returnFocus={false}
      onEnterTransitionEnd={() => {
        if (resumePreview.current) cancelButton.current?.focus();
        resumePreview.current = false;
      }}
      onExitTransitionEnd={() => { if (active && !opened) origin.current?.focus(); }}
      closeButtonProps={{ "aria-label": "Close attachment", disabled: Boolean(jobId || working) }}>
      <Stack gap="md" className="event-operation-sheet">
        <Text size="sm" c="dimmed">Adding to {context}</Text>
        {jobId ? <PhotoPreparation progress={currentProgress} onCancel={() => act(onCancelProcessing)} /> : preview ? <>
          {!usable.length && <Alert icon={<IconAlertTriangle size={18} />} color="yellow">No new media to attach. Choose different photos or cancel.</Alert>}
          <div className="attachment-photos">{[...usable, ...leftOut].map((item, index) => {
            const previous = item.finalized_encounter;
            const excluded = Boolean(previous || item.excluded);
            let reason = plural(item.face_count || 0, "face") + " found · will be reviewed";
            if (previous) reason = previous.observation_id === detail.observation_id ? "This exact photo is already attached to this Event." : "This exact photo belongs to another finished Event.";
            else if (item.excluded) reason = "Left out of this attachment.";
            return <div key={item.media_id} className="attachment-photo">
              <img src={mediaUrl(item.media_path)} alt="" />
              <div><strong>{item.name || "Photo " + (index + 1)}</strong><Text size="xs" c="dimmed">{reason}</Text></div>
              <span className="attachment-status" data-excluded={excluded}>{excluded ? "Left out" : "New"}</span>
            </div>;
          })}</div>
          {!!usable.length && <Text size="sm" c="dimmed">Review the new faces and their relationships. The photos are added when you finish.</Text>}
          <Group justify="flex-end">
            <Button ref={cancelButton} variant="default" disabled={working} onClick={dismiss}>Cancel</Button>
            {usable.length ? <Button disabled={working} onClick={() => act(async () => { await onReview(preview.session_id); close(); })}>Review faces</Button>
              : <Button disabled={working} onClick={() => act(async () => { await onCancelDraft(preview); setPreview(null); })}>Choose different photos…</Button>}
          </Group>
        </> : <>
          <Text size="sm">Choose more photos taken at this Event. Exact photos that already belong to a finished Event are left out automatically.</Text>
          <Group justify="flex-end"><Button variant="default" onClick={close}>Cancel</Button>
            <FileButton multiple accept="image/*" onChange={choose}>{props => <Button {...props}>Choose photos…</Button>}</FileButton>
          </Group>
        </>}
        {error && <Alert color="red" role="alert">{error}</Alert>}
      </Stack>
    </Modal>
    <ConfirmDialog opened={active && confirmCancel} title={"Cancel attaching " + plural(usable.length, "photo") + "?"}
      message="The pending photos will be removed from this draft. The saved Event stays as it is."
      actionLabel="Cancel attachment" cancelLabel="Keep going" onConfirm={cancelDraft}
      returnFocus={false} onExitTransitionEnd={() => { if (active && !opened) origin.current?.focus(); }}
      onClose={() => { resumePreview.current = true; setConfirmCancel(false); }} />
  </>;
}
