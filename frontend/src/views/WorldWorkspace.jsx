import { useLayoutEffect, useRef, useState } from "react";
import { Box, SegmentedControl } from "@mantine/core";
import { WorldProfileEntry } from "../components/WorldProfileEntry.jsx";
import { WorldView } from "./WorldView.jsx";
import { WorldExploreView } from "./WorldExploreView.jsx";

export function WorldWorkspace({ apiGet, active, focusRequest, mode = "explore", onMode, onOpenProfile, onOpenSavedEvent, ...current }) {
  const root = useRef(null);
  const [projectionRequest, setProjectionRequest] = useState(null);
  const showInExplore = (type, value) => {
    setProjectionRequest({ id: crypto.randomUUID(), type, value });
    onMode("explore");
  };
  const [height, setHeight] = useState(null);
  useLayoutEffect(() => {
    if (!active) return;
    const measure = () => setHeight(Math.max(200, window.innerHeight - root.current.getBoundingClientRect().top - 12));
    measure(); window.addEventListener("resize", measure);
    const observer = new ResizeObserver(measure); observer.observe(root.current.closest("main"));
    return () => { window.removeEventListener("resize", measure); observer.disconnect(); };
  }, [active, mode]);
  return <Box ref={root} className="world-workspace" style={height ? { height } : undefined}>
    <SegmentedControl size="xs" value={mode} data={[{ value: "explore", label: "Explore" }, { value: "current", label: "Connections" }]} aria-label="World experience" onChange={onMode} />
    <Box className="world-mode" hidden={mode !== "current"}><WorldProfileEntry request={focusRequest?.mode === "current" ? focusRequest : null} active={active && mode === "current"} scope={current.state} apiGet={apiGet} onResolved={current.onOpenPerson} /><WorldView apiGet={apiGet} active={active && mode === "current"} onShowInExplore={showInExplore} onOpenSavedEvent={onOpenSavedEvent} {...current} onOpenProfile={onOpenProfile} /></Box>
    <Box className="world-mode" hidden={mode !== "explore"}><WorldExploreView projectionRequest={projectionRequest} onProjectionHandled={() => setProjectionRequest(null)} onOpenSavedEvent={onOpenSavedEvent} apiGet={apiGet} focusRequest={focusRequest?.mode === "explore" ? focusRequest : null} onOpenProfile={onOpenProfile} active={active && mode === "explore"} mutationRevision={current.state.pendingRevision} /></Box>
  </Box>;
}
