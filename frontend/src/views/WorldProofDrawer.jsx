import { useEffect, useLayoutEffect, useRef } from "react";
import { ActionIcon, Box, Button, Group, Modal, Text } from "@mantine/core";
import { useMediaQuery } from "@mantine/hooks";
import { IconArrowLeft, IconChevronRight, IconX } from "@tabler/icons-react";

export function WorldProofDrawer({ levels, origin, active, onClose }) {
  const narrow = useMediaQuery("(max-width: 800px)");
  const root = useRef(null);
  const opener = useRef(null);
  const previous = useRef([]);
  const focusByLevel = useRef(new Map());
  const top = levels.at(-1);
  const opened = Boolean(top);
  const visible = opened && active;
  useEffect(() => {
    if (!opened) return;
    opener.current = document.activeElement;
    return () => {
      const target = opener.current;
      if (target?.isConnected && target.getClientRects().length) target.focus({ preventScroll: true });
      focusByLevel.current.clear();
      previous.current = [];
    };
  }, [opened]);
  // Mantine's focus trap runs when a retained dialog becomes visible again.
  // Give it the control that launched the handoff on this breadcrumb level.
  useLayoutEffect(() => {
    if (!narrow || !visible) return;
    const target = focusByLevel.current.get(top.key);
    if (!target?.isConnected) return;
    target.setAttribute("data-autofocus", "true");
    return () => target.removeAttribute("data-autofocus");
  }, [narrow, visible, top?.key]);
  useEffect(() => {
    if (!visible) return;
    const old = previous.current;
    if (top.key !== old.at(-1)) {
      const target = focusByLevel.current.get(top.key);
      if (old.includes(top.key) && target?.isConnected) target.focus({ preventScroll: true });
      else root.current?.focus({ preventScroll: true });
    }
    previous.current = levels.map(level => level.key);
  }, [top?.key, visible]);
  if (!opened) return null;
  const close = () => { if (!document.querySelector(".world-media-modal[role=dialog]")) onClose(); };
  const parent = levels.at(-2);
  const body = <Box ref={root} tabIndex={-1} className="world-proof-body">
    <Group className="world-proof-header" justify="space-between" wrap="nowrap">
      <ActionIcon size={28} variant="default" aria-label={`Back to ${parent?.label || origin}`} onClick={parent?.returnTo || close}><IconArrowLeft size={15} /></ActionIcon>
      <nav aria-label="Proof breadcrumb">
        <Button size="compact-xs" variant="subtle" onClick={close}>{origin}</Button>
        {levels.map((level) => <span key={level.key} className="world-proof-crumb"><IconChevronRight size={12} aria-hidden="true" />
          {level === top ? <Text component="span" size="xs" fw={650} aria-current="page">{level.label}</Text>
            : <Button size="compact-xs" variant="subtle" onClick={level.returnTo}>{level.label}</Button>}
        </span>)}
      </nav>
      <ActionIcon size={28} variant="default" aria-label="Close proof" onClick={close}><IconX size={15} /></ActionIcon>
    </Group>
    {levels.map(level => <div key={level.key} className="world-proof-level" hidden={level !== top}
      onFocusCapture={e => focusByLevel.current.set(level.key, e.target)}>
      <div className="world-proof-page">{level.content}</div>
      {level.footer && <Group className="world-proof-footer" justify="flex-end" gap={6}>{level.footer}</Group>}
    </div>)}
  </Box>;
  if (narrow) return <Modal opened={visible} onClose={close} title="World supporting proof" keepMounted
    withCloseButton={false} returnFocus={false}
    classNames={{ inner: "world-compact-drawer-inner", content: "world-compact-drawer world-proof-dialog", body: "world-proof-dialog-body" }}>{body}</Modal>;
  return <section aria-label="World supporting proof" className="world-proof-region" hidden={!active}
    onKeyDown={e => { if (e.key === "Escape" && !e.defaultPrevented) { e.stopPropagation(); close(); } }}>{body}</section>;
}
