'use strict';
// Acceptance entry only (#239, #238). Never packaged. It loads the real host, answers
// its native dialogs from a script and drives the real interface. The host itself has
// no test switch, preload, remote-debugging port or renderer bridge.
const fs = require('node:fs');
const path = require('node:path');
const { spawn } = require('node:child_process');
const electron = require('electron');
const { BrowserWindow } = electron;

const out = process.env.SFE_ACCEPTANCE_OUT;
const scenario = process.env.SFE_ACCEPTANCE_SCENARIO;
const account = { username: process.env.SFE_ACCEPTANCE_USER, password: process.env.SFE_ACCEPTANCE_PASSWORD };
const canary = process.env.SFE_ACCEPTANCE_CANARY;
const answers = JSON.parse(process.env.SFE_ACCEPTANCE_DIALOGS || '[]');
const emit = (event, value = null) => fs.appendFileSync(path.join(out, 'events.ndjson'),
  JSON.stringify({ event, value, at: Date.now() }) + '\n');
const delay = ms => new Promise(resolve => setTimeout(resolve, ms));

// An uncaught error here would otherwise open a blocking native error box.
process.on('uncaughtException', error => {
  emit('failed', 'uncaught ' + String(error && error.message || error).slice(0, 200));
  process.exit(3);
});

const host = require('../main.cjs');
// The startup sweep runs before this entry can listen. Record its result.
emit('profile-swept', host.host.sweep || null);
// Script the host's native dialogs. Record only their type, buttons and copy.
host.host.dialog = {
  showMessageBox: async (...args) => {
    const options = args.find(item => item && typeof item === 'object' && 'message' in item);
    const response = answers.length ? answers.shift() : (options.cancelId ?? 0);
    emit('dialog', { type: options.type, buttons: options.buttons, response, message: options.message });
    return { response };
  },
  showErrorBox: (_title, message) => emit('error-box', message),
};
const steps = fs.readFileSync(path.join(__dirname, 'steps.js'), 'utf8');
const png = process.env.SFE_ACCEPTANCE_PNG ? fs.readFileSync(process.env.SFE_ACCEPTANCE_PNG).toString('base64') : '';
for (const name of ['spawned', 'ready', 'renderer-gone', 'renderer-recovered', 'backend-lost', 'startup-failed',
  'activated', 'closing', 'ended', 'lock', 'external-blocked', 'navigation-blocked', 'profile-swept', 'duplicate', 'download', 'load-failed', 'load-retry']) {
  host.events.on(name, (...values) => emit(name, values.filter(v => typeof v !== 'object' || v === null || !('getURL' in v))));
}
let blocked = 0;
host.events.on('request', allowed => { if (!allowed) blocked += 1; });
let shownCount = 0;
const watched = ['/api/upload', '/api/upload-chunk', '/api/recognize', '/api/photo-review', '/api/drafts', '/media'];
host.events.once('created', win => win.webContents.session.webRequest.onCompleted(details => {
  const route = new URL(details.url).pathname;
  if (watched.includes(route) && details.statusCode >= 400) emit('http', [route, details.statusCode]);
}));

