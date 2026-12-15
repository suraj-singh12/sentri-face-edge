import { useId } from "react";
import { Textarea } from "@mantine/core";
import { IconX } from "@tabler/icons-react";
import { activeMentionQuery, replaceMentionQuery } from "./RecognitionFollowupForm.jsx";
import { Portrait } from "./ReviewFaces.jsx";

const activePerson = person => !person.archived && (person.lifecycle_status || "ACTIVE") === "ACTIVE";

// Issue #122 A11: r4 core.js mentionBox for a sighting note. Only a person chosen from the list
// becomes a mention; literal "@Name" text stays inert, as everywhere else in SentriFace.
export function SightingNoteField({ value = "", mentionIds = [], people = [], ownerId = "", ownerName = "", onChange, disabled = false,
  label = "Sighting note (optional)", placeholder = "What was this person doing? Type @ to mention someone." }) {
  const hintId = useId();
  const ids = [...new Set(mentionIds || [])];
  const byId = new Map(people.map(person => [person.person_id, person]));
  const query = activeMentionQuery(value);
  const lowered = query.toLocaleLowerCase();
  const suggestions = query.length < 3 ? [] : people.filter(person => activePerson(person) && person.person_id !== ownerId && !ids.includes(person.person_id)
    && [person.name, person.metadata?.rank, person.metadata?.country].filter(Boolean).some(text => String(text).toLocaleLowerCase().includes(lowered))).slice(0, 6);
  const effect = person => `Creates a note connection${ownerName ? ` between ${ownerName} and ${person?.name || "this person"}` : ""}`;
  const mentioned = ids.map(id => byId.get(id) || { person_id: id, name: "Unavailable person" });
  const literal = (value.match(/@[^\s@,]+(?: [^\s@,]+)?/g) || []).filter(text => text.length > 1
    && !mentioned.some(person => text.slice(1).toLocaleLowerCase().startsWith(String(person.name).toLocaleLowerCase().split(" ")[0])));
  const hint = [];
  if (ids.length) hint.push(ids.length === 1 ? `${effect(mentioned[0])}.` : "Each mention creates a note connection.");
  if (literal.length && !query.length) hint.push(`“${literal[0]}” is plain text, not a mention. Choose a person from the list to mention them.`);
  if (!hint.length && !disabled) hint.push(query.length > 0 && query.length < 3 ? "Keep typing — three letters are needed." : "Type @ and three letters, then choose a person. Only a chosen person becomes a mention.");
  const choose = person => onChange(replaceMentionQuery(value, person.name), [...ids, person.person_id]);
  return <div className="sf-mention-box">
    <Textarea autosize minRows={2} maxRows={8} label={label} placeholder={placeholder} value={value} disabled={disabled}
      aria-describedby={hintId} onChange={event => onChange(event.currentTarget.value, ids)} />
    {query.length >= 3 && <div className="sf-mention-sug" role="listbox" aria-label="People to mention">
      {suggestions.map(person => <button key={person.person_id} type="button" role="option" aria-selected="false" aria-label={`Mention ${person.name}`} className="sf-mention-cand" onClick={() => choose(person)}>
        <Portrait path={person.representative_image} /><span className="sf-mention-cand-name"><b>{person.name}</b>
          <small>{[person.metadata?.rank, person.metadata?.country].filter(Boolean).join(" · ") || "No details recorded"}</small></span>
        <small>Mention</small></button>)}
      {!suggestions.length && <p className="sf-mention-empty">Nobody active is called “{query}”. Archived people and people in the Bin cannot be mentioned.</p>}
    </div>}
    {mentioned.length > 0 && <div className="sf-mention-chips" aria-label="Mentioned people">
      {mentioned.map(person => <span key={person.person_id} className="sf-mention-chip" title={effect(person)}>
        <Portrait path={person.representative_image} /><span>{person.name}</span>
        {!disabled && <button type="button" aria-label={`Remove mention of ${person.name}`} title="Remove mention"
          onClick={() => onChange(value, ids.filter(id => id !== person.person_id))}><IconX size={10} /></button>}
      </span>)}
    </div>}
    <p id={hintId} className="sf-mention-hint">{hint.join(" ")}</p>
  </div>;
}
