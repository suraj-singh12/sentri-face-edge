// A Mantine Menu with returnFocus puts focus back on its trigger shortly after an item is chosen.
// Opening a dialog just after that lets the dialog remember the trigger, so Cancel or Escape
// returns focus to the control that opened it instead of the page body.
export const MENU_FOCUS_RETURN_MS = 40;

export function afterMenuReturnsFocus(open) {
  window.setTimeout(open, MENU_FOCUS_RETURN_MS);
}
