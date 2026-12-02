/** Face shortcuts apply while focus is in the workspace. Forms and portalled
 * dialogs retain their own editing and navigation keys. */
export function ReviewShortcutScope({ children, ...props }) {
  const handleKey = event => {
    const scope = event.currentTarget;
    const target = event.target;
    if (event.defaultPrevented || event.repeat || event.nativeEvent.isComposing ||
        event.altKey || event.ctrlKey || event.metaKey || event.shiftKey ||
        !scope.contains(target) || target.closest('input, textarea, select, [contenteditable="true"], [role="combobox"], [role="dialog"], [role="menu"]')) return;
    const faces = [...scope.querySelectorAll("[data-review-face]:enabled")];
    if (!faces.length) return;
    let action;
    if (event.key === "ArrowRight" || event.key === "ArrowLeft") {
      const index = faces.findIndex(face => face.getAttribute("aria-pressed") === "true");
      action = faces[index + (event.key === "ArrowRight" ? 1 : -1)];
      action?.focus();
    } else {
      const key = event.key.toLowerCase();
      if (!["enter", "n", "b", "s"].includes(key)) return;
      if (key === "enter" && target.closest("button, a, summary")) return;
      action = scope.querySelector(`button[aria-keyshortcuts="${key}" i]:enabled`);
    }
    if (action) {
      event.preventDefault();
      action.click();
    }
  };
  return <div {...props} tabIndex={-1} onKeyDown={handleKey}>{children}</div>;
}
