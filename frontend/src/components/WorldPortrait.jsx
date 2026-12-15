import { Avatar } from "@mantine/core";
import { mediaUrl } from "../utils.js";

export function WorldPortrait({ person, size = 32 }) {
  if (!person) return null;
  const portrait = person.display?.portrait;
  return <Avatar
    src={portrait?.availability === "AVAILABLE" && portrait.media_reference ? mediaUrl(portrait.media_reference) : null}
    name={person.display_name}
    color="initials"
    size={size}
    radius="xl"
    data-portrait-state={portrait?.availability || "NO_PORTRAIT"}
    aria-hidden="true"
  />;
}
