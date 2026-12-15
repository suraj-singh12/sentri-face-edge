import { useState } from "react";
import { Box, SegmentedControl } from "@mantine/core";
import { WorldProfileEntry } from "../components/WorldProfileEntry.jsx";
import { WorldView } from "./WorldView.jsx";
import { WorldExploreView } from "./WorldExploreView.jsx";

export function WorldModeControl({ mode = "explore", onMode }) {
  return <SegmentedControl className="world-mode-control" size="xs" value={mode}
    data={[{ value: "explore", label: "Explore" }, { value: "current", label: "Connections" }]}
    aria-label="World experience" onChange={onMode} />;
}

export function WorldWorkspace({ apiGet, active, focusRequest, proofReturn, mode = "explore", onMode, modeInHeader, onOpenProfile, onOpenSavedEvent, ...current }) {
  const [projectionRequest, setProjectionRequest] = useState(null);
  const showInExplore = (type, value) => {
    setProjectionRequest({ id: crypto.randomUUID(), type, value });
    onMode("explore");
  };
  return <Box className="world-workspace">
    {!modeInHeader && <WorldModeControl mode={mode} onMode={onMode} />}
    <Box className="world-mode" hidden={mode !== "current"}><WorldProfileEntry request={focusRequest?.mode === "current" ? focusRequest : null} active={active && mode === "current"} scope={current.state} apiGet={apiGet} onResolved={current.onOpenPerson} /><WorldView apiGet={apiGet} active={active && mode === "current"} proofReturn={proofReturn} onShowInExplore={showInExplore} onOpenSavedEvent={onOpenSavedEvent} {...current} onOpenProfile={onOpenProfile} /></Box>
    <Box className="world-mode" hidden={mode !== "explore"}><WorldExploreView projectionRequest={projectionRequest} onProjectionHandled={() => setProjectionRequest(null)} onOpenSavedEvent={onOpenSavedEvent} apiGet={apiGet} focusRequest={focusRequest?.mode === "explore" ? focusRequest : null} proofReturn={proofReturn} onOpenProfile={onOpenProfile} active={active && mode === "explore"} mutationRevision={current.state.pendingRevision} /></Box>
  </Box>;
}
