'use strict';
// Source experiment only. Never open a real profile or accept an arbitrary URL.
const { app, BrowserWindow, Menu, dialog, session } = require('electron');
const { spawn } = require('node:child_process');
const { join } = require('node:path');
const { existsSync } = require('node:fs');
const { createInterface } = require('node:readline');
const { EventEmitter } = require('node:events');
const { allowed } = require('./policy.cjs');
const events = module.exports = new EventEmitter();
const root = process.env.SFE_LAB;
if (!root || !existsSync(join(root, '.synthetic'))) throw Error('Run lab.py');

app.enableSandbox();
app.setName('SentriFace Edge Lab');
app.setPath('crashDumps', join(root, 'profile'));
if (process.platform === 'win32') app.setAppUserModelId('SentriFace.SyntheticLab');
app.setPath('userData', join(root, 'profile'));
app.setPath('sessionData', join(root, 'profile'));
app.commandLine.appendSwitch('disable-background-networking');
// Numeric IPv4 loopback is sufficient. Never rely on this hint as OS containment.
app.commandLine.appendSwitch('host-resolver-rules', 'MAP * ~NOTFOUND, EXCLUDE 127.0.0.1');
let window, child, spawned, closing = false, ended = false, failed = false, timer;

function stop(error = false) {
  failed ||= error;
  if (closing) return;
  closing = true;
  clearTimeout(timer);
  window?.hide();
  if (child && !ended) child.stdin.end('q');
  else finish();
}

function finish() {
  if (failed && !process.env.SFE_CHECK)
    dialog.showErrorBox('SentriFace lab', 'The test window closed. Check the local runtime and keyring.');
  app.exit(failed ? 1 : 0);
}

async function show({ port, key, media }) {
  if (closing) return;
  if (!Number.isInteger(port) || port < 1 || port > 65535 ||
      typeof key !== 'string' || !/^[a-f0-9]{64}$/.test(key)) return stop(true);
  events.emit('ready', Math.round(performance.now() - spawned));
  const origin = 'http://127.0.0.1:' + port;
  const isolated = session.fromPartition('sfe-lab', { cache: false });
  await isolated.setProxy({ mode: 'direct' });
  if (closing) return;
  isolated.setPermissionRequestHandler((_wc, _p, cb) => cb(false));
  isolated.setPermissionCheckHandler(() => false);
  isolated.setDevicePermissionHandler(() => false);
  isolated.on('will-download', e => e.preventDefault());
  Menu.setApplicationMenu(null);
  window = new BrowserWindow({
    icon: join(process.env.SFE_UI || join(__dirname, '../../src/sentriface/ui_static'), 'sentriface-icon-64.png'),
    title: 'SentriFace Edge · Synthetic lab', width: 1280, height: 900, show: false,
    webPreferences: { session: isolated, nodeIntegration: false, contextIsolation: true,
      sandbox: true, webSecurity: true, devTools: false, webviewTag: false,
      navigateOnDragDrop: false, disableDialogs: true, spellcheck: false }
  });
  const wc = window.webContents;
  const id = wc.id;
  const allow = d => !closing && allowed(d, origin, id);
  isolated.webRequest.onBeforeRequest((d, cb) => {
    const permitted = allow(d);
    const url = new URL(d.url);
    events.emit('request', permitted, url.origin === origin, url.searchParams.has('session'),
      url.pathname === '/api/backups', url.pathname === '/media');
    cb({ cancel: !permitted });
  });
  isolated.webRequest.onCompleted(d => {
    const api = new URL(d.url).pathname;
    if (['/api/upload', '/api/upload-chunk', '/api/reference-prepare', '/api/reference-confirm', '/api/recognize', '/media'].includes(api))
      events.emit('http', api, d.statusCode);
  });
  isolated.webRequest.onBeforeSendHeaders((d, cb) => {
    if (!allow(d)) return cb({ cancel: true });
    for (const name of Object.keys(d.requestHeaders))
      if (name.toLowerCase() === 'x-sentriface-desktop') delete d.requestHeaders[name];
    d.requestHeaders['X-SentriFace-Desktop'] = key;
    if (media && new URL(d.url).pathname === '/media')
      d.requestHeaders['X-SentriFace-Session'] = media;
    cb({ requestHeaders: d.requestHeaders });
  });
  wc.setWindowOpenHandler(() => ({ action: 'deny' }));
  for (const event of ['will-navigate', 'will-frame-navigate', 'will-redirect', 'will-attach-webview']) {
    wc.on(event, e => { e.preventDefault(); events.emit('blocked'); });
  }
  wc.on('render-process-gone', () => stop(true));
  window.on('page-title-updated', e => e.preventDefault());
  window.on('close', e => { e.preventDefault(); stop(); });
  events.emit('created', window);
  await window.loadURL(origin + '/');
  clearTimeout(timer);
  if (!closing) {
    window.show();
    events.emit('shown', window);
  }
}

function launch() {
  timer = setTimeout(() => {
    events.emit('timeout');
    stop(true);
  }, process.env.SFE_CHECK === 'timeout' ? 50 : 30000);
  spawned = performance.now();
  const args = app.isPackaged ? ['-I', '-S', '-B', join(__dirname, 'staged.py')]
    : ['-I', join(__dirname, 'sidecar.py')];
  child = spawn(process.env.SFE_PYTHON, args, {
    windowsHide: true, stdio: ['pipe', 'pipe', 'ignore']
  });
  events.emit('spawned', child.pid);
  child.stdin.on('error', () => stop(true));
  child.once('error', () => stop(true));
  child.once('close', code => {
    ended = true;
    failed ||= !closing || code !== 0;
    events.emit('ended');
    finish();
  });
  createInterface({ input: child.stdout }).once('line', line => {
    try { show(JSON.parse(line)).catch(() => stop(true)); }
    catch { stop(true); }
  });
}

if (!app.requestSingleInstanceLock()) app.quit();
else {
  app.on('second-instance', () => {
    if (!closing && window) {
      if (window.isMinimized()) window.restore();
      window.show();
      window.focus();
      events.emit('activated');
    }
  });
  app.on('before-quit', e => { e.preventDefault(); stop(); });
  app.whenReady().then(launch).catch(() => stop(true));
}
