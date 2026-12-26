'use strict';
// SentriFace desktop host (#239, #236 W3). Opt-in and unreleased. Browser operation stays the default.
// One sandboxed window, one supervised backend, no renderer bridge, no remote content.
const { app, BrowserWindow, Menu, dialog, powerMonitor, screen, session } = require('electron');
const path = require('node:path');
const { EventEmitter } = require('node:events');
const policy = require('./lib/policy.cjs');
const profile = require('./lib/profile.cjs');
const messages = require('./lib/messages.cjs');
const { Backend, childEnvironment } = require('./lib/backend.cjs');
const { buildIdentity, packagedConfiguration, sourceConfiguration } = require('./lib/config.cjs');
const manifest = require('./package.json');
const DEFAULT_PRODUCT = manifest.productName;

// Lifecycle observations. The acceptance driver listens. Nothing here accepts input.
const events = new EventEmitter();
const host = {
  product: DEFAULT_PRODUCT, phase: 'starting', backend: null, target: null, window: null, splash: null,
  restarts: 0, startupAttempts: 0, rendererCrashes: [], closing: false, profileDir: null, identity: null,
  // Native dialogs, looked up at use. The acceptance entry substitutes scripted answers.
  dialog,
};
module.exports = { events, host, lockWorkstation: source => lockWorkstation(source) };

// An installed build carries its icon in the executable. Source runs use the repository icons.
const ICON = app.isPackaged ? undefined : process.platform === 'win32'
  ? path.join(__dirname, '..', 'packaging', 'windows', 'SentriFace.ico')
  : path.join(__dirname, '..', 'src', 'sentriface', 'ui_static', 'sentriface-icon-64.png');
// Operators see progress while work finishes, and an explanation if it is slow. Nothing is cut short.
const FINISHING_NOTICE_MS = 3000;
const FINISHING_STALL_MS = 120_000;
const { FINAL_STARTUP_REASONS } = messages;
const RENDERER_CRASH_WINDOW_MS = 5 * 60_000;
const MAX_RESTARTS = 2;
const MAX_STARTUP_ATTEMPTS = 3;
const LOCK_GRACE_MS = 1500;
const MAX_LOAD_ATTEMPTS = 3;

function fatal(message) {
  host.dialog.showErrorBox(host.product, message);
  app.exit(2);
}

