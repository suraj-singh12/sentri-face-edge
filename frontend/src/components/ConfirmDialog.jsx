import { useCallback, useEffect, useRef, useState } from "react";
import { Button, Group, Modal, Stack, Text, TextInput } from "@mantine/core";
import { IconAlertTriangle, IconChevronLeft, IconInfoCircle, IconShieldCheck } from "@tabler/icons-react";
import { SfNote, SfSheetSub } from "./R4Layout.jsx";

// r4 confirm() kinds: danger is the critical filled action, caution the restrained
// warning action (.btn.caution) and safe the accent primary action.
export const CONFIRM_TONE_COLORS = { danger: "red", caution: "caution", safe: "teal" };
const NOTE_TONES = { danger: "crit", caution: "warn", safe: "pos", neutral: "info" };

export function confirmButtonProps(tone) {
  if (tone === "caution") return { variant: "default", className: "sf-btn-caution" };
  // Two equal, explicit choices (r4 seg): neither is presented as the recommended action.
  if (tone === "choice") return { variant: "default" };
  return { color: CONFIRM_TONE_COLORS[tone] || "red" };
}

export function ConfirmNote({ tone = "neutral", children }) {
  const icon = tone === "safe" ? IconShieldCheck : tone === "neutral" ? IconInfoCircle : IconAlertTriangle;
  return <SfNote tone={NOTE_TONES[tone] || "info"} icon={icon}>{children}</SfNote>;
}

export function ConfirmItem({ name, detail }) {
  return (
    <div className="sf-confirm-item">
      <Text size="sm" fw={600}>{name}</Text>
      {detail ? <Text size="xs" c="dimmed">{detail}</Text> : null}
    </div>
  );
}

function ConfirmTitle({ tone, icon: Icon, children }) {
  const Glyph = Icon === null ? null : Icon || (tone === "danger" || tone === "caution" ? IconAlertTriangle : null);
  return (
    <span className="sf-confirm-title" data-tone={tone}>
      {Glyph ? <Glyph size={20} stroke={1.6} aria-hidden="true" /> : null}
      <span>{children}</span>
    </span>
  );
}

// Shared confirmation for destructive or important actions (#57).
// Closes with Cancel, Escape or ×; never on outside click. While onConfirm runs,
// every way out is locked and the dialog stays open until the result is known.
export function ConfirmDialog({
  opened,
  title,
  message,
  children,
  note,
  item,
  typed,
  tone = "danger",
  actionLabel,
  cancelLabel = "Cancel",
  onConfirm,
  onClose,
  onCancel,
  onBack,
  onExitTransitionEnd,
  returnFocus = true,
  failureNote = "",
  busy = false,
  confirmDisabled = false,
  size = 440,
  classNames,
  icon,
  subtitle,
  zIndex,
}) {
  const [typedValue, setTypedValue] = useState("");
  const [running, setRunning] = useState(false);
  const [error, setError] = useState(null);
  const runningRef = useRef(false);
  const focusTypedInput = useCallback((input) => {
    if (input) requestAnimationFrame(() => { if (input.isConnected) input.focus(); });
  }, []);

  useEffect(() => {
    if (opened) {
      setTypedValue("");
      setError(null);
    }
  }, [opened, typed]);

  const locked = busy || running;
  const matched = !typed || typedValue === typed;
  const canConfirm = matched && !confirmDisabled && !locked && !error?.unknownOutcome;
  const close = () => { if (!locked) onClose?.(); };
  const cancel = () => { if (!locked) (onCancel || onClose)?.(); };

  const submit = async (event) => {
    event?.preventDefault();
    if (!canConfirm || runningRef.current) return;
    runningRef.current = true;
    setRunning(true);
    setError(null);
    try {
      await onConfirm?.();
    } catch (failure) {
      setError({
        message: failure?.message || "Something went wrong.",
        unknownOutcome: failure?.code === "request_timeout",
      });
    } finally {
      runningRef.current = false;
      setRunning(false);
    }
  };

  return (
    <Modal
      opened={opened}
      onClose={close}
      title={<ConfirmTitle tone={tone} icon={icon}>{title}</ConfirmTitle>}
      centered
      size={size}
      classNames={classNames}
      closeOnClickOutside={false}
      closeOnEscape={!locked}
      closeButtonProps={{ disabled: locked, "aria-label": "Close" }}
      returnFocus={returnFocus}
      zIndex={zIndex}
      onExitTransitionEnd={onExitTransitionEnd}
      data-confirm-tone={tone}
      className="sf-confirm"
    >
      <form onSubmit={submit} noValidate>
        <Stack gap={12}>
          {subtitle ? <SfSheetSub>{subtitle}</SfSheetSub> : null}
          {message ? <Text className="sf-confirm-message">{message}</Text> : null}
          {item ? <ConfirmItem {...item} /> : null}
          {note ? <ConfirmNote tone={note.tone}>{note.text}</ConfirmNote> : null}
          {children}
          {typed ? (
            <TextInput
              ref={focusTypedInput}
              label={`Type ${typed} to confirm`}
              value={typedValue}
              onChange={(event) => setTypedValue(event.currentTarget.value)}
              disabled={locked}
              autoComplete="off"
              spellCheck={false}
              data-autofocus
            />
          ) : null}
          {error ? (
            <SfNote tone="crit" role="alert">
              <b>{`Couldn't ${String(actionLabel || "finish").toLowerCase()}.${!error.unknownOutcome && failureNote ? ` ${failureNote}` : ""}`}</b>{" "}
              {error.message}
              {error.unknownOutcome ? " The result is unknown; refresh to check before trying again." : ""}
            </SfNote>
          ) : null}
          <Group justify="space-between" mt={4} wrap="nowrap" className="sf-confirm-footer">
            {onBack ? (
              <Button type="button" variant="subtle" color="gray" leftSection={<IconChevronLeft size={16} />} disabled={locked} onClick={onBack}>
                Back
              </Button>
            ) : <span />}
            <Group gap="sm" wrap="nowrap">
              <Button type="button" variant="default" disabled={locked} onClick={cancel} data-autofocus={typed ? undefined : true}>
                {cancelLabel}
              </Button>
              <Button type="submit" {...confirmButtonProps(tone)} loading={locked} disabled={!matched || confirmDisabled || Boolean(error?.unknownOutcome)}>
                {error ? "Try again" : actionLabel}
              </Button>
            </Group>
          </Group>
        </Stack>
      </form>
    </Modal>
  );
}
