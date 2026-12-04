export function ReviewSteps({ labels, current, detail = {}, children }) {
  return <div className="review-progress-bar"><ol className="review-steps" aria-label="Review progress">
    {labels.map((label, index) => <li key={label} aria-current={index === current ? "step" : undefined} data-done={index < current}>
      <span aria-hidden="true">{index < current ? "✓" : index + 1}</span>{label}{index <= current && detail[label] && <small> · {detail[label]}</small>}
    </li>)}
  </ol><span className="review-save-status">Nothing added to People or Events until you finish</span>{children}</div>;
}
