import { IconAlertTriangle, IconCheck, IconCircleCheck, IconInfoCircle } from "@tabler/icons-react";

// Presentation primitives that reproduce the frozen r4 anatomy (.page-head, .section,
// .rows/.r, .statline, .note, .tag, .kv2 and .empty). They carry no state or authority.

const NOTE_ICONS = { info: IconInfoCircle, warn: IconAlertTriangle, crit: IconAlertTriangle, pos: IconCircleCheck };

export function SfNote({ tone = "info", icon, children, role, className = "", ...rest }) {
  const Icon = icon === null ? null : icon || NOTE_ICONS[tone] || IconInfoCircle;
  return (
    <div className={`sf-note ${className}`.trim()} data-tone={tone} role={role} {...rest}>
      {Icon ? <Icon size={16} stroke={1.6} aria-hidden="true" /> : null}
      <div>{children}</div>
    </div>
  );
}

export function SfTag({ tone, icon: Icon, children, className = "", ...rest }) {
  return (
    <span className={`sf-tag ${className}`.trim()} data-tone={tone} {...rest}>
      {Icon ? <Icon size={11} stroke={2} aria-hidden="true" /> : null}
      {children}
    </span>
  );
}

export function SfPageHead({ title, children, headingId }) {
  return (
    <div className="sf-page-head">
      <h2 id={headingId}>{title}</h2>
      {children}
    </div>
  );
}

export function SfSection({ title, aside, children, className = "", headingId, ...rest }) {
  return (
    <section className={`sf-section ${className}`.trim()} aria-labelledby={rest["aria-label"] ? undefined : headingId} {...rest}>
      {title ? <div className="sf-section-h"><h3 id={headingId}>{title}</h3>{aside}</div> : null}
      {children}
    </section>
  );
}

export function SfRows({ children, compact = false, className = "", ...rest }) {
  return <div className={`sf-rows${compact ? " compact" : ""} ${className}`.trim()} {...rest}>{children}</div>;
}

export function SfRow({ title, description, children, className = "", ...rest }) {
  return (
    <div className={`sf-r ${className}`.trim()} {...rest}>
      <div className="sf-r-main">
        <div className="sf-r-title">{title}</div>
        {description ? <div className="sf-r-desc">{description}</div> : null}
      </div>
      {children ? <div className="sf-r-control">{children}</div> : null}
    </div>
  );
}

export function SfStatusLine({ tone = "ok", icon: Icon = IconCheck, title, children, action, role = "status" }) {
  return (
    <div className="sf-statline" data-tone={tone} role={role}>
      <span className="sf-statline-ic"><Icon size={18} stroke={1.6} aria-hidden="true" /></span>
      <div className="sf-statline-main">
        <div className="sf-statline-title">{title}</div>
        {children ? <div className="sf-cap">{children}</div> : null}
      </div>
      {action}
    </div>
  );
}

export function SfKeyValues({ rows, className = "", label }) {
  return (
    <dl className={`sf-kv ${className}`.trim()} aria-label={label}>
      {rows.filter(Boolean).flatMap(([key, value]) => [<dt key={`${key}-k`}>{key}</dt>, <dd key={`${key}-v`}>{value}</dd>])}
    </dl>
  );
}

export function SfEmpty({ icon: Icon = IconInfoCircle, title, children, action }) {
  return (
    <div className="sf-empty">
      <div>
        <div className="sf-empty-ico"><Icon size={22} stroke={1.5} aria-hidden="true" /></div>
        <h3>{title}</h3>
        {children ? <p>{children}</p> : null}
        {action}
      </div>
    </div>
  );
}

// r4 .sheet-h sub-line. It is the first line of the dialog body so the dialog's
// accessible name stays its title while the explanation becomes its description.
export function SfSheetSub({ children }) {
  return <p className="sf-sheet-sub">{children}</p>;
}
