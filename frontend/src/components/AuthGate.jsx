import { useCallback, useEffect, useRef, useState } from "react";
import { Button, Center, Loader, PasswordInput, Stack, Text, TextInput } from "@mantine/core";
import { IconAppWindow, IconKey, IconLock, IconRefresh } from "@tabler/icons-react";

import { RELOADED_FROM_WINDOW_ID, rememberWindowForReload, releaseWindow, useApiClient } from "../hooks/useApiClient.js";
import { requiredFieldErrors } from "../utils.js";
import { flushDrafts } from "../draftCheckpoint.js";
import { AdmissionGate, GateActions, GateNotice, PasswordGuidance, SetupSteps } from "./AdmissionGate.jsx";

export function AuthGate({ children }) {
  const { apiGet, apiPost, showToast } = useApiClient();
  const [status, setStatus] = useState(null);
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState("");
  const [username, setUsername] = useState("");
  const [displayName, setDisplayName] = useState("");
  const [password, setPassword] = useState("");
  const [confirmation, setConfirmation] = useState("");
  const [fieldErrors, setFieldErrors] = useState({});
  const [reloadRequired, setReloadRequired] = useState(false);
  const [newPassword, setNewPassword] = useState("");
  const [newPasswordConfirmation, setNewPasswordConfirmation] = useState("");
  const windowActive = useRef(false);
  const statusGeneration = useRef(0);
  const [locked, setLocked] = useState(false);
  const clearError = (field) => setFieldErrors((current) => ({ ...current, [field]: undefined }));

  const checkStatus = useCallback(async (headers) => {
    const generation = ++statusGeneration.current;
    try {
      const next = await apiGet("/api/auth/status", { silent: true, dedupe: false, headers, background: true });
      if (generation !== statusGeneration.current) return null;
      // Keep the same object when nothing changed so focus re-checks do not re-render the app.
      setStatus((current) => (JSON.stringify(current) === JSON.stringify(next) ? current : next));
      return next;
    } catch (requestError) {
      if (generation === statusGeneration.current) setError(requestError?.message || "SentriFace authentication is unavailable");
      return null;
    }
  }, [apiGet]);
  const refresh = useCallback(async () => {
    await checkStatus();
    setLoading(false);
  }, [checkStatus]);

  useEffect(() => {
    let cancelled = false;
    const load = async () => {
      // A reloaded tab names the window it replaces. Its old page's release can still
      // arrive late, so re-check at about 1 s and 3 s before saying another window is open.
      const headers = RELOADED_FROM_WINDOW_ID ? { "X-SentriFace-Reloaded-From": RELOADED_FROM_WINDOW_ID } : undefined;
      for (const delay of [0, 1000, 2000]) {
        if (delay) await new Promise((resolve) => { window.setTimeout(resolve, delay); });
        if (cancelled) return;
        const next = await checkStatus(headers);
        if (!(next?.authenticated && next.window === "in_use")) break;
      }
      if (!cancelled) setLoading(false);
    };
    load();
    return () => { cancelled = true; };
  }, [checkStatus]);
  useEffect(() => {
    const requireLogin = () => refresh();
    const requireReload = () => setReloadRequired(true);
    // Re-check access when the operator returns, so an administrator's change shows promptly.
    const recheck = () => { if (document.visibilityState === "visible") refresh(); };
    window.addEventListener("sentriface-auth-required", requireLogin);
    window.addEventListener("sentriface-reload-required", requireReload);
    window.addEventListener("focus", recheck);
    document.addEventListener("visibilitychange", recheck);
    return () => {
      window.removeEventListener("sentriface-auth-required", requireLogin);
      window.removeEventListener("sentriface-reload-required", requireReload);
      window.removeEventListener("focus", recheck);
      document.removeEventListener("visibilitychange", recheck);
    };
  }, [refresh]);

  const authenticated = Boolean(status?.authenticated);
  const windowState = status?.window;
  windowActive.current = authenticated && windowState === "active";
  useEffect(() => {
    if (!authenticated) return undefined;
    // Check in so the server knows this window is still open, and notice another window taking over.
    const heartbeat = window.setInterval(async () => {
      try {
        const next = await apiPost("/api/auth/window", { action: "heartbeat" }, { silent: true, background: true });
        if (next?.window !== windowState) refresh();
      } catch (_) { /* Session and window errors refresh the gate through events. */ }
    }, (status?.window_heartbeat_seconds || 15) * 1000);
    return () => window.clearInterval(heartbeat);
  }, [apiPost, authenticated, refresh, status?.window_heartbeat_seconds, windowState]);
  useEffect(() => {
    const release = () => {
      if (!windowActive.current) return;
      rememberWindowForReload();
      releaseWindow();
    };
    window.addEventListener("pagehide", release);
    return () => window.removeEventListener("pagehide", release);
  }, []);

  const useThisWindow = async () => {
    setSubmitting(true);
    try {
      await apiPost("/api/auth/window", { action: "claim" }, { silent: true });
    } catch (_) { /* refresh shows the current state */ }
    await refresh();
    setSubmitting(false);
  };

  const saveRequiredPassword = async (event) => {
    event.preventDefault();
    setError("");
    const errors = requiredFieldErrors({ newPassword, newPasswordConfirmation }, [
      ["newPassword", "New password"], ["newPasswordConfirmation", "Password confirmation"],
    ]);
    if (!errors.newPassword && newPassword.length < 12) errors.newPassword = "Use at least 12 characters";
    if (!errors.newPassword && newPassword.toLowerCase() === String(status?.user?.username || "").toLowerCase()) errors.newPassword = "Use a password that is different from the account name";
    if (!errors.newPasswordConfirmation && newPassword !== newPasswordConfirmation) errors.newPasswordConfirmation = "Passwords do not match";
    setFieldErrors(errors);
    if (Object.keys(errors).length) return;
    setSubmitting(true);
    try {
      const next = await apiPost("/api/auth/set-password", { new_password: newPassword }, { silent: true });
      setNewPassword("");
      setNewPasswordConfirmation("");
      setStatus(next);
      showToast("Password saved");
    } catch (requestError) {
      setError(requestError?.message || "The password could not be saved");
    } finally {
      setSubmitting(false);
    }
  };

  const submit = async (event) => {
    event.preventDefault();
    setError("");
    const setup = Boolean(status?.setup_required);
    const errors = requiredFieldErrors({ username, password, confirmation }, [
      ["username", "Account name"], ["password", "Password"], ...(setup ? [["confirmation", "Password confirmation"]] : []),
    ]);
    if (setup && !errors.password && password.length < 12) errors.password = "Use at least 12 characters";
    if (setup && !errors.password && password.toLowerCase() === username.trim().toLowerCase()) errors.password = "Use a password that is different from the account name";
    if (setup && !errors.confirmation && password !== confirmation) errors.confirmation = "Passwords do not match";
    setFieldErrors(errors);
    if (Object.keys(errors).length) return;
    setSubmitting(true);
    try {
      const next = await apiPost(status?.setup_required ? "/api/auth/signup" : "/api/auth/login", {
        username,
        display_name: displayName,
        password,
      }, { silent: true });
      setPassword("");
      setConfirmation("");
      ++statusGeneration.current;
      setLocked(false);
      setStatus(next);
      showToast(status?.setup_required ? "Account created" : "Signed in");
    } catch (requestError) {
      setError(requestError?.message || "Authentication failed");
    } finally {
      setSubmitting(false);
    }
  };

  const endSession = (lockScreen) => {
    ++statusGeneration.current;
    setLocked(lockScreen);
    setError("");
    setPassword("");
    setNewPassword("");
    setNewPasswordConfirmation("");
    setFieldErrors({});
    setStatus((current) => ({ ...current, authenticated: false, user: null, setup_required: false }));
  };

  const logout = async () => {
    await flushDrafts();
    try { await apiPost("/api/auth/logout", {}, { silent: true }); } catch (_) { /* Clear the local view regardless. */ }
    endSession(false);
    showToast("Signed out", "gray");
  };

  const lock = async () => {
    await flushDrafts();
    const result = await apiPost("/api/auth/logout", {}, { silent: true });
    if (!result?.logged_out) throw new Error("Could not lock SentriFace. Try again.");
    endSession(true);
  };

  // The desktop host asks for this when the computer locks or sleeps (#238).
  const lockRef = useRef(null);
  lockRef.current = { lock, endSession };
  useEffect(() => {
    const lockForWorkstation = () => {
      if (!windowActive.current) return;
      const current = lockRef.current;
      current.lock().catch(() => current.endSession(true));
    };
    window.addEventListener("sentriface-desktop-lock", lockForWorkstation);
    return () => window.removeEventListener("sentriface-desktop-lock", lockForWorkstation);
  }, []);

  const changePassword = async (currentPassword, newPassword) => {
    await apiPost("/api/auth/change-password", { current_password: currentPassword, new_password: newPassword });
    setStatus((current) => ({ ...current, authenticated: false, user: null, setup_required: false }));
    showToast("Password changed. Sign in again.");
  };

  if (reloadRequired) {
    return (
      <AdmissionGate icon={IconRefresh} title="SentriFace was restarted" text="This window is from before the restart. Reload it to sign in again. Changes that were not saved before the restart are not kept.">
        <GateActions><Button onClick={() => window.location.reload()}>Reload</Button></GateActions>
      </AdmissionGate>
    );
  }
  if (loading) return <Center mih="100vh"><Stack align="center"><Loader /><Text c="dimmed">Opening the local vault...</Text></Stack></Center>;
  if (!status?.authenticated) {
    const setup = Boolean(status?.setup_required);
    const below = ["label", "input", "description", "error"];
    return (
      <AdmissionGate
        brand={!locked}
        icon={locked ? IconLock : undefined}
        title={setup ? "Create the owner account for this computer" : locked ? "SentriFace is locked" : "Sign in to SentriFace Edge"}
        text={setup ? "This first account is the Administrator. It is needed to set up face recognition and the safety copy." : locked ? "Locked to protect the records. Your place and any unfinished review are kept. Sign in to continue." : "Works offline on this computer."}
        steps={setup ? <SetupSteps current={0} /> : null}
      >
        <form onSubmit={submit} noValidate>
          {setup ? (
            <GateNotice tone="info" title="Private by default">
              Your account and face data stay on this computer. Nothing is sent to an online service.
            </GateNotice>
          ) : null}
          {!setup && status?.session_ended ? (
            <GateNotice tone="warn" title="Your session ended" role="alert">{status.session_ended.message}</GateNotice>
          ) : null}
          {error ? <GateNotice tone="crit" role="alert">{error}</GateNotice> : null}
          <TextInput label="Account name" description={setup ? "Required. You will use this name to sign in." : undefined} inputWrapperOrder={below} value={username} onChange={(event) => { setUsername(event.currentTarget.value); clearError("username"); }} error={fieldErrors.username} autoFocus={locked} autoComplete="username" required withAsterisk={false} />
          {setup ? <TextInput label="Your name (optional)" value={displayName} onChange={(event) => setDisplayName(event.currentTarget.value)} autoComplete="name" /> : null}
          <PasswordInput label="Password" value={password} onChange={(event) => { setPassword(event.currentTarget.value); clearError("password"); }} error={fieldErrors.password} autoComplete={setup ? "new-password" : "current-password"} required withAsterisk={false} />
          {setup ? <PasswordInput label="Confirm password" value={confirmation} onChange={(event) => { setConfirmation(event.currentTarget.value); clearError("confirmation"); }} error={fieldErrors.confirmation} autoComplete="new-password" required withAsterisk={false} /> : null}
          {setup ? <PasswordGuidance password={password} confirmation={confirmation} accountName={username} showMatch={!fieldErrors.confirmation} /> : null}
          <GateActions><Button type="submit" loading={submitting}>{setup ? "Create account" : locked ? "Unlock" : "Sign in"}</Button></GateActions>
        </form>
      </AdmissionGate>
    );
  }
  if (windowState === "in_use" || windowState === "replaced") {
    const replaced = windowState === "replaced";
    return (
      <AdmissionGate
        icon={IconAppWindow}
        title={replaced ? "SentriFace is now being used in another window" : "SentriFace is open in another window"}
        text={replaced ? "This window has stopped so that only one window makes changes. Close it, or use it here instead." : "To keep the records safe, SentriFace is used in one window at a time on this computer. Use this one instead, and the other window will stop."}
      >
        {!replaced ? <GateNotice tone="info">Changes that were not saved in the other window are not kept.</GateNotice> : null}
        <GateActions><Button loading={submitting} onClick={useThisWindow}>Use this window</Button></GateActions>
      </AdmissionGate>
    );
  }
  if (status.user?.must_change_password) {
    const who = status.user.display_name && status.user.display_name !== status.user.username
      ? `${status.user.display_name} (${status.user.username})`
      : status.user.username;
    return (
      <AdmissionGate icon={IconKey} title="Choose a new password" text={`Signed in as ${who}. An administrator set this password. Choose your own before you continue.`}>
        <form onSubmit={saveRequiredPassword} noValidate>
          {error ? <GateNotice tone="crit" role="alert">{error}</GateNotice> : null}
          <PasswordInput label="New password" value={newPassword} onChange={(event) => { setNewPassword(event.currentTarget.value); clearError("newPassword"); }} error={fieldErrors.newPassword} autoComplete="new-password" required withAsterisk={false} data-autofocus />
          <PasswordInput label="Confirm new password" value={newPasswordConfirmation} onChange={(event) => { setNewPasswordConfirmation(event.currentTarget.value); clearError("newPasswordConfirmation"); }} error={fieldErrors.newPasswordConfirmation} autoComplete="new-password" required withAsterisk={false} />
          <PasswordGuidance password={newPassword} confirmation={newPasswordConfirmation} accountName={status.user.username} showMatch={!fieldErrors.newPasswordConfirmation} />
          <GateActions>
            <Button variant="default" onClick={logout} disabled={submitting}>Sign out</Button>
            <Button type="submit" loading={submitting}>Save and continue</Button>
          </GateActions>
        </form>
      </AdmissionGate>
    );
  }
  return children({ user: status.user, draftPublicKey: status.draft_public_key, roles: status.roles || [], logout, lock, changePassword, refreshAuth: refresh });
}
