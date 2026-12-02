export function ReviewSteps({ labels, current }) {
  return <ol className="review-steps" aria-label="Review progress">
    {labels.map((label, index) => <li key={label} aria-current={index === current ? "step" : undefined} data-done={index < current}>
      <span aria-hidden="true">{index < current ? "✓" : index + 1}</span>{label}
    </li>)}
  </ol>;
}