function main() {
  if (app.isPackaged) {
    // Refuse before the remote-debugging server could start, then drop the switches anyway.
    if (policy.debugSwitches(process.argv).length) return fatal(messages.debugging);
    if (process.argv.length > 1) return fatal(messages.arguments);
    // Chromium reads these before any script runs, so refuse rather than clear them.
    if (['ELECTRON_ENABLE_LOGGING', 'ELECTRON_LOG_FILE', 'ELECTRON_ENABLE_STACK_DUMPING', 'ELECTRON_DEBUG_NOTIFICATIONS']
      .some(name => process.env[name])) return fatal(messages.debugging);
    for (const name of ['remote-debugging-port', 'remote-debugging-pipe', 'inspect', 'inspect-brk', 'js-flags', 'enable-logging'])
      app.commandLine.removeSwitch(name);
  }
  let config;
  try {
    host.identity = buildIdentity(manifest);
    if (app.isPackaged !== Boolean(host.identity)) throw Error('Build identity and packaging disagree');
    config = app.isPackaged
      ? packagedConfiguration(process.argv, { execPath: process.execPath, env: process.env, identity: host.identity })
      : sourceConfiguration(process.argv, { packaged: false });
    host.profileDir = profile.claimProfile(profile.profileDirectory(config.dataDir));
  } catch (error) {
    // A failed or interrupted reinstall can leave the window without its service.
    return fatal(error?.code === 'SFE_MISSING_SERVICE' ? messages.missingService : messages.configuration);
  }
  host.config = config;
  app.enableSandbox();
  app.setName(host.product);
  if (process.platform === 'win32') {
    app.setAppUserModelId(host.identity
      ? `SentriFace.${host.identity.edition === 'flex' ? 'EdgeFlex' : 'Edge'}.Desktop.Experimental`
      : 'SentriFace.Edge.Desktop');
  }
  // Mitigations only. Operating-system policy remains the containment boundary.
  app.commandLine.appendSwitch('disable-background-networking');
  app.commandLine.appendSwitch('no-proxy-server');
  app.commandLine.appendSwitch('host-resolver-rules', 'MAP * ~NOTFOUND, EXCLUDE 127.0.0.1');
  app.commandLine.appendSwitch('disable-features', 'MediaRouter,Translate,OptimizationHints');
  app.setPath('userData', host.profileDir);
  app.setPath('sessionData', host.profileDir);
  app.setPath('crashDumps', path.join(host.profileDir, 'crash'));
  // Electron keys the lock to userData, so each library has one desktop window.
  if (!app.requestSingleInstanceLock()) {
    events.emit('duplicate');
    app.exit(0);
    return;
  }
  host.sweep = profile.sweepProfile(host.profileDir);
  app.on('second-instance', focusExisting);
  app.on('before-quit', event => {
    if (host.closing) return;
    event.preventDefault();
    shutdown('quit');
  });
  // During a failure the operator's dialog choice decides, not the last window closing.
  app.on('window-all-closed', () => { if (host.phase === 'running') shutdown('closed'); });
  app.on('web-contents-created', (_event, contents) => {
    contents.setWindowOpenHandler(({ url }) => {
      externalLink(url);
      return { action: 'deny' };
    });
    contents.on('will-attach-webview', event => event.preventDefault());
  });
  app.whenReady().then(ready).catch(() => fatal(messages.startupMessage('startup')));
}

function ready() {
  applyMenu();
  lockDownUnusedSession(session.defaultSession);
  host.session = createAppSession();
  for (const name of ['lock-screen', 'suspend', ...(process.platform === 'darwin' ? ['user-did-resign-active'] : [])]) {
    powerMonitor.on(name, () => lockWorkstation(name));
  }
  if (process.platform !== 'win32') powerMonitor.on('shutdown', () => shutdown('os-shutdown'));
  startBackend();
}

function applyMenu() {
  if (process.platform !== 'darwin') return Menu.setApplicationMenu(null);
  Menu.setApplicationMenu(Menu.buildFromTemplate([
    { role: 'appMenu', submenu: [{ role: 'about' }, { type: 'separator' }, { role: 'hide' }, { role: 'hideOthers' }, { type: 'separator' }, { role: 'quit' }] },
    { role: 'editMenu' },
    { label: 'View', submenu: [{ role: 'resetZoom' }, { role: 'zoomIn' }, { role: 'zoomOut' }] },
    { role: 'windowMenu' },
  ]));
}

function lockDownUnusedSession(ses, allowStartupPage = false) {
  ses.setPermissionRequestHandler((_wc, _permission, callback) => callback(false));
  ses.setPermissionCheckHandler(() => false);
  // Only the splash's own inline page may load, and it runs no script.
  ses.webRequest.onBeforeRequest((details, callback) => callback({
    cancel: !(allowStartupPage && details.resourceType === 'mainFrame' && details.url.startsWith('data:text/html;charset=utf-8,')),
  }));
  ses.on('will-download', event => event.preventDefault());
}

function trusted(contents) {
  return Boolean(host.window && !host.window.isDestroyed() && contents === host.window.webContents);
}

