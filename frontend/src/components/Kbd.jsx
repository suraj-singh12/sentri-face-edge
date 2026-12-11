// r4 `.kbd`: a visible key hint. Hidden from assistive technology; the button carries aria-keyshortcuts.
export function Kbd({ children }) {
  return <span className="review-kbd" aria-hidden="true">{children}</span>;
}
