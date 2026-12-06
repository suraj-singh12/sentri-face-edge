import { Fragment } from "react";
import { ActionIcon, Avatar, Box, Group, Menu, Text, Tooltip, UnstyledButton } from "@mantine/core";
import { IconCalendarEvent, IconCamera, IconChevronDown, IconKey, IconLayoutSidebar, IconLogout, IconLibraryPhoto, IconSettings, IconSocial, IconUsers } from "@tabler/icons-react";
import { tabLabel } from "../utils.js";

const GROUPS = [
  ["Identify", [["recognize", IconCamera], ["queue", IconLibraryPhoto]]],
  ["Library", [["people", IconUsers], ["encounters", IconCalendarEvent]]],
  ["Connections", [["world", IconSocial]]],
];

export function ShellSidebar({ visibleViews, selectedView, onNavigate, collapsed, onToggle, user, accountRef, onChangePassword, onLogout, backupAttention, unresolvedFaceCount, peopleCollection, onPeopleCollection, people = [], peopleCounts, archivedPeople = [], removedFaceCount = 0, canDestroy = false }) {
  const destination = ([view, Icon]) => {
    if (!visibleViews.includes(view)) return null;
    const label = tabLabel(view);
    const count = view === "queue" ? unresolvedFaceCount : null;
    const description = count > 0 ? `${count} unresolved ${count === 1 ? "face" : "faces"}` : "";
    return (
      <Tooltip key={view} label={[label, description].filter(Boolean).join(" · ")} position="right" disabled={!collapsed} openDelay={180}>
        <UnstyledButton
          className="shell-destination"
          aria-label={label}
          aria-description={description || undefined}
          aria-current={selectedView === view ? "page" : undefined}
          onClick={() => onNavigate(view)}
        >
          <Icon size={18} stroke={1.7} aria-hidden="true" />
          <span className="shell-nav-label">{label}</span>
          {count > 0 && <span className="shell-review-count" aria-hidden="true">{count > 99 && collapsed ? "99+" : count}</span>}
          {view === "debug" && backupAttention && <span className="shell-attention" title="Backups need attention" />}
        </UnstyledButton>
      </Tooltip>
    );
  };

  const collections = [
    ["favorites", "Favorites", peopleCounts?.favorites ?? people.filter(person => person.favorite).length],
    ["withoutPhotos", "No photo", peopleCounts?.withoutPhotos ?? people.filter(person => person.biometric_status !== "ENROLLED").length],
    ["archived", "Archived", peopleCounts?.archived ?? archivedPeople.filter(person => person.lifecycle_status !== "DELETED").length],
    ["bin", "Bin", peopleCounts?.bin ?? archivedPeople.filter(person => person.lifecycle_status === "DELETED").length],
    ...(canDestroy ? [["deleted", "Removed faces", removedFaceCount]] : []),
  ];
  const collectionLinks = <div className="shell-people-collections" aria-label="People collections">{collections.map(([value, label, count]) => <UnstyledButton key={value} aria-current={selectedView === "people" && peopleCollection === value ? "page" : undefined} onClick={() => onPeopleCollection(value)}><span>{label}</span><span>{count}</span></UnstyledButton>)}</div>;
  return (
    <aside className="shell-sidebar">
      <div className="shell-brand">
        <img src="/sentriface-icon-64.png" alt="SentriFace Edge" width="28" height="28" />
        <div className="shell-brand-copy" aria-hidden="true"><strong>SentriFace Edge</strong><small>Works offline on this computer</small></div>
        <Tooltip label={collapsed ? "Expand sidebar" : "Collapse sidebar"} position="right">
          <ActionIcon variant="subtle" color="gray" aria-label={collapsed ? "Expand sidebar" : "Collapse sidebar"} aria-expanded={!collapsed} aria-controls="shell-navigation" onClick={onToggle}>
            <IconLayoutSidebar size={17} />
          </ActionIcon>
        </Tooltip>
      </div>
      <nav id="shell-navigation" aria-label="Main navigation">
        <div className="shell-groups">
          {GROUPS.filter(([, items]) => items.some(([view]) => visibleViews.includes(view))).map(([group, items]) => (
            <div key={group} role="group" aria-label={group} className="shell-group">
              <div aria-hidden="true" className="shell-group-title">{group}</div>
              {items.map(([view, Icon]) => <Fragment key={view}>{destination([view, Icon])}{view === "people" && visibleViews.includes("people") && (
                collapsed ? <Menu position="right-start"><Menu.Target><UnstyledButton className="shell-collection-toggle" aria-label="People collections"><IconChevronDown size={13} /></UnstyledButton></Menu.Target><Menu.Dropdown>{collections.map(([value, label, count]) => <Menu.Item key={value} onClick={() => onPeopleCollection(value)}>{label} · {count}</Menu.Item>)}</Menu.Dropdown></Menu> : collectionLinks
              )}</Fragment>)}
            </div>
          ))}
        </div>
        {destination(["debug", IconSettings])}
      </nav>
      <Menu shadow="md" width={220} position="right-end" offset={8}>
        <Menu.Target>
          <UnstyledButton ref={accountRef} className="shell-account" aria-label="Open account menu">
            <Group gap="xs" wrap="nowrap">
              <Avatar size={28} radius="xl" color="teal" variant="light">
                {accountInitials(user.display_name || user.username)}
              </Avatar>
              <Box miw={0} className="shell-account-copy">
                <Text size="sm" fw={600} lh={1.15} truncate>{user.display_name || user.username}</Text>
                <Text size="xs" c="dimmed" lh={1.15} tt="capitalize" truncate>{(user.roles || []).join(" · ")}</Text>
              </Box>
              <IconChevronDown size={15} className="shell-account-chevron" aria-hidden="true" />
            </Group>
          </UnstyledButton>
        </Menu.Target>
        <Menu.Dropdown>
          <Menu.Label>Account</Menu.Label>
          <Menu.Item leftSection={<IconKey size={16} />} onClick={onChangePassword}>Change password</Menu.Item>
          <Menu.Divider />
          <Menu.Item color="red" leftSection={<IconLogout size={16} />} onClick={onLogout}>Sign out</Menu.Item>
        </Menu.Dropdown>
      </Menu>
    </aside>
  );
}

function accountInitials(value) {
  const words = String(value || "U").trim().split(/\s+/).filter(Boolean);
  return words.slice(0, 2).map((word) => word[0]).join("").toUpperCase() || "U";
}
