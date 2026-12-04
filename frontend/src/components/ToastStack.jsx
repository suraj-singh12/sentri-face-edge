import { createContext, useCallback, useContext, useEffect, useRef, useState } from "react";
import { ActionIcon, Tooltip } from "@mantine/core";
import { Notifications } from "@mantine/notifications";
import { IconArrowBackUp } from "@tabler/icons-react";

import { EDGE, TOAST_Z_INDEX, clamp, clearDragPosition, intersects, placeToastStack, readSavedToastPosition, saveToastPosition, toastPositionFromRect, toastRect } from "../utils/toastPlacement.js";

const DRAG_THRESHOLD = 4;
const STACK_SELECTOR = ".sentriface-toast-stack[data-position='top-right']";
const ACTIVE_WORKSPACE = ".shell-main > .shell-retained-workspace:not([hidden])";
const GROUPING_STAGE_SELECTOR = ".batch-stage:has(.batch-grouping)";
const WORKSPACE_SELECTOR = `.review-evidence, .photo-review-canvas, ${GROUPING_STAGE_SELECTOR}, .batch-stage:has(.batch-event-editor)`;
const NOTICE_HEIGHT = "--review-notice-height";
const NOTICE_WIDTH = "--review-notice-width";
const CONTROL_SELECTOR = [
  "button", "a[href]", "input:not([type='hidden'])", "select", "textarea", "summary", "[role='button']", "[role='radio']",
  "[role='checkbox']", "[role='tab']", "[role='switch']", "[role='combobox']", "[role='slider']", "[role='option']", "[role='menuitem']",
  ".review-progress-bar",
].join(", ");

const ToastPositionContext = createContext({ moved: false, reset: () => {} });

function samePlacement(a, b) {
  return Boolean(a) && ["left", "top", "width", "narrow", "dialog", "docked", "dragLocked"].every((key) => a[key] === b[key]);
}

function activeWorkspaceMatch(selector) {
  return document.querySelector(`${ACTIVE_WORKSPACE} :is(${selector})`);
}

function compactGroupingStage() {
  return window.innerWidth < 1000 ? activeWorkspaceMatch(GROUPING_STAGE_SELECTOR) : null;
}

function openDialogRects() {
  return [...document.querySelectorAll(".mantine-Modal-content, .mantine-Drawer-content")]
    .map((node) => node.getBoundingClientRect())
    .filter((rect) => rect.width > 0 && rect.height > 0);
}

function stackHeight() {
  return document.querySelector(STACK_SELECTOR)?.getBoundingClientRect().height || 0;
}

// Controls the operator can currently see, optionally only those inside an area.
// Hit testing skips the notifications, so a control clipped by a scrolled panel does not count.
function visibleControlRects(area) {
  const viewport = { left: 0, top: 0, right: window.innerWidth, bottom: window.innerHeight };
  const bounds = area || viewport;
  const rects = [];
  for (const control of document.querySelectorAll(CONTROL_SELECTOR)) {
    if (control.closest(".sentriface-toast-stack")) continue;
    const rect = control.getBoundingClientRect();
    if (!rect.width || !rect.height || !intersects(rect, bounds) || !intersects(rect, viewport)) continue;
    const left = Math.max(rect.left, bounds.left, 0);
    const right = Math.min(rect.right, bounds.right, viewport.right);
    const top = Math.max(rect.top, bounds.top, 0);
    const bottom = Math.min(rect.bottom, bounds.bottom, viewport.bottom);
    const isVisibleAt = (x, y) => {
      const hit = document.elementsFromPoint(x, y).find((node) => !node.closest(".sentriface-toast-stack"));
      return hit && (control.contains(hit) || hit.closest("label")?.control === control);
    };
    if ([0.5, 0.1, 0.9].some((y) => [0.5, 0.1, 0.9].some((x) => isVisibleAt(left + x * (right - left), top + y * (bottom - top))))) {
      rects.push(rect);
    }
  }
  return rects;
}

