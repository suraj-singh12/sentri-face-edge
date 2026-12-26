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
const workflows = fs.readFileSync(path.join(__dirname, 'workflows.js'), 'utf8');
const folder = process.env.SFE_ACCEPTANCE_FOLDER;
// Reference media cannot later become Event media, so Check a photo uses a different image.
const checkPng = process.env.SFE_ACCEPTANCE_CHECK ? fs.readFileSync(process.env.SFE_ACCEPTANCE_CHECK).toString('base64') : png;
const operator = { username: 'acceptance-operator', password: account.password + '-operator' };
// Request activity during the idle trial: path and whether it declared itself automatic.
const idleRequests = [];
let idleWatch = false;
const png = process.env.SFE_ACCEPTANCE_PNG ? fs.readFileSync(process.env.SFE_ACCEPTANCE_PNG).toString('base64') : '';
for (const name of ['spawned', 'ready', 'renderer-gone', 'renderer-recovered', 'backend-lost', 'startup-failed',
  'activated', 'closing', 'ended', 'lock', 'external-blocked', 'navigation-blocked', 'profile-swept', 'duplicate', 'download', 'load-failed', 'load-retry',
  'finishing-shown', 'finishing-stalled', 'backend-status']) {
  host.events.on(name, (...values) => emit(name, values.filter(v => typeof v !== 'object' || v === null || !('getURL' in v))));
}
let blocked = 0;
host.events.on('request', allowed => { if (!allowed) blocked += 1; });
let shownCount = 0;
const watched = ['/api/upload', '/api/upload-chunk', '/api/recognize', '/api/photo-review', '/api/drafts', '/media'];
host.events.once('created', win => {
  const { webRequest } = win.webContents.session;
  webRequest.onCompleted(details => {
    const route = new URL(details.url).pathname;
    if (watched.includes(route) && details.statusCode >= 400) emit('http', [route, details.statusCode]);
  });
  // Observation only. The host's own header and request filters are unchanged.
  webRequest.onSendHeaders(details => {
    if (!idleWatch) return;
    const route = new URL(details.url).pathname;
    if (!route.startsWith('/api/')) return;
    const declared = Object.entries(details.requestHeaders).some(([name, value]) => name.toLowerCase() === 'x-sentriface-activity' && value === 'background');
    idleRequests.push([route, details.method, declared]);
  });
});

// Real files for the folder chooser through Electron's in-process debugger (no port).
// Falls back to page-built files when the debugger is unavailable.
async function chooseFolder(contents, run) {
  const files = fs.readdirSync(folder, { recursive: true }).filter(name => name.endsWith('.png')).map(name => path.join(folder, name));
  const send = (method, params) => contents.debugger.sendCommand(method, params);
  // The input is reset after a choice, so acceptance is judged by the grouping step appearing.
  const grouping = () => contents.executeJavaScript(`new Promise(resolve => {
    const start = Date.now();
    (function poll() {
      if ([...document.querySelectorAll('button')].some(b => b.textContent.trim() === 'Confirm Event grouping')) return resolve(true);
      if (Date.now() - start > 20000) return resolve(false);
      setTimeout(poll, 200);
    })();
  })`, true);
  const setFiles = async list => {
    const { root } = await send('DOM.getDocument', { depth: -1, pierce: true });
    const { nodeId } = await send('DOM.querySelector', { nodeId: root.nodeId, selector: 'input[type=file][webkitdirectory]' });
    await send('DOM.setFileInputFiles', { nodeId, files: list });
    return grouping();
  };
  let reason = '';
  try {
    contents.debugger.attach('1.3');
    try {
      if (await setFiles([folder]).catch(() => 0)) return { method: 'debugger-directory', files: files.length };
      if (await setFiles(files)) return { method: 'debugger-files', files: files.length };
      reason = 'no files accepted';
    } finally {
      contents.debugger.detach();
    }
  } catch (error) {
    reason = String(error.message).slice(0, 120);
  }
  {
    await run('queueFallback', files.map(file => ({ name: path.basename(file), data: fs.readFileSync(file).toString('base64') })));
    return { method: 'page-files', files: files.length, reason };
  }
}

