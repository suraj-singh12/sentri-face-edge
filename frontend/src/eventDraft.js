export function eventToApi(values) {
  return {
    date: values.date || "",
    time: values.timePrecision === "unknown" ? "" : values.time || "",
    end_time: values.timePrecision === "exact" ? values.endTime || "" : "",
    time_precision: values.timePrecision || "unknown",
    place_seen: values.placeSeen || "",
    event_occasion: values.eventOccasion || "",
    event_context: values.eventContext || "unknown",
    event_notes: values.eventNotes || "",
    event_mentioned_person_ids: values.eventMentionedPersonIds || [],
  };
}

export function eventFromApi(details) {
  return {
    date: details.date || "",
    time: details.time || "",
    endTime: details.end_time || "",
    timePrecision: details.time_precision || "unknown",
    placeSeen: details.place_seen || "",
    eventOccasion: details.event_occasion || "",
    eventContext: details.event_context || "unknown",
    eventNotes: details.event_notes || "",
    eventMentionedPersonIds: details.event_mentioned_person_ids || [],
  };
}