export function ToastContent({ children, action, autoClose, onExpire }) {
  const { moved, reset, paused } = useContext(ToastPositionContext);
  // Keep messages and their actions available until the operator leaves the dialog.
  useEffect(() => {
    if (paused || typeof autoClose !== "number") return undefined;
    const timer = window.setTimeout(onExpire, autoClose);
    return () => window.clearTimeout(timer);
  }, [paused, autoClose, onExpire]);
  return (
    <>
      {children}
      {action}
      {moved && <Tooltip label="Move messages back to the top right" withinPortal openDelay={300}>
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
      </Tooltip>}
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
  const conflictDock = useRef(null);
  const cancelDrag = useCallback(() => {
    if (!dragRef.current) return;
    dragRef.current = null;
    setDrag(null);
  }, []);
  useEffect(() => {
    placementRef.current = placement;
  }, [placement]);

  const measure = useCallback(() => {
    if (frame.current) return;
    frame.current = window.requestAnimationFrame(() => {
      frame.current = 0;
      // Removing a focused close button does not reliably dispatch blur.
      // Resample the live stack on DOM changes as well as pointer/focus transitions.
      const stack = document.querySelector(STACK_SELECTOR);
      const hovered = Boolean(stack?.matches(":hover, :focus-within"));
      setInteracting(hovered);
      const groupingStage = compactGroupingStage();
      const main = document.querySelector(".shell-main");
      const canvas = groupingStage || activeWorkspaceMatch(WORKSPACE_SELECTOR);
      const height = stack?.getBoundingClientRect().height || 0;
      const viewport = { width: window.innerWidth, height: window.innerHeight };
      const dialogs = openDialogRects();
      if (groupingStage || dialogs.length || (dragRef.current && dragRef.current.canvas !== canvas)) cancelDrag();
      if (!height || !canvas || !saved || groupingStage) conflictDock.current = null;
      // Measure the saved position with enough room for the whole stack, including any
      // messages that are currently below the fold of the scrollable dock.
      const homeHeight = Math.min(Math.max(height, stack?.scrollHeight || 0), viewport.height - EDGE);
      const next = placeToastStack({
        viewport,
        saved: groupingStage ? null : saved,
        stackHeight: dialogs.length ? height : homeHeight,
        dialogs,
      });
      if (canvas && height && saved && !groupingStage && !next.dialog && !dragRef.current?.active) {
        const step = activeWorkspaceMatch(".review-steps [aria-current]")?.textContent;
        const dock = conflictDock.current;
        const layoutChanged = dock && (dock.canvas !== canvas || dock.step !== step ||
          dock.width !== viewport.width || dock.height !== viewport.height);
        if (layoutChanged && !hovered) {
          // Read the normal layout once at a stage change or resize. A docked layout
          // moves the very controls we are checking, so it cannot prove home is clear.
          main.style.removeProperty(NOTICE_HEIGHT);
          main.style.removeProperty(NOTICE_WIDTH);
          conflictDock.current = null;
        }
        if (!conflictDock.current && visibleControlRects(toastRect(next, homeHeight)).length) {
          conflictDock.current = { canvas, step, ...viewport };
        }
      }
      next.dragLocked = Boolean(groupingStage);
      let reserved = "";
      let sideSpace = "";
      if (canvas && (groupingStage || !saved || conflictDock.current) && !next.dialog) {
        const area = canvas.getBoundingClientRect();
        if (area.top >= 0 && area.width > 0 && area.height > 0) {
          next.docked = true;
          const besidePhoto = canvas.matches(".review-evidence, .photo-review-canvas") && window.innerWidth < 1000 && area.width >= 640;
          next.width = Math.min(next.width, besidePhoto ? Math.floor(area.width * 0.37) : area.width - 2 * EDGE);
          next.left = besidePhoto ? area.right - next.width - EDGE : area.left + (area.width - next.width) / 2;
          next.top = area.top + 6;
          if (height && besidePhoto) sideSpace = `${next.width + EDGE}px`;
          else if (height) reserved = `${height + 12}px`;
        }
      }
      if (main && main.style.getPropertyValue(NOTICE_HEIGHT) !== reserved) {
        main.style.setProperty(NOTICE_HEIGHT, reserved);
      }
      if (main && main.style.getPropertyValue(NOTICE_WIDTH) !== sideSpace) {
        main.style.setProperty(NOTICE_WIDTH, sideSpace);
      }
      setPlacement((previous) => (samePlacement(previous, next) ? previous : next));
    });
  }, [cancelDrag, saved]);

  useEffect(() => {
    measure();
    const observer = new MutationObserver(measure);
    observer.observe(document.body, { childList: true, subtree: true, attributes: true, attributeFilter: ["style", "hidden"] });
    const resize = new ResizeObserver(measure);
    const stack = document.querySelector(STACK_SELECTOR);
    if (stack) resize.observe(stack);
    const onWindowResize = () => {
      if (dragRef.current?.canvas || compactGroupingStage()) cancelDrag();
      measure();
    };
    const onScroll = (event) => {
      if (dragRef.current?.canvas && !event.target.closest?.(STACK_SELECTOR)) cancelDrag();
      measure();
    };
    document.addEventListener("transitionend", measure);
    window.addEventListener("resize", onWindowResize);
    document.addEventListener("scroll", onScroll, true);
    return () => {
      observer.disconnect();
      resize.disconnect();
      window.removeEventListener("resize", onWindowResize);
      document.removeEventListener("scroll", onScroll, true);
      document.removeEventListener("transitionend", measure);
      window.cancelAnimationFrame(frame.current);
      frame.current = 0;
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
      const canvas = activeWorkspaceMatch(WORKSPACE_SELECTOR);
      dragRef.current = {
        startX: event.clientX, startY: event.clientY, left: current.left, top: current.top, currentLeft: current.left, currentTop: current.top,
        width: current.width, height: stackHeight(), narrow: current.narrow, canvas, blocked: canvas ? visibleControlRects() : [], active: false,
      };
    };
    const onPointerMove = (event) => {
      const state = dragRef.current;
      if (!state) return;
      const height = stackHeight();
      if (compactGroupingStage() || (state.canvas && height !== state.height)) {
        cancelDrag();
        return;
      }
      const dx = state.narrow ? 0 : event.clientX - state.startX;
      const dy = event.clientY - state.startY;
      if (!state.active && Math.hypot(dx, dy) < DRAG_THRESHOLD) return;
      if (!state.active) window.getSelection?.()?.removeAllRanges();
      state.active = true;
      event.preventDefault();
      const target = {
        left: clamp(state.left + dx, EDGE, window.innerWidth - EDGE - state.width),
        top: clamp(state.top + dy, EDGE / 2, window.innerHeight - EDGE / 2 - height),
      };
      const position = clearDragPosition({ from: { left: state.currentLeft, top: state.currentTop }, to: target, width: state.width, height, blocked: state.blocked });
      state.currentLeft = position.left;
      state.currentTop = position.top;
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
      if (state.canvas) {
        const stack = document.querySelector(STACK_SELECTOR);
        const height = Math.min(Math.max(stackHeight(), stack?.scrollHeight || 0), viewport.height - EDGE);
        const home = placeToastStack({ viewport, saved: next, stackHeight: height });
        // Dropping leaves the dock, so check the placement against the unreserved layout.
        const mainStyle = state.canvas.closest(".shell-main")?.style;
        const reserved = mainStyle?.removeProperty(NOTICE_HEIGHT);
        const sideSpace = mainStyle?.removeProperty(NOTICE_WIDTH);
        if (visibleControlRects(toastRect(home, height)).length) {
          if (reserved) mainStyle.setProperty(NOTICE_HEIGHT, reserved);
          if (sideSpace) mainStyle.setProperty(NOTICE_WIDTH, sideSpace);
          setDrag(null);
          measure();
          return;
        }
      }
      saveToastPosition(next);
      conflictDock.current = null;
      setPlacement((previous) => ({ ...previous, left: state.currentLeft, top: state.currentTop }));
      setSaved(next);
      setDrag(null);
    };
    document.addEventListener("pointerdown", onPointerDown);
    document.addEventListener("pointermove", onPointerMove);
    document.addEventListener("pointerup", onPointerUp);
    document.addEventListener("pointercancel", cancelDrag);
    return () => {
      document.removeEventListener("pointerdown", onPointerDown);
      document.removeEventListener("pointermove", onPointerMove);
      document.removeEventListener("pointerup", onPointerUp);
      document.removeEventListener("pointercancel", cancelDrag);
    };
  }, [cancelDrag, measure, saved]);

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
