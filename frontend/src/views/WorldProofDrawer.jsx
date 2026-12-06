import { useEffect, useLayoutEffect, useRef } from "react";
import { Box, Button, Group, Modal, Text } from "@mantine/core";
import { useMediaQuery } from "@mantine/hooks";

export function WorldProofDrawer({ levels, active, onClose }) {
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
  const body = <Box ref={root} tabIndex={-1} className="world-proof-body">
    <Group className="world-proof-header" justify="space-between" wrap="nowrap">
      <nav aria-label="Proof breadcrumb">
        {levels.map((level, i) => i === levels.length - 1
          ? <Text key={level.key} component="span" size="sm" fw={700} aria-current="page">{level.label}</Text>
          : <Button key={level.key} size="compact-xs" variant="subtle" onClick={level.returnTo}>{level.label}</Button>)}
      </nav>
      <Button size="compact-xs" variant="default" onClick={close}>Close proof</Button>
    </Group>
    {levels.map(level => <div key={level.key} className="world-proof-page" hidden={level !== top}
      onFocusCapture={e => focusByLevel.current.set(level.key, e.target)}>{level.content}</div>)}
  </Box>;
  if (narrow) return <Modal opened={visible} onClose={close} title="World supporting proof" keepMounted fullScreen
    withCloseButton={false} returnFocus={false} className="world-proof-dialog">{body}</Modal>;
  return <section aria-label="World supporting proof" className="world-proof-region" hidden={!active}
    onKeyDown={e => { if (e.key === "Escape" && !e.defaultPrevented) { e.stopPropagation(); close(); } }}>{body}</section>;
}
