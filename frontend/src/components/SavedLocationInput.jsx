import { useCallback, useEffect, useRef, useState } from "react";
import { Autocomplete, Badge, Button, MultiSelect, Stack, Text } from "@mantine/core";
import { useApiClient } from "../hooks/useApiClient.js";
import { buildWorldScopeQuery, requireWorldDiscoveryContract } from "../utils/world.js";

const MIN_QUERY = 3;

export function normalizeLocation(value) {
  return String(value || "").trim().replace(/\s+/gu, " ");
}

// Saved matches come first; only when nothing matches is the typed text offered as a new location.
export function locationOptions(query, saved, { loading = false, loaded = false } = {}) {
  if (Array.from(query).length < MIN_QUERY || loading || !loaded) return saved;
  return saved.length ? saved : [query];
}

function useSavedLocations(apiGet, value) {
  const query = normalizeLocation(value);
  const [state, setState] = useState({ values: [], data: null });
  const request = useRef(null);
  const load = useCallback(async (cursor = null, previous = null) => {
    request.current?.abort();
    const abort = new AbortController();
    request.current = abort;
    setState(current => ({ ...current, query, loading: true, error: null }));
    try {
      const collection = "LOCATION_SUGGESTIONS";
      const path = buildWorldScopeQuery({
        collection, locationQuery: query, cursor, revision: previous?.graph_revision, asOf: previous?.as_of,
      });
      const data = requireWorldDiscoveryContract(
        await apiGet(path, { signal: abort.signal, dedupe: false, silent: true }),
        { collection, revision: previous?.graph_revision },
      );
      if (!abort.signal.aborted) {
        setState({ query, values: data.available_facets.locations.map(item => item.value), data, loading: false });
      }
    } catch (error) {
      if (!abort.signal.aborted) setState({ query, values: [], loading: false, error });
    }
  }, [apiGet, query]);
  useEffect(() => {
    request.current?.abort();
    setState({ values: [], data: null });
    if (Array.from(query).length < MIN_QUERY) return;
    const timer = setTimeout(() => load(), 200);
    return () => { clearTimeout(timer); request.current?.abort(); };
  }, [load, query]);
  const current = state.query === query ? state : { values: [], data: null };
  return { query, state: current, next: () => load(current.data.next_cursor, current.data) };
}

// Search across saved locations, including matches outside the bounded facet page.
export function SavedLocationFilter({ apiGet, label, value, onChange, facets }) {
  const [search, setSearch] = useState("");
  const input = useRef(null);
  const nextButton = useRef(null);
  const paging = useRef(false);
  const { query, state, next } = useSavedLocations(apiGet, search);
  const searching = Array.from(query).length >= MIN_QUERY;
  const matches = searching ? state.values : facets.map(item => item.value);
  const options = [...new Set([...value, ...matches])];
  return <Stack gap={3} className="world-filter-location">
    <MultiSelect ref={input} label={label} size="xs" searchable clearable value={value} onChange={onChange}
      data={options} searchValue={search}
      filter={searching ? ({ options: all }) => all.filter(option => matches.includes(option.value)) : undefined}
      onBlur={event => { paging.current = Boolean(nextButton.current && event.relatedTarget === nextButton.current); }}
      onSearchChange={text => {
        // MultiSelect clears the search on blur, including Tab to its pager.
        if (!paging.current || text) setSearch(text);
        paging.current = false;
      }}
      placeholder="All locations" maxDropdownHeight={240}
      nothingFoundMessage={state.loading ? "Loading saved locations…" : "No matching saved location"} />
    {state.error && <Text size="xs" role="alert">Saved locations unavailable.</Text>}
    {state.data?.has_more && <Button ref={nextButton} size="compact-xs" variant="subtle"
      onMouseDown={event => event.preventDefault()}
      onClick={() => { input.current?.focus(); next(); }}>Next saved locations</Button>}
  </Stack>;
}

// Suggestions are reads of successfully saved Encounters. This input never registers a value.
export function SavedLocationInput({ value, onChange, required, label = "Location", placeholder, leftSection, error }) {
  const { apiGet } = useApiClient();
  const { query, state, next } = useSavedLocations(apiGet, value);
  const isNew = (option) => !state.values.includes(option);
  const options = locationOptions(query, state.values, { loading: state.loading, loaded: Boolean(state.data) });
  const saved = state.values.some((item) => item.toLocaleLowerCase() === query.toLocaleLowerCase());
  return (
    <Stack gap={4}>
      <Autocomplete
        required={required}
        label={label}
        placeholder={placeholder}
        leftSection={leftSection}
        error={error}
        value={value}
        onChange={onChange}
        data={options}
        limit={100}
        filter={({ options: all }) => all}
        renderOption={({ option }) => isNew(option.value) ? <Text size="sm">Create “{option.value}”</Text> : <Text size="sm">{option.value}</Text>}
        description={state.loading ? "Loading saved locations…" : "Type 3 letters to see saved locations. Pick one to reuse it, or create a new one."}
        // Issue #122 A4: the hint sits under the field so the input lines up with its neighbours.
        inputWrapperOrder={["label", "input", "description", "error"]}
      />
      {saved && <Badge size="xs" variant="light">Saved location</Badge>}
      {state.error && <Text size="xs" c="red">Saved locations unavailable. You can still enter a location.</Text>}
      {state.data?.has_more && <Button size="compact-xs" variant="subtle" onClick={next}>Next saved locations</Button>}
    </Stack>
  );
}
