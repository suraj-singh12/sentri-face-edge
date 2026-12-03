import { createContext, useCallback, useContext, useEffect, useRef, useState } from "react";
import { ActionIcon, Tooltip } from "@mantine/core";
import { Notifications } from "@mantine/notifications";
import { IconArrowBackUp } from "@tabler/icons-react";

import { EDGE, TOAST_Z_INDEX, clamp, placeToastStack, readSavedToastPosition, saveToastPosition, toastPositionFromRect } from "../utils/toastPlacement.js";

const DRAG_THRESHOLD = 4;
const STACK_SELECTOR = ".sentriface-toast-stack[data-position='top-right']";
const GROUPING_STAGE_SELECTOR = ".batch-stage:has(.batch-grouping)";

const ToastPositionContext = createContext({ moved: false, reset: () => {} });

function samePlacement(a, b) {
  return Boolean(a) && ["left", "top", "width", "narrow", "dialog", "docked", "dragLocked"].every((key) => a[key] === b[key]);
}

function compactGroupingStage() {
  return window.innerWidth < 1000 ? document.querySelector(GROUPING_STAGE_SELECTOR) : null;
}

function openDialogRects() {
  return [...document.querySelectorAll(".mantine-Modal-content, .mantine-Drawer-content")]
    .map((node) => node.getBoundingClientRect())
    .filter((rect) => rect.width > 0 && rect.height > 0);
}

function stackHeight() {
  return document.querySelector(STACK_SELECTOR)?.getBoundingClientRect().height || 0;
}

export function ToastContent({ children, autoClose, onExpire }) {
  const { moved, reset, paused } = useContext(ToastPositionContext);
  // Keep messages and their actions available until the operator leaves the dialog.
  useEffect(() => {
    if (paused || typeof autoClose !== "number") return undefined;
    const timer = window.setTimeout(onExpire, autoClose);
    return () => window.clearTimeout(timer);
  }, [paused, autoClose, onExpire]);
  if (!moved) return children;
  return (
    <>
      {children}
      <Tooltip label="Move messages back to the top right" withinPortal openDelay={300}>
        <ActionIcon
          variant="subtle"
          color="gray"
          size={28}
          className="sentriface-toast-reset"
          aria-label="Move messages back to the top right"
          onClick={reset}
        >
          <IconArrowBackUp size={16} aria-hidden="true" />
        </ActionIcon>
      </Tooltip>
    </>
  );
}

