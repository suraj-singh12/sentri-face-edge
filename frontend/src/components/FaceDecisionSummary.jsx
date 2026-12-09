import { IconCheck, IconClock, IconX } from "@tabler/icons-react";

// Issue #122 A7: r4 stFaces `.decided` box. The name always comes from the saved decision
// (the operator's resolution), never from a recognition proposal.
export function faceDecisionCopy(kind, name, { firstPhoto = false } = {}) {
  if (kind === "exclude") return { title: "You chose not to use this face", caption: "It is left out of this Event. You can change this until you finish." };
  if (kind === "skip") return { title: "Left for later", caption: "This Event cannot be saved until every face has a decision." };
  if (kind === "new") return { title: `You chose: new person, ${name}`, caption: "Your decision. Saved when you finish." };
  return { title: `You chose: ${name}`, caption: firstPhoto ? "This becomes their first photo. Their profile, notes and connections are kept." : "Your decision. Saved when you finish." };
}

export function FaceDecisionSummary({ kind, name, firstPhoto = false, action = null }) {
  const { title, caption } = faceDecisionCopy(kind, name, { firstPhoto });
  const Icon = kind === "exclude" ? IconX : kind === "skip" ? IconClock : IconCheck;
  return (
    <div className="review-decided-box" data-kind={kind} role="status">
      <Icon size={18} aria-hidden="true" />
      <div className="review-decided-copy"><b>{title}</b><span>{caption}</span></div>
      {action}
    </div>
  );
}
