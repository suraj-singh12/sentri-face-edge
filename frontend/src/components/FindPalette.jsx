import { useEffect, useId, useRef, useState } from "react";
import { Avatar, Button, Group, Modal, TextInput } from "@mantine/core";
import { IconCalendar, IconCamera, IconMapPin, IconNetwork, IconPhoto, IconSearch, IconSettings, IconUsers } from "@tabler/icons-react";
import { formatEventWhen, mediaUrl, tabLabel } from "../utils.js";

const destinationIcons = {
  recognize: IconCamera, queue: IconPhoto, people: IconUsers,
  encounters: IconCalendar, world: IconNetwork, debug: IconSettings,
};
const categories = { destination: "Go to", person: "People", event: "Events", place: "Places" };

function formatResults({ people, events, places }) {
  return [
    ...people.map(person => ({
      kind: "person", id: person.person_id, name: person.name, portrait: person.portrait,
      description: [person.rank, person.country].filter(Boolean).join(" · ") || "Person",
    })),
    ...events.map(event => ({
      kind: "event", id: event.observation_id, name: event.occasion || "Unnamed Event", portrait: event.cover,
      description: [formatEventWhen(event.event_time), event.location].filter(Boolean).join(" · "),
    })),
    ...places.map(place => ({ kind: "place", id: place, name: place, description: "Events at this place" })),
  ];
}

export function FindPalette({ opened, onClose, onChoose, search, views }) {
  const listId = useId();
  const listRef = useRef(null);
  const inputRef = useRef(null);
  const [query, setQuery] = useState("");
  const [active, setActive] = useState(0);
  const [response, setResponse] = useState(null);
  const [attempt, setAttempt] = useState(0);
  const needle = query.trim();
  const current = response?.query === needle && response.attempt === attempt ? response : null;
  const pending = Boolean(needle && !current);
  const results = needle ? current?.results || [] : views.map(view => ({
    kind: "destination", id: view, name: tabLabel(view), description: "Go to",
  }));
  const index = Math.min(active, Math.max(0, results.length - 1));

  useEffect(() => {
    if (!opened || !needle) return undefined;
    const controller = new AbortController();
    const timer = window.setTimeout(async () => {
      try {
        const results = formatResults(await search(needle, controller.signal));
        if (!controller.signal.aborted) setResponse({ query: needle, attempt, results });
      } catch {
        if (!controller.signal.aborted) setResponse({ query: needle, attempt, error: true });
      }
    }, 180);
    return () => { window.clearTimeout(timer); controller.abort(); };
  }, [opened, needle, attempt, search]);

  const close = () => {
    setQuery("");
    setActive(0);
    setResponse(null);
    onClose();
  };
  const choose = item => {
    close();
    onChoose(item);
  };
  const handleKeys = event => {
    if (event.key === "Enter" && results[index]) {
      event.preventDefault();
      choose(results[index]);
    } else if (event.key === "ArrowDown" || event.key === "ArrowUp") {
      event.preventDefault();
      const next = Math.min(Math.max(0, results.length - 1), Math.max(0, index + (event.key === "ArrowDown" ? 1 : -1)));
      setActive(next);
      listRef.current?.children[next]?.scrollIntoView({ block: "nearest" });
    }
  };
  return <Modal opened={opened} onClose={close} title="Find" size={600} classNames={{ content: "find-palette", header: "find-heading", body: "find-body" }}>
    <TextInput ref={inputRef} data-autofocus placeholder="Find a person, Event or place…" aria-label="Find a person, Event or place"
      role="combobox" aria-autocomplete="list" aria-controls={listId} aria-expanded={Boolean(results.length)}
      aria-activedescendant={results.length ? `${listId}-${index}` : undefined}
      leftSection={<IconSearch size={17} />} autoComplete="off" maxLength={80} value={query}
      onChange={event => {
        const value = event.currentTarget.value;
        setQuery(value);
        if (value.trim() !== needle) {
          setActive(0);
          setResponse(null);
        }
      }}
      onKeyDown={handleKeys} />
    <ul ref={listRef} id={listId} role="listbox" aria-label="Find results" className="find-results">
      {results.map((item, i) => {
        const Icon = item.kind === "event" ? IconCalendar : item.kind === "place" ? IconMapPin : destinationIcons[item.id] || IconSearch;
        return <li key={`${item.kind}:${item.id}`} id={`${listId}-${i}`} role="option" aria-selected={i === index}
          className={results[i - 1]?.kind !== item.kind ? "find-category-start" : undefined}
          onMouseMove={() => setActive(i)} onMouseDown={event => event.preventDefault()} onClick={() => choose(item)}>
          {item.portrait || item.kind === "person" ? <Avatar size={28} src={item.portrait ? mediaUrl(item.portrait) : null} name={item.name} color="initials" aria-hidden="true" />
            : <span className="find-result-icon" aria-hidden="true"><Icon size={17} /></span>}
          <span className="find-result-text"><span>{item.name}</span>{item.kind !== "destination" && <small>{item.description}</small>}</span>
          <small className="find-result-category">{categories[item.kind]}</small>
        </li>;
      })}
    </ul>
    {pending && <div className="find-status" role="status">Searching…</div>}
    {current?.error
      ? <Group justify="space-between" className="find-status"><span role="alert">Could not load results.</span><Button size="compact-sm" variant="subtle" onClick={() => {
        inputRef.current?.focus();
        setAttempt(value => value + 1);
      }}>Retry</Button></Group>
      : current && !results.length && <div className="find-status" role="status">No results for “{needle}”.</div>}
  </Modal>;
}
