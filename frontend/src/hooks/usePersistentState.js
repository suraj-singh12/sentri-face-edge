import { useEffect, useState } from "react";
import { noteDraftChange } from "../draftCheckpoint.js";

export function usePersistentState(key, initialValue, project = null) {
  const [value, setValue] = useState(() => {
    try {
      const stored = window.localStorage.getItem(key);
      const result = stored === null ? initialValue : JSON.parse(stored);
      return project ? project(result) : result;
    } catch (error) {
      console.debug("[sentriface-ui] saved state unavailable", key, error);
      return initialValue;
    }
  });

  useEffect(() => {
    try {
      window.localStorage.setItem(key, JSON.stringify(project ? project(value) : value));
      noteDraftChange(key);
    } catch (error) {
      console.debug("[sentriface-ui] unable to save state", key, error);
    }
  }, [key, value, project]);

  return [value, setValue];
}
