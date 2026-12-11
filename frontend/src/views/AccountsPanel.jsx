import { useEffect, useRef, useState } from "react";
import { ActionIcon, Button, Checkbox, Group, Menu, Modal, PasswordInput, Stack, Text, TextInput } from "@mantine/core";
import { IconCheck, IconDots, IconKey, IconLock, IconPencil, IconPlus } from "@tabler/icons-react";

import { ConfirmDialog } from "../components/ConfirmDialog.jsx";
import { SfNote, SfSection, SfSheetSub, SfTag } from "../components/R4Layout.jsx";
import { useApiClient } from "../hooks/useApiClient.js";
import { formatSystemDate as formatDate } from "../utils.js";
import { ROLE_GUIDE, roleName, roleSummary, sortRoles } from "../utils/roles.js";
import { afterMenuReturnsFocus } from "../utils/menuFocus.js";

const STATUS_CLEAR_MS = 6000;

export function AccountsPanel({ currentUser }) {
  const { apiGet, apiPost } = useApiClient();
  const [users, setUsers] = useState([]);
  const [roleCatalog, setRoleCatalog] = useState([]);
  const [createOpen, setCreateOpen] = useState(false);
  const [editing, setEditing] = useState(null);
  const [resetting, setResetting] = useState(null);
  const [turningOff, setTurningOff] = useState(null);
  const [username, setUsername] = useState("");
  const [displayName, setDisplayName] = useState("");
  const [password, setPassword] = useState("");
  const [roles, setRoles] = useState(["viewer"]);
  const [busy, setBusy] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const noticeTimer = useRef(0);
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
  useEffect(() => { load(); return () => window.clearTimeout(noticeTimer.current); }, []);
  // Success is reported in place, beside the list it changed, so it never covers the controls.
  const announce = (message) => {
    window.clearTimeout(noticeTimer.current);
    setNotice(message);
    noticeTimer.current = window.setTimeout(() => setNotice(""), STATUS_CLEAR_MS);
  };
  const catalog = sortRoles(roleCatalog.map((role) => role.role)).map((role) => ({
    value: role,
    label: roleName(role),
    description: ROLE_GUIDE[role] || roleCatalog.find((item) => item.role === role)?.description || "",
  }));
  const clearForm = () => { setError(""); setUsername(""); setDisplayName(""); setPassword(""); setRoles(["viewer"]); };
  const replaceUser = (user) => setUsers((current) => current.map((item) => item.user_id === user.user_id ? user : item));
  const createUser = async () => {
    setBusy(true);
    setError("");
    try {
      const payload = await apiPost("/api/users", { username, display_name: displayName, password, roles }, { silent: true });
      setUsers((current) => [payload.user, ...current.filter((user) => user.user_id !== payload.user.user_id)]);
      announce(`Account created for ${payload.user.display_name || payload.user.username}. They choose their own password when they first sign in.`);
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
  };
  const update = async (user, changes) => {
    const payload = await apiPost("/api/users/update", {
      user_id: user.user_id, display_name: user.display_name, roles: user.roles, disabled: Boolean(user.disabled), ...changes,
    }, { silent: true });
    replaceUser(payload.user);
    return payload.user;
  };
  const saveUser = async () => {
    setBusy(true);
    setError("");
    try {
      const saved = await update(editing, { display_name: displayName, roles });
      announce(`${saved.display_name || saved.username} is now ${roleSummary(saved.roles)}. They will be asked to sign in again if their access changed.`);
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
      await apiPost("/api/users/reset-password", { user_id: resetting.user_id, password }, { silent: true });
      replaceUser({ ...resetting, must_change_password: true });
      announce(`Password reset for ${resetting.display_name || resetting.username}. Their other sessions were signed out.`);
      setResetting(null);
      setPassword("");
    } catch (failure) { setError(failure.message); }
    finally { setBusy(false); }
  };
  const turnOn = async (user) => {
    setError("");
    try {
      const saved = await update(user, { disabled: false });
      announce(`${saved.display_name || saved.username}’s account is turned on.`);
    } catch (failure) { setError(failure.message); }
  };
  const roleChoices = (
    <div role="group" aria-label="Roles" className="sf-role-choices">
      <div className="sf-label">What they can do</div>
      {catalog.map((role) => (
        <label key={role.value} className="sf-role-choice">
          <Checkbox
            checked={roles.includes(role.value)}
            disabled={busy}
            onChange={(event) => {
              const checked = event.currentTarget.checked;
              setRoles((current) => sortRoles(checked ? [...new Set([...current, role.value])] : current.filter((item) => item !== role.value)));
            }}
            aria-label={role.label}
          />
          <span><b>{role.label}</b><span className="sf-cap">{role.description}</span></span>
        </label>
      ))}
      <span className="sf-cap">Choose one or more. A person with several roles can do everything each role allows.</span>
    </div>
  );
  return (
    <div className="sf-accounts">
      <Group justify="space-between" wrap="nowrap" mb={12} gap={12}>
        <Text c="dimmed">Each person who uses SentriFace on this computer has their own account.</Text>
        <Button style={{ flexShrink: 0 }} leftSection={<IconPlus size={14} />} onClick={() => { clearForm(); setCreateOpen(true); }}>New account</Button>
      </Group>
      {notice ? <SfNote tone="pos" role="status" className="sf-accounts-notice">{notice}</SfNote> : null}
      {loading && <Text role="status" size="sm" c="dimmed" mb={8}>Loading accounts…</Text>}
      {error && !createOpen && !editing && !resetting && !turningOff && (
        <SfNote tone="crit" role="alert" className="sf-accounts-notice">{error} <Button variant="subtle" size="compact-xs" onClick={load}>Retry</Button></SfNote>
      )}
      <div className="sf-table-wrap">
        <table className="sf-list settings-accounts-table">
          <thead>
            <tr>
              <th>Name</th>
              <th>Sign-in name</th>
              <th>Role</th>
              <th>Status</th>
              <th>Last signed in</th>
              <th><span className="sr-only">Actions</span></th>
            </tr>
          </thead>
          <tbody>
            {users.map((user) => {
              const self = user.user_id === currentUser?.user_id;
              const name = user.display_name || user.username;
              return (
                <tr key={user.user_id} data-disabled={user.disabled || undefined}>
                  <td className="strong">{name}{self ? <SfTag className="sf-inline-tag">You</SfTag> : null}</td>
                  <td>{user.username}</td>
                  <td>{roleSummary(user.roles)}</td>
                  <td>
                    {user.disabled ? <SfTag>Turned off</SfTag>
                      : user.must_change_password ? <SfTag>Must choose a password</SfTag>
                        : <SfTag tone="pos">Active</SfTag>}
                  </td>
                  <td className="num" title={user.last_login_at ? new Date(user.last_login_at).toLocaleString() : undefined}>{user.last_login_at ? formatDate(user.last_login_at) : "Never"}</td>
                  <td className="end">
                    <Menu position="bottom-end" withinPortal shadow="md" returnFocus>
                      <Menu.Target>
                        <ActionIcon variant="subtle" color="gray" aria-label={`Actions for ${name}`}><IconDots size={16} /></ActionIcon>
                      </Menu.Target>
                      <Menu.Dropdown>
                        <Menu.Item leftSection={<IconPencil size={14} />} onClick={() => afterMenuReturnsFocus(() => openEdit(user))}>Change name or role…</Menu.Item>
                        <Menu.Item leftSection={<IconKey size={14} />} onClick={() => afterMenuReturnsFocus(() => { setError(""); setPassword(""); setResetting(user); })}>Reset password…</Menu.Item>
                        <Menu.Divider />
                        {user.disabled ? (
                          <Menu.Item leftSection={<IconCheck size={14} />} onClick={() => turnOn(user)}>Turn account back on</Menu.Item>
                        ) : (
                          <Menu.Item leftSection={<IconLock size={14} />} disabled={self} rightSection={self ? <Text size="xs" c="dimmed">This is you</Text> : null}
                            onClick={() => afterMenuReturnsFocus(() => { setError(""); setTurningOff(user); })}>Turn off account…</Menu.Item>
                        )}
                      </Menu.Dropdown>
                    </Menu>
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
      {catalog.length > 0 && (
        <SfSection title="What each role can do" headingId="machine-role-guide" className="sf-accounts-guide">
          <div className="sf-rows compact">
            {catalog.map((role) => (
              <div key={role.value} className="sf-r">
                <b className="sf-role-name">{role.label}</b>
                <span className="sf-muted">{role.description}</span>
              </div>
            ))}
          </div>
        </SfSection>
      )}
      <Modal opened={createOpen} onClose={() => { if (!busy) { setCreateOpen(false); clearForm(); } }} title="New account" centered size={560} closeOnEscape={!busy} closeOnClickOutside={!busy}>
        <Stack gap={12}>
          <SfSheetSub>The person signs in with a temporary password. They must choose a new password when they first sign in.</SfSheetSub>
          {error && <SfNote tone="crit" role="alert">{error}</SfNote>}
          <TextInput data-autofocus label="Full name" value={displayName} onChange={(event) => setDisplayName(event.currentTarget.value)} />
          <TextInput label="Sign-in name" placeholder="first.last" description="Letters, numbers, dots, dashes or underscores." inputWrapperOrder={["label", "input", "description", "error"]} value={username} onChange={(event) => setUsername(event.currentTarget.value)} />
          {roleChoices}
          <PasswordInput label="Temporary password" description="At least 12 characters. Tell them in person." inputWrapperOrder={["label", "input", "description", "error"]} value={password} onChange={(event) => setPassword(event.currentTarget.value)} />
          <Group justify="flex-end" gap={8}>
            <Button variant="default" disabled={busy} onClick={() => { setCreateOpen(false); clearForm(); }}>Cancel</Button>
            <Button loading={busy} disabled={!username.trim() || password.length < 12 || !roles.length} onClick={createUser}>Create account</Button>
          </Group>
        </Stack>
      </Modal>
      <Modal opened={Boolean(editing)} onClose={() => { if (!busy) { setEditing(null); clearForm(); } }} title={`Edit ${editing?.display_name || editing?.username || "account"}`} centered size={560}>
        <Stack gap={12}>
          <SfSheetSub>{editing?.username} · If their access changes, they are asked to sign in again.</SfSheetSub>
          {error && <SfNote tone="crit" role="alert">{error}</SfNote>}
          <TextInput data-autofocus label="Full name" value={displayName} onChange={(event) => setDisplayName(event.currentTarget.value)} />
          {roleChoices}
          <Group justify="flex-end" gap={8}>
            <Button variant="default" disabled={busy} onClick={() => { setEditing(null); clearForm(); }}>Cancel</Button>
            <Button loading={busy} disabled={!roles.length} onClick={saveUser}>Save</Button>
          </Group>
        </Stack>
      </Modal>
      <Modal opened={Boolean(resetting)} onClose={() => { if (!busy) { setResetting(null); setPassword(""); setError(""); } }} title={`Reset ${resetting?.display_name || resetting?.username || ""}’s password`} centered size={480}>
        <Stack gap={12}>
          <SfSheetSub>They are signed out and must choose a new password the next time they sign in. This also clears a sign-in lockout.</SfSheetSub>
          {error && <SfNote tone="crit" role="alert">{error}</SfNote>}
          <PasswordInput data-autofocus label="Temporary password" description="At least 12 characters. Tell them in person." inputWrapperOrder={["label", "input", "description", "error"]} value={password} onChange={(event) => setPassword(event.currentTarget.value)} />
          <Group justify="flex-end" gap={8}>
            <Button variant="default" disabled={busy} onClick={() => { setResetting(null); setPassword(""); setError(""); }}>Cancel</Button>
            <Button loading={busy} disabled={password.length < 12} onClick={resetPassword}>Reset password</Button>
          </Group>
        </Stack>
      </Modal>
      <ConfirmDialog
        opened={Boolean(turningOff)}
        tone="caution"
        icon={IconLock}
        title={`Turn off ${turningOff?.display_name || turningOff?.username || ""}’s account?`}
        message="They are signed out and cannot sign in. Their name stays on everything they recorded. You can turn the account back on."
        actionLabel="Turn off"
        failureNote="The account was not changed."
        onClose={() => setTurningOff(null)}
        onConfirm={async () => {
          const saved = await update(turningOff, { disabled: true });
          setTurningOff(null);
          announce(`${saved.display_name || saved.username}’s account is turned off.`);
        }}
      />
    </div>
  );
}
