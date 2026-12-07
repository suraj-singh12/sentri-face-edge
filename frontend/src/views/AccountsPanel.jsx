import { useEffect, useState } from "react";
import { Alert, Badge, Box, Button, Card, Group, Modal, MultiSelect, PasswordInput, Stack, Switch, Table, Text, TextInput, Title } from "@mantine/core";

import { useApiClient } from "../hooks/useApiClient.js";
import { formatSavedTime } from "../utils.js";

export function AccountsPanel({ currentUser }) {
  const { apiGet, apiPost, guarded, showToast } = useApiClient();
  const [users, setUsers] = useState([]);
  const [roleCatalog, setRoleCatalog] = useState([]);
  const [createOpen, setCreateOpen] = useState(false);
  const [editing, setEditing] = useState(null);
  const [username, setUsername] = useState("");
  const [displayName, setDisplayName] = useState("");
  const [password, setPassword] = useState("");
  const [roles, setRoles] = useState(["viewer"]);
  const [disabled, setDisabled] = useState(false);
  const [busy, setBusy] = useState(false);
  const load = async () => {
    const payload = await apiGet("/api/users");
    setUsers(payload.users || []);
    setRoleCatalog(payload.roles || []);
  };
  useEffect(() => { guarded(load)(); }, []);
  const roleOptions = roleCatalog.map((role) => ({ value: role.role, label: role.role[0].toUpperCase() + role.role.slice(1), description: role.description }));
  const clearForm = () => { setUsername(""); setDisplayName(""); setPassword(""); setRoles(["viewer"]); setDisabled(false); };
  const createUser = async () => {
    setBusy(true);
    try {
      const payload = await apiPost("/api/users", { username, display_name: displayName, password, roles });
      setUsers((current) => [payload.user, ...current.filter((user) => user.user_id !== payload.user.user_id)]);
      showToast("Machine account created");
      setCreateOpen(false);
      clearForm();
    } finally { setBusy(false); }
  };
  const openEdit = (user) => {
    setEditing(user);
    setDisplayName(user.display_name || "");
    setRoles(user.roles || []);
    setDisabled(Boolean(user.disabled));
    setPassword("");
  };
  const saveUser = async () => {
    setBusy(true);
    try {
      const payload = await apiPost("/api/users/update", { user_id: editing.user_id, display_name: displayName, roles, disabled });
      setUsers((current) => current.map((user) => user.user_id === payload.user.user_id ? payload.user : user));
      showToast("Account roles updated");
      setEditing(null);
      clearForm();
    } finally { setBusy(false); }
  };
  const resetPassword = async () => {
    if (password.length < 12) return;
    setBusy(true);
    try {
      await apiPost("/api/users/reset-password", { user_id: editing.user_id, password });
      showToast("Password reset; existing sessions were signed out");
      setUsers((current) => current.map((user) => user.user_id === editing.user_id ? { ...user, must_change_password: true } : user));
      setPassword("");
    } finally { setBusy(false); }
  };
  return (
    <Stack gap="md">
      <Group justify="space-between" align="flex-start"><Box><Title order={3} size="h4">User accounts</Title><Text size="sm" c="dimmed">Accounts belong to this computer. Each person signs in with their own password.</Text></Box><Button onClick={() => { clearForm(); setCreateOpen(true); }}>Add account</Button></Group>
      <Table.ScrollContainer minWidth={650}>
        <Table verticalSpacing="sm" className="settings-accounts-table">
          <Table.Thead>
            <Table.Tr>
              <Table.Th>Name</Table.Th>
              <Table.Th>Sign-in name</Table.Th>
              <Table.Th>Roles</Table.Th>
              <Table.Th>Status</Table.Th>
              <Table.Th>Last signed in</Table.Th>
              <Table.Th><span className="sr-only">Actions</span></Table.Th>
            </Table.Tr>
          </Table.Thead>
          <Table.Tbody>
            {users.map(user => (
              <Table.Tr key={user.user_id}>
                <Table.Td><Text fw={600}>{user.display_name}</Text>{user.user_id === currentUser?.user_id && <Text size="xs" c="dimmed">Current account</Text>}</Table.Td>
                <Table.Td>{user.username}</Table.Td>
                <Table.Td><Group gap={4}>{user.roles.map(role => <Badge key={role} variant="light">{role}</Badge>)}</Group></Table.Td>
                <Table.Td><Stack gap={4}><Badge color={user.disabled ? "red" : "teal"}>{user.disabled ? "Disabled" : "Enabled"}</Badge>{user.must_change_password ? <Badge color="orange" variant="light">Must change password</Badge> : null}</Stack></Table.Td>
                <Table.Td>{user.last_login_at ? formatSavedTime(user.last_login_at) : "Never"}</Table.Td>
                <Table.Td><Button variant="default" size="compact-sm" aria-label={`Manage ${user.username}`} onClick={() => openEdit(user)}>Manage</Button></Table.Td>
              </Table.Tr>
            ))}
          </Table.Tbody>
        </Table>
      </Table.ScrollContainer>
      {roleOptions.length > 0 && (
        <Stack component="section" aria-labelledby="machine-role-guide" gap="xs">
          <Title id="machine-role-guide" order={4} size="h5">What each role can do</Title>
          <Card withBorder className="settings-profile-rows">
            {roleOptions.map(role => (
              <Group key={role.value} align="baseline" className="settings-profile-line">
                <Text size="sm" fw={600}>{role.label}</Text>
                <Text size="sm" c="dimmed">{role.description}</Text>
              </Group>
            ))}
          </Card>
        </Stack>
      )}
      <Modal opened={createOpen} onClose={() => setCreateOpen(false)} title="Add machine account" centered>
        <Stack><TextInput label="Username" value={username} onChange={(event) => setUsername(event.currentTarget.value)} /><TextInput label="Display name" value={displayName} onChange={(event) => setDisplayName(event.currentTarget.value)} /><PasswordInput label="Temporary password" description="At least 12 characters. They must choose a new password when they first sign in." value={password} onChange={(event) => setPassword(event.currentTarget.value)} /><MultiSelect label="Roles" data={roleOptions} value={roles} onChange={setRoles} searchable /><Group justify="flex-end"><Button variant="default" onClick={() => setCreateOpen(false)}>Cancel</Button><Button loading={busy} disabled={!username || password.length < 12 || !roles.length} onClick={guarded(createUser)}>Create</Button></Group></Stack>
      </Modal>
      <Modal opened={Boolean(editing)} onClose={() => setEditing(null)} title={`Manage ${editing?.username || "account"}`} centered>
        <Stack><TextInput label="Display name" value={displayName} onChange={(event) => setDisplayName(event.currentTarget.value)} /><MultiSelect label="Roles" data={roleOptions} value={roles} onChange={setRoles} searchable /><Switch label="Disable this account" checked={disabled} onChange={(event) => setDisabled(event.currentTarget.checked)} /><Group justify="flex-end"><Button variant="default" onClick={() => setEditing(null)}>Cancel</Button><Button loading={busy} disabled={!roles.length} onClick={guarded(saveUser)}>Save roles</Button></Group><Card withBorder><Text fw={700}>Administrator password reset</Text><Text size="xs" c="dimmed" mb="sm">Resets failed-login lockout and signs out all sessions for this account.</Text><PasswordInput label="Temporary password" description="At least 12 characters. They must choose a new password when they next sign in." value={password} onChange={(event) => setPassword(event.currentTarget.value)} /><Button mt="sm" variant="light" color="orange" loading={busy} disabled={password.length < 12} onClick={guarded(resetPassword)}>Reset password</Button></Card></Stack>
      </Modal>
    </Stack>
  );
}
