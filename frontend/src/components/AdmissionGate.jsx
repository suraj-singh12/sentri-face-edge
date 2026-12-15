import { IconCheck } from "@tabler/icons-react";
import { SfNote } from "./R4Layout.jsx";

// r4 admission composition (settings.js gate(): .gate > .box > .mark, h1, p, body).
// Presentation only: every gate keeps its own authority checks and actions.
export function AdmissionGate({ icon: Icon, brand = false, title, text, wide = false, steps, children, label }) {
  return (
    <div className="sf-gate application-gate" role="main">
      <section className={`sf-gate-box application-gate-card${wide ? " wide" : ""}`} aria-label={label || title}>
        <div className="sf-gate-mark" aria-hidden="true">
          {brand ? <img src="/sentriface-icon-64.png" alt="" className="auth-brand-icon" /> : Icon ? <Icon size={22} stroke={1.6} /> : null}
        </div>
        <h2 className="sf-gate-title">{title}</h2>
        {text ? <p className="sf-gate-text">{text}</p> : null}
        {steps}
        {children}
      </section>
    </div>
  );
}

const SETUP_STEPS = ["Administrator", "Face recognition", "Safety copy"];

// Setup progress for the first run. `current` is the zero-based step being completed.
export function SetupSteps({ current, skipped = [] }) {
  return (
    <ol className="sf-setup-steps" aria-label="Setup progress">
      {SETUP_STEPS.map((label, index) => {
        const state = index < current ? "done" : index === current ? "now" : "next";
        return (
          <li key={label} data-state={state} aria-current={state === "now" ? "step" : undefined}>
            {state === "done" ? <IconCheck size={11} stroke={2.2} aria-hidden="true" /> : null}
            <span>{index + 1} · {label}</span>
            {state === "done" ? <span className="sr-only">{skipped.includes(index) ? " (not needed here)" : " (done)"}</span> : null}
          </li>
        );
      })}
    </ol>
  );
}

export function GateNotice({ tone = "info", title, icon, role, children }) {
  return (
    <SfNote tone={tone} icon={icon} role={role}>
      {title ? <b>{title}. </b> : null}{children}
    </SfNote>
  );
}

export function GateActions({ children, align = "end" }) {
  return <div className="sf-gate-actions" data-align={align}>{children}</div>;
}

export function PasswordGuidance({ password = "", confirmation = "", accountName = "", showMatch = true }) {
  const rules = [
    [password.length >= 12, "At least 12 characters"],
    [Boolean(password) && password.toLowerCase() !== accountName.trim().toLowerCase(), "Different from the account name"],
  ];
  return (
    <ul className="sf-pw-rules" aria-label="Password requirements">
      {rules.map(([ok, label]) => (
        <li key={label} data-ok={ok || undefined}>
          <span aria-hidden="true">{ok ? "✓" : "–"}</span> {label}<span className="sr-only">{ok ? ": met" : ": not met yet"}</span>
        </li>
      ))}
      {showMatch && confirmation && confirmation !== password ? (
        <li data-bad role="alert"><span aria-hidden="true">×</span> The two passwords do not match</li>
      ) : null}
    </ul>
  );
}
