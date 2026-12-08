import { useEffect, useState } from "react";
import { Alert, Badge, Box, Button, Card, Group, Modal, MultiSelect, PasswordInput, Stack, Switch, Table, Text, TextInput, Title } from "@mantine/core";

import { useApiClient } from "../hooks/useApiClient.js";
import { formatSavedTime } from "../utils.js";

export function AccountsPanel({ currentUser }) {
  const { apiGet, apiPost, showToast } = useApiClient();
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
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const load = async () => {
    setLoading(true);
    setError("");
    try {
      const payload = await apiGet("/api/users", { silent: true });
      setUsers(payload.users || []);
      setRoleCatalog(payload.roles || []);
    } catch (failure) {
      setError(failure.message);
    } finally { setLoading(false); }
  };
  useEffect(() => { load(); }, []);
  const roleOptions = roleCatalog.map((role) => ({ value: role.role, label: role.role[0].toUpperCase() + role.role.slice(1), description: role.description }));
  const clearForm = () => { setError(""); setUsername(""); setDisplayName(""); setPassword(""); setRoles(["viewer"]); setDisabled(false); };
  const createUser = async () => {
    setBusy(true);
    setError("");
    try {
      const payload = await apiPost("/api/users", { username, display_name: displayName, password, roles }, { silent: true });
      setUsers((current) => [payload.user, ...current.filter((user) => user.user_id !== payload.user.user_id)]);
      showToast("Account created");
      setCreateOpen(false);
      clearForm();
    } catch (failure) { setError(failure.message); }
    finally { setBusy(false); }
  };
  const openEdit = (user) => {
    setError("");
    setEditing(user);
    setDisplayName(user.display_name || "");
    setRoles(user.roles || []);
    setDisabled(Boolean(user.disabled));
    setPassword("");
  };
  const saveUser = async () => {
    setBusy(true);
    setError("");
    try {
      const payload = await apiPost("/api/users/update", { user_id: editing.user_id, display_name: displayName, roles, disabled }, { silent: true });
      setUsers((current) => current.map((user) => user.user_id === payload.user.user_id ? payload.user : user));
      showToast("Account updated");
      setEditing(null);
      clearForm();
    } catch (failure) { setError(failure.message); }
    finally { setBusy(false); }
  };
  const resetPassword = async () => {
    if (password.length < 12) return;
    setBusy(true);
    setError("");
    try {
      await apiPost("/api/users/reset-password", { user_id: editing.user_id, password }, { silent: true });
      showToast("Password reset; existing sessions were signed out");
      setUsers((current) => current.map((user) => user.user_id === editing.user_id ? { ...user, must_change_password: true } : user));
      setPassword("");
    } catch (failure) { setError(failure.message); }
    finally { setBusy(false); }
  };
  return (
    <Stack gap="md">
      <Group justify="space-between" align="flex-start"><Box><Title order={2}>User accounts</Title><Text size="sm" c="dimmed">Accounts belong to this computer. Each person signs in with their own password.</Text></Box><Button onClick={() => { clearForm(); setCreateOpen(true); }}>Add account</Button></Group>
      {loading && <Text role="status" size="sm" c="dimmed">Loading accounts…</Text>}
      {error && !createOpen && !editing && <Alert role="alert" color="red">{error} <Button variant="subtle" size="compact-xs" onClick={load}>Retry</Button></Alert>}
      <Card withBorder padding={0}><Table.ScrollContainer minWidth={650}>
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
      </Table.ScrollContainer></Card>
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
      <Modal opened={createOpen} onClose={() => { if (!busy) { setCreateOpen(false); clearForm(); } }} title="Create account" centered closeOnEscape={!busy} closeOnClickOutside={!busy}>
        <Stack>
          <Text size="sm" c="dimmed">Set a temporary password and choose the roles this person needs.</Text>
          {error && <Alert role="alert" color="red">{error}</Alert>}
          <TextInput data-autofocus label="Username" value={username} onChange={(event) => setUsername(event.currentTarget.value)} /><TextInput label="Display name" value={displayName} onChange={(event) => setDisplayName(event.currentTarget.value)} /><PasswordInput label="Temporary password" description="At least 12 characters. They must choose a new password when they first sign in." value={password} onChange={(event) => setPassword(event.currentTarget.value)} /><MultiSelect label="Roles" data={roleOptions} value={roles} onChange={setRoles} searchable /><Group justify="flex-end"><Button variant="default" disabled={busy} onClick={() => { setCreateOpen(false); clearForm(); }}>Cancel</Button><Button loading={busy} disabled={!username.trim() || password.length < 12 || !roles.length} onClick={createUser}>Create</Button></Group></Stack>
      </Modal>
      <Modal opened={Boolean(editing)} onClose={() => { if (!busy) { setEditing(null); clearForm(); } }} title={`Manage ${editing?.username || "account"}`} centered>
        <Stack>{error && <Alert role="alert" color="red">{error}</Alert>}<TextInput data-autofocus label="Display name" value={displayName} onChange={(event) => setDisplayName(event.currentTarget.value)} /><MultiSelect label="Roles" data={roleOptions} value={roles} onChange={setRoles} searchable /><Switch label="Disable this account" checked={disabled} onChange={(event) => setDisabled(event.currentTarget.checked)} /><Group justify="flex-end"><Button variant="default" disabled={busy} onClick={() => { setEditing(null); clearForm(); }}>Cancel</Button><Button loading={busy} disabled={!roles.length} onClick={saveUser}>Save roles</Button></Group><Card withBorder><Text fw={700}>Administrator password reset</Text><Text size="xs" c="dimmed" mb="sm">Resets failed-login lockout and signs out all sessions for this account.</Text><PasswordInput label="Temporary password" description="At least 12 characters. They must choose a new password when they next sign in." value={password} onChange={(event) => setPassword(event.currentTarget.value)} /><Button mt="sm" variant="light" color="orange" loading={busy} disabled={password.length < 12} onClick={resetPassword}>Reset password</Button></Card></Stack>
      </Modal>
    </Stack>
  );
}