// The first-run owner form at a 1024x768 screen (content about 1008x689) at 100, 125, 150 and
// 200 % display scaling. Zoom stands in for scaling: both shrink the CSS viewport the same way.
// Every control must be reachable by scrolling and by real Tab key presses, and the page must
// never need horizontal scrolling. Nothing here changes the form.
async function accountLayout(win, contents) {
  const original = { size: win.getContentSize(), zoom: contents.getZoomFactor() };
  const results = [];
  try {
    win.setContentSize(1008, 689);
    for (const scale of [1, 1.25, 1.5, 2]) {
      contents.setZoomFactor(scale);
      await delay(400);
      await contents.executeJavaScript(`(() => {
        const name = [...document.querySelectorAll('input')].find(i => i.labels?.[0]?.textContent.trim().startsWith('Account name'));
        window.scrollTo(0, 0); name?.focus(); return Boolean(name);
      })()`, true);
      const order = [];
      for (let press = 0; press < 14; press += 1) {
        contents.sendInputEvent({ type: 'keyDown', keyCode: 'Tab' });
        contents.sendInputEvent({ type: 'keyUp', keyCode: 'Tab' });
        await delay(120);
        const focused = await contents.executeJavaScript(`(() => {
          const el = document.activeElement; const r = el.getBoundingClientRect();
          const label = el.labels?.[0]?.textContent.trim() || el.getAttribute('aria-label') || el.textContent.trim();
          // One CSS pixel of tolerance: focus scrolling aligns an edge exactly, with sub-pixel rounding.
          return { label: label.slice(0, 40), top: Math.round(r.top), bottom: Math.round(r.bottom), viewport: innerHeight,
            inView: r.top >= -1 && r.bottom <= innerHeight + 1 && r.left >= -1 && r.right <= innerWidth + 1 };
        })()`, true);
        order.push(focused);
        if (focused.label === 'Create account') break;
      }
      const probe = await contents.executeJavaScript(`(async () => {
        const button = [...document.querySelectorAll('button')].find(b => b.textContent.trim() === 'Create account');
        button.scrollIntoView({ block: 'center' });
        await new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)));
        const r = button.getBoundingClientRect();
        const hit = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2);
        const root = document.scrollingElement;
        return { viewport: [innerWidth, innerHeight], scrollable: root.scrollHeight > innerHeight,
          inView: r.top >= 0 && r.bottom <= innerHeight, uncovered: hit === button || button.contains(hit),
          horizontalOverflow: root.scrollWidth > innerWidth + 1 };
      })()`, true);
      const reached = order.find(item => item.label === 'Create account');
      results.push({ scale, ...probe, tabReachesSubmit: Boolean(reached), focusedInView: Boolean(reached?.inView),
        focusedRect: reached ? [reached.top, reached.bottom, reached.viewport] : null, tabStops: order.map(item => item.label) });
    }
  } finally {
    contents.setZoomFactor(original.zoom);
    win.setContentSize(...original.size);
    await delay(300);
  }
  return results;
}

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
    if (shownCount === 1 && scenario === 'first-run' && gate.screen === 'setup') emit('account-layout', await accountLayout(win, contents));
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
    } else if (scenario === 'workflows' || scenario === 'workflows-civilian') {
      const flow = (step, arg = null) => contents.executeJavaScript('(' + workflows + ')(' + JSON.stringify(step) + ',' + JSON.stringify(arg) + ')', true);
      // Each workflow is recorded separately, so one failure does not hide the rest.
      const attempt = async (name, body) => {
        try {
          emit('workflow', [name, true, await body()]);
        } catch (error) {
          emit('workflow', [name, false, String(error && error.message || error).slice(0, 160)]);
          await shot('failed-' + name);
          await flow('closeDialog').catch(() => {});
        }
      };
      const key = (keyCode, modifiers = []) => {
        for (const type of ['keyDown', 'keyUp']) contents.sendInputEvent({ type, keyCode, modifiers });
      };
      await attempt('profile', () => flow('profile'));
      if (scenario === 'workflows-civilian') {
        await attempt('civilian-register-form', async () => {
          const fields = await flow('noPhotoRankField');
          await shot('civilian-add-person');
          await flow('closeDialog');
          return fields;
        });
        await attempt('civilian-licence-panel', async () => {
          const row = await flow('licencePanel');
          await shot('civilian-licence');
          return row;
        });
        await attempt('civilian-people', () => flow('people'));
      } else {
        await attempt('register', async () => {
          const result = await flow('register', { name: 'Synthetic Example' });
          await shot('register');
          return result;
        });
        await attempt('reference', async () => {
          const result = await flow('reference', { name: 'Synthetic Example', png });
          await shot('reference');
          await flow('closeDialog');
          return result;
        });
        await attempt('search', async () => {
          await flow('closeDialog');
          contents.focus();
          key('Space', ['control']);
          const result = await flow('find', { query: 'Synthetic Example' });
          await shot('search');
          key('Escape');
          return result;
        });
        await attempt('filter', async () => {
          const result = await flow('filter', { value: 'India', name: 'Synthetic Example' });
          await shot('filter');
          return result;
        });
        const nativePicker = process.env.SFE_ACCEPTANCE_PICKER === '1';
        if (!nativePicker) {
          // No native chooser automation here. Continue with a page-supplied photo.
          await attempt('photo-upload', async () => { await flow('pickerArm'); return run('upload', checkPng); });
        }
        for (const action of nativePicker ? ['cancel', 'select'] : []) {
          await attempt('picker-' + action, async () => {
            const expected = action === 'cancel' ? 'cancel' : 'change';
            // One bounded retry, only after the orchestrator has dismissed any late dialog.
            for (let tries = 1; tries <= 2; tries += 1) {
              await flow('pickerArm');
              emit('picker', action);
              win.focus();
              contents.focus();
              await contents.executeJavaScript("document.querySelector('input.hidden-file').click(), true", true);
              const result = await flow('pickerResult', action);
              if (result === expected) {
                if (action === 'select') await shot('picker-selected');
                return { result, tries };
              }
              emit('picker-cleanup', action);
              await delay(3000);
            }
            throw Error('picker result missing after retry');
          });
        }
        await attempt('draft', async () => {
          // The draft needs a recognition result. Supply one if the chooser did not.
          const ready = await contents.executeJavaScript("[...document.querySelectorAll('button')].some(b => b.textContent.trim() === 'Save as an Event…')", true);
          if (!ready) { await flow('pickerArm'); await run('upload', checkPng); }
          await run('draft', canary);
          await delay(2500);
          return { checkpointed: await run('checkpointed', canary) };
        });
        await attempt('backup-export', async () => {
          const saved = path.join(out, 'export.sfbackup.enc');
          const finished = new Promise(resolve => contents.session.once('will-download', (_event, item) => {
            item.setSavePath(saved); // stands in for the operator choosing a location
            item.once('done', (_e, state) => resolve(state));
          }));
          await flow('backupExport', { passphrase: 'Synthetic-export-' + canary.slice(-6) });
          const state = await Promise.race([finished, delay(30000).then(() => 'timeout')]);
          const bytes = fs.existsSync(saved) ? fs.readFileSync(saved) : Buffer.alloc(0);
          await shot('backup-export');
          const result = { state, bytes: bytes.length, plaintextCanary: bytes.includes(Buffer.from(canary)),
            sqlite: bytes.includes(Buffer.from('SQLite format 3')), zip: bytes.subarray(0, 2).toString('latin1') === 'PK' };
          fs.rmSync(saved, { force: true });
          if (state !== 'completed' || !bytes.length || result.plaintextCanary || result.sqlite) throw Error(JSON.stringify(result));
          return result;
        });
        await attempt('queue-folder', async () => {
          await flow('queueStart');
          const chosen = await chooseFolder(contents, flow);
          emit('folder', chosen);
          await delay(1000);
          await shot('queue-grouping');
          const review = await flow('queueReview', { name: 'Synthetic Folder Person' });
          await shot('queue-completed');
          const events = await flow('events', 'Desktop folder review');
          await shot('events');
          return { ...chosen, ...review, events };
        });
        await attempt('cross-account', async () => {
          await flow('addAccount', operator);
          await run('logout');
          await flow('signIn', { username: operator.username, password: operator.password });
          await flow('ownPassword', operator.password + '-own');
          const asOperator = await flow('isolation', canary);
          await shot('operator-workspace');
          await run('logout');
          const again = await run('login', account);
          const asOwner = await flow('isolation', canary);
          await shot('owner-restore-offer');
          if (again === 'restore-offered') await run('restore', canary);
          return { operator: asOperator, owner: asOwner, restored: (await run('state', canary)).field };
        });
        await attempt('no-duplicates', async () => ({ people: await flow('people') }));
      }
    } else if (scenario === 'idle') {
      await run('workspace');
      idleWatch = true;
      const started = Date.now();
      // No input of any kind from here. Background polls continue on their own timers.
      await delay(28 * 60_000);
      emit('idle-28min', await contents.executeJavaScript('Boolean(document.querySelector("#shell-navigation"))', true));
      const signedOut = await run('signedOut', 6 * 60_000).catch(() => null);
      idleWatch = false;
      emit('idle-expired', { minutes: Math.round((Date.now() - started) / 6000) / 10, inactivityMessage: /signed out after a period of inactivity/.test(signedOut || '') });
      const summary = {};
      for (const [route, method, declared] of idleRequests) {
        const name = method + ' ' + route + (declared ? ' (background)' : '');
        summary[name] = (summary[name] || 0) + 1;
      }
      emit('idle-requests', summary);
      await shot('idle-expired');
    } else if (scenario === 'busy-close') {
      await run('workspace');
      // A first checkpoint completes. Then start a backup and a second checkpoint, and close as
      // soon as both have been sent. The second is either admitted and kept, or refused because
      // shutdown began while it queued behind the backup; then the first must still be intact.
      await contents.executeJavaScript(`(async () => {
        const token = document.querySelector('meta[name="sentriface-session-token"]').content;
        const headers = { 'X-SentriFace-Session': token, 'Content-Type': 'application/json' };
        const response = await fetch('/api/drafts', { method: 'POST', headers, body: JSON.stringify({ entries: {
          'sentriface.recognize.eventDraft': { eventOccasion: ${JSON.stringify(canary + 'A0')} } } }) });
        if (!response.ok) throw Error('first checkpoint failed');
      })()`, true);
      const sent = new Set();
      const watch = (allowed, details) => {
        const route = new URL(details.url).pathname;
        if (allowed && details.method === 'POST' && ['/api/backups', '/api/drafts'].includes(route)) sent.add(route);
      };
      host.events.on('request', watch);
      await contents.executeJavaScript(`(() => {
        const token = document.querySelector('meta[name="sentriface-session-token"]').content;
        const headers = { 'X-SentriFace-Session': token, 'Content-Type': 'application/json' };
        fetch('/api/backups', { method: 'POST', headers, body: '{}' }).catch(() => {});
        fetch('/api/drafts', { method: 'POST', headers, body: JSON.stringify({ entries: {
          'sentriface.recognize.eventDraft': { eventOccasion: ${JSON.stringify(canary + 'B1')} } } }) }).catch(() => {});
        return true;
      })()`, true);
      for (let i = 0; i < 100 && sent.size < 2; i += 1) await delay(20);
      await delay(150);
      emit('busy-sent', [...sent].sort());
      host.events.off('request', watch);
      host.events.on('backend-status', status => { if (status.status === 'draining') emit('drained-active', status.active); });
      return win.close();
    } else if (scenario === 'after-busy') {
      const result = await contents.executeJavaScript(`(async () => {
        const token = document.querySelector('meta[name="sentriface-session-token"]').content;
        const headers = { 'X-SentriFace-Session': token, 'X-SentriFace-Activity': 'background' };
        const backups = await (await fetch('/api/backups', { headers })).json();
        const drafts = await (await fetch('/api/drafts', { headers })).json();
        const saved = JSON.stringify(drafts.entries || {});
        return { backups: (backups.backups || []).length,
          latest: saved.includes(${JSON.stringify(JSON.stringify(canary + 'B1'))}),
          previous: saved.includes(${JSON.stringify(JSON.stringify(canary + 'A0'))}) };
      })()`, true);
      emit('after-busy', result);
    } else if (scenario === 'interrupt') {
      await run('workspace');
      await contents.executeJavaScript('(' + workflows + ')("pickerArm", null)', true);
      let interrupted = false;
      host.events.on('request', (allowed, details) => {
        if (allowed && /\/api\/(upload-chunk|recognize)$/.test(new URL(details.url).pathname) && !host.host.closing) {
          interrupted = true;
          emit('interrupted', new URL(details.url).pathname);
          setTimeout(() => win.close(), 15);
        }
      });
      // Closing the window ends the page, so the upload's own promise rejects. That is expected.
      void run('upload', png).catch(() => { if (!interrupted) { emit('failed', 'upload did not start'); win.close(); } });
      return;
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