function createAppSession() {
  // In memory only: cookies, storage and cache end with the process.
  const ses = session.fromPartition('sentriface-desktop', { cache: false });
  ses.setProxy({ mode: 'direct' });
  const clipboard = (contents, permission) => permission === 'clipboard-sanitized-write' && trusted(contents);
  ses.setPermissionRequestHandler((contents, permission, callback) => callback(clipboard(contents, permission)));
  ses.setPermissionCheckHandler((contents, permission) => clipboard(contents, permission));
  ses.setDevicePermissionHandler(() => false);
  const target = () => host.target && host.window && !host.window.isDestroyed()
    ? { ...host.target, webContentsId: host.window.webContents.id } : null;
  ses.webRequest.onBeforeRequest((details, callback) => {
    const allowed = !host.closing && policy.requestAllowed(details, target());
    events.emit('request', allowed, details);
    callback({ cancel: !allowed });
  });
  ses.webRequest.onBeforeSendHeaders((details, callback) => {
    const current = target();
    if (host.closing || !policy.requestAllowed(details, current)) return callback({ cancel: true });
    callback({ requestHeaders: policy.requestHeaders(details.requestHeaders, details, current) });
  });
  ses.on('will-download', (event, item, contents) => {
    const allowed = trusted(contents) && policy.downloadAllowed(item.getURL(), host.target?.origin);
    events.emit('download', allowed, item);
    if (!allowed) return event.preventDefault();
    // No save path: Electron asks the operator where to save. Nothing opens automatically.
    item.setSaveDialogOptions({
      title: 'Save from ' + host.product,
      defaultPath: path.join(app.getPath('downloads'), policy.safeFileName(item.getFilename())),
    });
  });
  return ses;
}

