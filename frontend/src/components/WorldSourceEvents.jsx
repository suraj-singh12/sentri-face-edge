import { Button, Stack, Text } from "@mantine/core";
import { formatEventDate } from "../utils.js";

export function WorldSourceEvents({ events, total, onOpenEvent }) {
  if (!events?.length || !onOpenEvent) return null;
  const preview = events.slice(0, 5);
  return <Stack gap={4}>
    <Text component="h3" size="xs" fw={600}>Source Events</Text>
    {preview.map(event => <Button key={event.event_id} variant="subtle" size="compact-xs"
      className="explore-inspector-source" onClick={() => onOpenEvent(event.event_id)}>
      {[event.occasion || "Saved Event", formatEventDate(event.event_time ? event.event_time.date : event.occurred_at), event.location].filter(Boolean).join(" · ")}
    </Button>)}
    {total > preview.length && <Text size="xs" c="dimmed">More results available in supporting proof.</Text>}
  </Stack>;
}
