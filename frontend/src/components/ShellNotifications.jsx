import { useEffect, useState } from "react";
import { ActionIcon, Box, Button, Group, Popover, Text } from "@mantine/core";
import { IconAlertTriangle, IconBell, IconX } from "@tabler/icons-react";

export function ShellNotifications({ notices, opened, onChange }) {
  const [read, setRead] = useState([]);
  const [dismissed, setDismissed] = useState([]);
  const ids = notices.map(({ id }) => id).join(" ");
  useEffect(() => {
    const active = new Set(ids.split(" "));
    setDismissed(current => current.filter(id => active.has(id)));
    setRead(current => opened ? [...active] : current.filter(id => active.has(id)));
  }, [ids, opened]);

  const visible = notices.filter(({ id }) => !dismissed.includes(id));
  const unread = visible.filter(({ id }) => !read.includes(id)).length;

  return (
    <Popover opened={opened} onChange={onChange} trapFocus returnFocus width={340} position="bottom-end" offset={8} shadow="md">
      <Popover.Target>
        <ActionIcon variant="subtle" size={36} onClick={() => onChange(!opened)}
          aria-label={unread ? `Notifications, ${unread} unread` : "Notifications"} title="Notifications"
          aria-expanded={opened} className="shell-notification-button">
          <IconBell size={18} />
          {unread > 0 && <span aria-hidden="true" className="shell-notification-count">{unread}</span>}
        </ActionIcon>
      </Popover.Target>
      <Popover.Dropdown className="shell-notification-popover" aria-label="Notifications">
        <Text size="sm" fw={650} tabIndex={-1} data-autofocus className="shell-notification-title">Notifications</Text>
        {!visible.length && <Text size="sm" c="dimmed" className="shell-notification-row">You’re all caught up.</Text>}
        {visible.map(({ id, color, title, body, action, actionLabel }) => (
          <Box key={id} className="shell-notification-row" data-color={color}>
            <Group align="flex-start" wrap="nowrap" gap="sm">
              <IconAlertTriangle size={16} className="shell-notification-icon" aria-hidden="true" />
              <Box style={{ flex: 1 }}>
                <Text size="sm" fw={600}>{title}</Text>
                <Text size="xs" c="dimmed">{body}</Text>
                {action && <Button variant="subtle" size="compact-xs" onClick={() => { onChange(false); action(); }}>{actionLabel}</Button>}
              </Box>
              <ActionIcon variant="subtle" color="gray" size="sm" aria-label={`Dismiss ${title}`} onClick={event => {
                event.currentTarget.closest(".shell-notification-popover")?.querySelector("[data-autofocus]")?.focus();
                setDismissed(current => [...current, id]);
              }}><IconX size={14} /></ActionIcon>
            </Group>
          </Box>
        ))}
      </Popover.Dropdown>
    </Popover>
  );
}