const escapeHtml = value => String(value).replace(/[&<>"']/g, ch => `&#${ch.charCodeAt(0)};`);

// A small script-free status page, shared by the splash and the finishing notice.
function statusWindow(lines) {
  const ses = session.fromPartition('sentriface-startup', { cache: false });
  if (!host.startupSessionReady) {
    lockDownUnusedSession(ses, true);
    host.startupSessionReady = true;
  }
  const win = new BrowserWindow({
    title: host.product, icon: ICON, width: 460, height: 240, resizable: false, maximizable: false,
    fullscreenable: false, show: true, backgroundColor: '#ffffff',
    webPreferences: { session: ses, sandbox: true, contextIsolation: true, javascript: false, devTools: false,
      nodeIntegration: false, webviewTag: false, navigateOnDragDrop: false, spellcheck: false },
  });
  win.removeMenu();
  setStatus(win, lines);
  return win;
}

function setStatus(win, lines) {
  if (!win || win.isDestroyed()) return;
  const page = '<!doctype html><meta charset="utf-8"><title>' + escapeHtml(host.product) + '</title>' +
    '<body style="font:15px system-ui,sans-serif;margin:0;display:grid;place-items:center;height:100vh;color:#1f2933">' +
    '<div style="text-align:center;padding:0 24px"><strong style="font-size:18px">' + escapeHtml(host.product) + '</strong>' +
    lines.map(line => '<p>' + escapeHtml(line) + '</p>').join('') + '</div></body>';
  win.loadURL('data:text/html;charset=utf-8,' + encodeURIComponent(page)).catch(() => {});
}

function showSplash() {
  if (host.splash && !host.splash.isDestroyed()) return;
  host.splash = statusWindow(['Opening the local library…']);
  host.splash.on('close', event => {
    if (host.closing || host.phase !== 'starting') return;
    event.preventDefault();
    shutdown('splash');
  });
}

// Shown while admitted work finishes after a close request. It cannot be closed early:
// closing it would not make the work finish sooner, and SentriFace never abandons a write.
function showFinishing(active, seconds, stalled) {
  const lines = messages.finishingText(active, seconds, stalled);
  if (!host.finishing || host.finishing.isDestroyed()) {
    host.finishing = statusWindow(lines);
    host.finishing.on('close', event => { if (!host.finished) event.preventDefault(); });
    events.emit('finishing-shown', active);
  } else setStatus(host.finishing, lines);
  if (stalled && !host.stallReported) {
    host.stallReported = true;
    events.emit('finishing-stalled', active);
  }
}

function closeSplash() {
  if (host.splash && !host.splash.isDestroyed()) host.splash.destroy();
  host.splash = null;
}

function startBackend() {
  host.phase = 'starting';
  host.target = null;
  host.startupAttempts += 1;
  showSplash();
  const backend = host.backend = new Backend({
    command: host.config.command, args: host.config.args, env: childEnvironment(process.env),
  });
  backend.on('ready', (record, elapsed) => {
    if (host.closing || backend !== host.backend) return;
    // An installed host only serves the backend of its own edition.
    if (host.config.packaged && record.edition !== host.config.edition) return startupFailed('edition');
    host.target = { origin: record.origin, proof: record.proof, session: record.session };
    host.product = host.identity ? `${record.product} Desktop (Experimental)` : record.product;
    events.emit('ready', elapsed, backend.pid);
    openWindow();
  });
  backend.on('status', status => {
    if (backend !== host.backend) return;
    events.emit('backend-status', status);
    // The installer or Windows asked the backend to stop. Close with it, quietly.
    if (status.status !== 'stopping' || host.closing) return;
    // Offline protection was lost mid-session: stop serving and explain, never close silently.
    if (status.reason === 'protection') return protectionLost(backend);
    shutdown('backend-' + (status.reason || 'stop'));
  });
  backend.on('failed', reason => {
    if (!host.closing && backend === host.backend) startupFailed(reason);
  });
  backend.on('exit', ({ previous, expected }) => {
    if (backend !== host.backend || host.closing || host.phase === 'protection') return;
    if (previous === 'starting') return startupFailed('startup');
    // A backend that drained and reported its stop was shut down on purpose.
    if (previous === 'ready' && expected) return shutdown('backend-stopped');
    if (previous === 'ready') backendLost();
  });
  backend.start();
  events.emit('spawned', backend.pid);
}

async function startupFailed(reason) {
  host.phase = 'failed';
  host.target = null;
  events.emit('startup-failed', reason);
  closeSplash();
  hideWindow();
  // Retrying cannot help when the library is in use or the launch itself is not eligible.
  const retry = !FINAL_STARTUP_REASONS.includes(reason) && host.startupAttempts < MAX_STARTUP_ATTEMPTS;
  const { response } = await host.dialog.showMessageBox({
    type: 'error', title: host.product, message: messages.startupMessage(reason),
    buttons: retry ? ['Try again', 'Close'] : ['Close'], defaultId: 0, cancelId: retry ? 1 : 0, noLink: true,
  });
  if (host.closing) return;
  await host.backend?.stop();
  if (retry && response === 0) return startBackend();
  shutdown('startup-failed', 1);
}

async function protectionLost(backend) {
  if (host.phase === 'protection') return;
  host.phase = 'protection';
  host.target = null; // Every further request is refused by the host as well.
  events.emit('protection-lost');
  hideWindow();
  // The service finishes admitted work and exits on its own. It never cuts a write short.
  const exited = backend.stop();
  const { response } = await host.dialog.showMessageBox({
    type: 'error', title: host.product, message: messages.protectionLost,
    buttons: ['Try again', 'Close'], defaultId: 0, cancelId: 1, noLink: true,
  });
  await exited;
  if (host.closing) return;
  events.emit('protection-choice', response === 0 ? 'retry' : 'close');
  if (response === 0) {
    // A new start repeats the full check of both rules. If they are still missing it says so.
    host.startupAttempts = 0;
    return startBackend();
  }
  shutdown('protection-lost', 1);
}

async function backendLost() {
  host.phase = 'failed';
  host.target = null; // Every further request is refused.
  events.emit('backend-lost');
  hideWindow();
  const restart = host.restarts < MAX_RESTARTS;
  const { response } = await host.dialog.showMessageBox({
    type: 'error', title: host.product, message: messages.backendStopped,
    buttons: restart ? ['Restart SentriFace', 'Close'] : ['Close'], defaultId: 0, cancelId: restart ? 1 : 0, noLink: true,
  });
  if (host.closing) return;
  if (restart && response === 0) {
    host.restarts += 1;
    host.startupAttempts = 0;
    return startBackend();
  }
  shutdown('backend-lost', 1);
}

function hideWindow() {
  if (host.window && !host.window.isDestroyed()) host.window.hide();
}

function visibleBounds(saved) {
  if (!saved) return {};
  const area = screen.getDisplayMatching(saved).workArea;
  const visible = saved.x < area.x + area.width - 80 && saved.y < area.y + area.height - 80 &&
    saved.x + saved.width > area.x + 80 && saved.y >= area.y - 10;
  const width = Math.min(saved.width, area.width);
  const height = Math.min(saved.height, area.height);
  return visible ? { x: saved.x, y: saved.y, width, height } : { width, height };
}

function openWindow() {
  if (host.window && !host.window.isDestroyed()) {
    host.window.removeAllListeners('close');
    host.window.destroy();
  }
  const saved = profile.readWindowState(host.profileDir);
  const win = host.window = new BrowserWindow({
    title: host.product, icon: ICON, show: false, width: 1280, height: 860, minWidth: 900, minHeight: 600,
    ...visibleBounds(saved), backgroundColor: '#ffffff', autoHideMenuBar: true,
    webPreferences: {
      session: host.session, sandbox: true, contextIsolation: true, nodeIntegration: false,
      nodeIntegrationInWorker: false, nodeIntegrationInSubFrames: false, webSecurity: true,
      allowRunningInsecureContent: false, devTools: false, webviewTag: false, navigateOnDragDrop: false,
      spellcheck: false, safeDialogs: true, enableWebSQL: false, plugins: false, experimentalFeatures: false,
    },
  });
  if (saved?.maximized) win.maximize();
  const contents = win.webContents;
  win.on('page-title-updated', event => event.preventDefault());
  win.on('close', event => {
    if (host.closing) return;
    event.preventDefault();
    shutdown('window');
  });
  contents.on('will-navigate', (event, url) => {
    if (policy.navigationAllowed(url, host.target?.origin)) return;
    event.preventDefault();
    events.emit('navigation-blocked');
    if (!url.startsWith(host.target?.origin || '\0')) externalLink(url);
  });
  contents.on('will-frame-navigate', event => {
    if (!event.isMainFrame) event.preventDefault();
  });
  contents.on('will-redirect', (event, url) => {
    if (!policy.navigationAllowed(url, host.target?.origin)) event.preventDefault();
  });
  contents.on('render-process-gone', (_event, details) => rendererGone(details));
  // Windows sign-out or shutdown. Ask the backend to finish durable work first.
  win.on('session-end', () => shutdown('os-session-end'));
  contents.on('before-input-event', zoomShortcut);
  contents.on('did-fail-load', (_event, code, _description, _url, mainFrame) => {
    if (mainFrame && code !== -3 && !host.closing) events.emit('load-failed', code);
  });
  // A transient socket error can leave Chromium's error page in the window. Show the
  // window only once the application itself has loaded, retrying a bounded number of times.
  let attempts = 0;
  const load = () => {
    attempts += 1;
    win.loadURL(host.target.origin + '/').catch(() => {});
  };
  contents.on('did-finish-load', async () => {
    if (host.closing || win !== host.window) return;
    const ours = await contents.executeJavaScript(
      'document.querySelector(\'meta[name="sentriface-shell"]\')?.content === "desktop"', false).catch(() => false);
    if (host.closing || win !== host.window) return;
    if (!ours) {
      events.emit('load-retry', attempts);
      if (attempts < MAX_LOAD_ATTEMPTS && host.target) return void setTimeout(load, 500 * attempts);
      return void startupFailed('startup');
    }
    attempts = 0;
    if (host.phase !== 'running') {
      host.phase = 'running';
      closeSplash();
      win.show();
      win.focus();
    }
    events.emit('shown', win);
  });
  events.emit('created', win);
  load();
}

function rendererGone(details) {
  if (host.closing || details.reason === 'clean-exit') return;
  const now = Date.now();
  host.rendererCrashes = host.rendererCrashes.filter(at => now - at < RENDERER_CRASH_WINDOW_MS).concat(now);
  // The replacement page requires sign-in. Nothing from the lost page is trusted.
  const backendReady = host.backend?.control('recover');
  events.emit('renderer-gone', details.reason, host.rendererCrashes.length);
  if (host.rendererCrashes.length > 1 || !backendReady) {
    host.dialog.showMessageBox({ type: 'error', title: host.product, message: messages.rendererLost, buttons: ['Close'], noLink: true });
    return shutdown('renderer', 1);
  }
  host.window.webContents.reload();
  events.emit('renderer-recovered');
}

async function lockWorkstation(source) {
  if (host.phase !== 'running' || !host.window || host.window.isDestroyed()) return false;
  events.emit('lock', source);
  // Ask the interface to save its checkpoint and lock, then end every session regardless.
  const asked = host.window.webContents.executeJavaScript('window.dispatchEvent(new Event("sentriface-desktop-lock")), true', false);
  await Promise.race([asked.catch(() => false), new Promise(resolve => setTimeout(resolve, LOCK_GRACE_MS))]);
  await new Promise(resolve => setTimeout(resolve, LOCK_GRACE_MS));
  return host.backend?.control('lock') || false;
}

function zoomShortcut(event, input) {
  if (input.type !== 'keyDown' || !(input.control || input.meta) || input.alt) return;
  const contents = host.window?.webContents;
  if (!contents) return;
  const level = contents.getZoomLevel();
  const next = { '=': level + 0.5, '+': level + 0.5, '-': level - 0.5, '0': 0 }[input.key];
  if (next === undefined) return;
  event.preventDefault();
  contents.setZoomLevel(Math.max(-2, Math.min(3, next)));
}

let lastExternalNotice = 0;
function externalLink(url) {
  events.emit('external-blocked');
  if (Date.now() - lastExternalNotice < 3000 || !host.window || host.window.isDestroyed()) return;
  lastExternalNotice = Date.now();
  host.dialog.showMessageBox(host.window, {
    type: 'info', title: host.product, message: messages.externalLink(policy.externalLinkSummary(url)), buttons: ['OK'], noLink: true,
  });
}

function focusExisting() {
  const target = host.window && !host.window.isDestroyed() && host.phase === 'running' ? host.window : host.splash;
  if (!target || target.isDestroyed()) return;
  if (target.isMinimized()) target.restore();
  target.show();
  target.focus();
  events.emit('activated');
}

async function shutdown(reason, code = 0) {
  if (host.closing) return;
  host.closing = true;
  host.phase = 'closing';
  events.emit('closing', reason);
  if (host.window && !host.window.isDestroyed()) {
    profile.writeWindowState(host.profileDir, host.window.getNormalBounds(), host.window.isMaximized());
    host.window.hide();
  }
  closeSplash();
  const started = Date.now();
  let lastActive = null;
  let changedAt = started;
  const onStatus = status => {
    // Admitted work is finished. Only now release the page's idle keep-alive sockets, so the
    // backend can close its listener. Closing them earlier aborted requests still in flight.
    if (status.status === 'stopped') host.session?.closeAllConnections().catch(() => {});
    if (status.status !== 'draining') return;
    if (status.active !== lastActive) { lastActive = status.active; changedAt = Date.now(); }
    if (Date.now() - started >= FINISHING_NOTICE_MS)
      showFinishing(status.active, status.elapsed, Date.now() - changedAt >= FINISHING_STALL_MS);
  };
  host.backend?.on('status', onStatus);
  const notice = setTimeout(() => showFinishing(lastActive, Math.round((Date.now() - started) / 1000), false), FINISHING_NOTICE_MS);
  const exitCode = host.backend ? await host.backend.stop() : null;
  clearTimeout(notice);
  host.backend?.off('status', onStatus);
  host.finished = true;
  if (host.finishing && !host.finishing.isDestroyed()) host.finishing.destroy();
  host.target = null;
  events.emit('ended', code, exitCode);
  profile.sweepProfile(host.profileDir, { retries: 0 });
  app.exit(code);
}

main();