host.events.on('shown', async win => {
  shownCount += 1;
  const contents = win.webContents;
  const run = (step, arg = null) => contents.executeJavaScript('(' + steps + ')(' + JSON.stringify(step) + ',' + JSON.stringify(arg) + ')', true);
  const signIn = async () => {
    const result = await run('login', account);
    // Timed launches start clean: the previous launch's review is discarded, not reopened.
    if (result === 'restore-offered' && scenario === 'bench') await run('discard');
    else if (result === 'restore-offered' && scenario !== 'restart-restore') await run('resume');
    return result;
  };
  const shot = async name => {
    await delay(500);
    const image = await contents.capturePage();
    if (!image.isEmpty()) fs.writeFileSync(path.join(out, name + '.png'), image.toPNG());
    emit('screenshot', name);
  };
  try {
    emit('shown', shownCount);
    const gate = await run('gate');
    emit('gate', gate.screen);
    if (shownCount === 1 && ['first-run', 'cycle'].includes(scenario) && gate.screen === 'setup') await shot('setup');
    if (scenario === 'renderer-crash' && shownCount === 2) {
      emit('recovered-gate', gate.text);
      await shot('renderer-recovered');
      emit('login', await signIn());
      return win.close();
    }
    if (scenario === 'backend-crash' && shownCount === 2) {
      emit('login', await signIn());
      emit('restarted', true);
      return win.close();
    }
    if (scenario === 'cycle') {
      emit('login', await signIn());
      await run('workspace');
      emit('workspace');
      return win.close();
    }
    emit('login', await signIn());
    if (scenario === 'first-run') {
      emit('versions', { electron: process.versions.electron, chrome: process.versions.chrome, node: process.versions.node, v8: process.versions.v8 });
      await run('workspace');
      emit('workspace');
      await shot('workspace');
      const prefs = contents.getLastWebPreferences();
      contents.openDevTools({ mode: 'detach' }); // must have no effect with devTools disabled
      await delay(500);
      emit('preferences', { sandbox: prefs.sandbox, contextIsolation: prefs.contextIsolation, nodeIntegration: prefs.nodeIntegration,
        devToolsOpened: contents.isDevToolsOpened(), webviewTag: prefs.webviewTag, webSecurity: prefs.webSecurity, preload: Boolean(prefs.preload) });
      emit('isolation', await run('isolation'));
      const before = contents.getURL();
      await contents.executeJavaScript('location.assign("http://127.0.0.1:9/elsewhere"), true', true).catch(() => {});
      await delay(400);
      emit('navigation', { unchanged: contents.getURL() === before, windows: BrowserWindow.getAllWindows().length, blocked });
      emit('idle-begin');
      await delay(6000);
      emit('idle-end');
      const timings = [];
      for (let round = 0; round < 3; round += 1) {
        if (round) await run('clear');
        timings.push(await run('upload', png));
      }
      emit('review', timings);
      await shot('review');
      await run('draft', canary);
      emit('draft-local', await run('state', canary));
      await delay(2500);
      emit('checkpointed', await run('checkpointed', canary));
      await shot('draft');
      win.setSize(1000, 700);
      await delay(400);
      emit('resized', win.getSize());
      await shot('small-window');
      win.setSize(1280, 860);
      await run('lock');
      await shot('locked');
      emit('unlock', await signIn());
      emit('after-lock', await run('state', canary));
      await run('people');
      await shot('people');
    } else if (scenario === 'bench') {
      await run('workspace');
      emit('workspace');
      emit('idle-begin');
      await delay(6000);
      emit('idle-end');
      const timings = [];
      for (let round = 0; round < 3; round += 1) {
        if (round) await run('clear');
        timings.push(await run('upload', png));
      }
      emit('review', timings);
    } else if (scenario === 'parity') {
      emit('views', await run('views'));
      const key = (keyCode, modifiers = []) => {
        for (const type of ['keyDown', 'keyUp']) contents.sendInputEvent({ type, keyCode, modifiers });
      };
      contents.focus();
      key('Space', ['control']);
      emit('find-open', await run('findOpen'));
      await shot('find');
      key('Escape');
      emit('find-closed', await run('findClosed'));
      const saved = path.join(out, 'export.jsonl');
      const finished = new Promise(resolve => contents.session.once('will-download', (_event, item) => {
        item.setSavePath(saved); // stands in for the operator choosing a location
        item.once('done', (_e, state) => resolve(state));
      }));
      await run('export');
      const state = await Promise.race([finished, delay(10000).then(() => 'timeout')]);
      emit('export', { state, bytes: fs.existsSync(saved) ? fs.statSync(saved).size : 0 });
      await shot('settings');
    } else if (scenario === 'restart-restore') {
      // The partition is in memory, so the browser copy is gone. Only the checkpoint remains.
      emit('before-restore', await run('state', canary));
      await shot('restore-offer');
      emit('restored', await run('restore', canary));
      emit('after-restore', await run('state', canary));
      await shot('restored');
    } else if (scenario === 'second-launch') {
      win.minimize();
      await delay(600);
      const args = process.argv.slice(1).filter(arg => arg.startsWith('--sentriface-'));
      const second = spawn(process.execPath, [path.join(__dirname, '..', 'main.cjs'), ...args], { stdio: 'ignore', windowsHide: true });
      const code = await new Promise(resolve => second.once('exit', resolve));
      await delay(800);
      emit('second-exit', code);
      emit('second-result', { restored: !win.isMinimized() && win.isVisible(), windows: BrowserWindow.getAllWindows().length });
    } else if (scenario === 'renderer-crash') {
      contents.forcefullyCrashRenderer();
      return;
    } else if (scenario === 'backend-crash') {
      emit('kill-backend', host.host.backend.pid);
      return; // The orchestrator ends the backend process.
    } else if (scenario === 'os-lock') {
      await run('workspace');
      emit('os-lock', await host.lockWorkstation('lock-screen'));
      const screen = await run('signedOut', 8000);
      emit('os-locked', /Locked to protect|locked when this computer was locked/.test(screen));
      await shot('os-locked');
      emit('relogin', await signIn());
    } else if (scenario === 'abnormal') {
      emit('kill-host', process.pid);
      return; // The orchestrator kills this process.
    }
  } catch (error) {
    emit('failed', String(error && error.message || error).slice(0, 200));
  }
  emit('requests-blocked', blocked);
  win.close();
});
