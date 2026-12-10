import { ConfirmDialog } from "./ConfirmDialog.jsx";

// Issue #122 B1: the owner-approved confirmation for an automatic temporary name, in r4's confirm
// sheet. It names the exact person name that will be saved; "Edit name" returns to the form.
export function TemporaryNameDialog({ opened, name, changed, busy, onUse, onEdit }) {
  return (
    <ConfirmDialog
      opened={opened}
      tone="safe"
      icon={null}
      title="Save with a temporary name?"
      message={`This person will be saved as ${name}. You can update their name when it becomes known.`}
      note={changed ? { tone: "neutral", text: "The name shown before was just given to someone else, so this is the next temporary name." } : null}
      actionLabel="Use temporary name"
      cancelLabel="Edit name"
      busy={busy}
      returnFocus={false}
      // It opens over the New person sheet, which can itself be in a Modal.Stack.
      zIndex={1000}
      onClose={onEdit}
      onConfirm={onUse}
    />
  );
}