export function ToastStack() {
  const [saved, setSaved] = useState(() => (typeof window === "undefined" ? null : readSavedToastPosition()));
  const [placement, setPlacement] = useState(null);
  const [drag, setDrag] = useState(null);
  const [interacting, setInteracting] = useState(false);
  const frame = useRef(0);
  const dragRef = useRef(null);
  const placementRef = useRef(null);
  const cancelDrag = useCallback(() => {
    if (!dragRef.current) return;
    dragRef.current = null;
    setDrag(null);
  }, []);
  useEffect(() => {
    placementRef.current = placement;
  }, [placement]);

  const measure = useCallback(() => {
    window.cancelAnimationFrame(frame.current);
    frame.current = window.requestAnimationFrame(() => {
      // Removing a focused close button does not reliably dispatch blur.
      // Resample the live stack on DOM changes as well as pointer/focus transitions.
      const stack = document.querySelector(STACK_SELECTOR);
      setInteracting(Boolean(stack?.matches(":hover, :focus-within")));
      const groupingStage = compactGroupingStage();
      if (groupingStage) cancelDrag();
      const next = placeToastStack({
        viewport: { width: window.innerWidth, height: window.innerHeight },
        saved: groupingStage ? null : saved,
        stackHeight: stackHeight(),
        dialogs: openDialogRects(),
      });
      next.dragLocked = Boolean(groupingStage);
      const main = document.querySelector(".shell-main");
      const canvas = groupingStage || main?.querySelector(`.review-evidence, .photo-review-canvas, ${GROUPING_STAGE_SELECTOR}`);
      let reserved = "";
      let sideSpace = "";
      if (canvas && (groupingStage || !saved) && !next.dialog) {
        const area = canvas.getBoundingClientRect();
        if (area.top >= 0 && area.width > 0 && area.height > 0) {
          const height = stackHeight();
          next.docked = true;
          const besidePhoto = !canvas.classList.contains("batch-stage") && window.innerWidth < 1000 && area.width >= 640;
          next.width = Math.min(next.width, besidePhoto ? Math.floor(area.width * 0.37) : area.width - 2 * EDGE);
          next.left = besidePhoto ? area.right - next.width - EDGE : area.left + (area.width - next.width) / 2;
          next.top = area.top + 6;
          if (height && besidePhoto) sideSpace = `${next.width + EDGE}px`;
          else if (height) reserved = `${height + 12}px`;
        }
      }
      if (main && main.style.getPropertyValue("--review-notice-height") !== reserved) {
        main.style.setProperty("--review-notice-height", reserved);
      }
      if (main && main.style.getPropertyValue("--review-notice-width") !== sideSpace) {
        main.style.setProperty("--review-notice-width", sideSpace);
      }
      setPlacement((previous) => (samePlacement(previous, next) ? previous : next));
    });
  }, [cancelDrag, saved]);

  useEffect(() => {
    measure();
    const observer = new MutationObserver(measure);
    observer.observe(document.body, { childList: true, subtree: true, attributes: true, attributeFilter: ["style"] });
    const resize = new ResizeObserver(measure);
    const stack = document.querySelector(STACK_SELECTOR);
    if (stack) resize.observe(stack);
    const onWindowResize = () => {
      if (compactGroupingStage()) cancelDrag();
      measure();
    };
    document.addEventListener("transitionend", measure);
    window.addEventListener("resize", onWindowResize);
    document.addEventListener("scroll", measure, true);
    return () => {
      observer.disconnect();
      resize.disconnect();
      window.removeEventListener("resize", onWindowResize);
      document.removeEventListener("scroll", measure, true);
      document.removeEventListener("transitionend", measure);
      window.cancelAnimationFrame(frame.current);
    };
  }, [cancelDrag, measure]);

  const reset = useCallback(() => {
    if (compactGroupingStage()) return;
    saveToastPosition(null);
    setSaved(null);
  }, []);

  useEffect(() => {
    const onPointerDown = (event) => {
      const current = placementRef.current;
      const toast = event.target.closest?.(`${STACK_SELECTOR} .mantine-Notification-root`);
      if (!toast || event.button !== 0 || !current || current.dialog || compactGroupingStage() || event.target.closest("button, a, input, textarea, select")) return;
      dragRef.current = { startX: event.clientX, startY: event.clientY, left: current.left, top: current.top, width: current.width, narrow: current.narrow, active: false };
    };
    const onPointerMove = (event) => {
      const state = dragRef.current;
      if (!state) return;
      if (compactGroupingStage()) {
        cancelDrag();
        return;
      }
      const dx = state.narrow ? 0 : event.clientX - state.startX;
      const dy = event.clientY - state.startY;
      if (!state.active && Math.hypot(dx, dy) < DRAG_THRESHOLD) return;
      if (!state.active) window.getSelection?.()?.removeAllRanges();
      state.active = true;
      event.preventDefault();
      const height = stackHeight();
      state.currentLeft = clamp(state.left + dx, EDGE, window.innerWidth - EDGE - state.width);
      state.currentTop = clamp(state.top + dy, EDGE / 2, window.innerHeight - EDGE / 2 - height);
      setDrag({ left: state.currentLeft, top: state.currentTop });
    };
    const onPointerUp = () => {
      const state = dragRef.current;
      if (state && compactGroupingStage()) {
        cancelDrag();
        return;
      }
      dragRef.current = null;
      if (!state?.active) return;
      const viewport = { width: window.innerWidth, height: window.innerHeight };
      const next = toastPositionFromRect({ left: state.currentLeft, top: state.currentTop, width: state.width, height: stackHeight() }, viewport);
      if (state.narrow && saved) next.x = saved.x;
      else if (state.narrow) next.x = 1;
      saveToastPosition(next);
      setPlacement((previous) => ({ ...previous, left: state.currentLeft, top: state.currentTop }));
      setSaved(next);
      setDrag(null);
    };
    document.addEventListener("pointerdown", onPointerDown);
    document.addEventListener("pointermove", onPointerMove);
    document.addEventListener("pointerup", onPointerUp);
    document.addEventListener("pointercancel", onPointerUp);
    return () => {
      document.removeEventListener("pointerdown", onPointerDown);
      document.removeEventListener("pointermove", onPointerMove);
      document.removeEventListener("pointerup", onPointerUp);
      document.removeEventListener("pointercancel", onPointerUp);
    };
  }, [cancelDrag, saved]);

  const dragging = drag && !placement?.dragLocked;
  const current = placement && dragging ? { ...placement, ...drag } : placement;
  const context = { moved: Boolean(saved) && !placement?.dialog && !placement?.dragLocked, paused: interacting || Boolean(placement?.dialog), reset };
  return (
    <ToastPositionContext.Provider value={context}>
      <Notifications
        position="top-right"
        zIndex={TOAST_Z_INDEX}
        autoClose={false}
        inert={placement?.dialog || undefined}
        onMouseEnter={measure}
        onMouseLeave={measure}
        onFocusCapture={measure}
        onBlurCapture={measure}
        allowDragDismiss={false}
        className="sentriface-toast-stack"
        data-dragging={dragging ? "true" : undefined}
        data-drag-locked={placement?.dragLocked || undefined}
        data-review-dock={current?.docked || undefined}
        style={current ? { top: current.top, left: current.left, right: "auto", width: current.width, maxWidth: current.width } : undefined}
      />
    </ToastPositionContext.Provider>
  );
}
