'use strict';
// No remote debugging, preload or renderer-to-native commands.
const fs = require('node:fs');
const path = require('node:path');
const { once } = require('node:events');
const { spawn } = require('node:child_process');
const assert = require('node:assert/strict');
const { app, BrowserWindow, screen, nativeImage } = require('electron');
const root = process.env.SFE_LAB;
const mode = process.env.SFE_CHECK;
const events = require('../main.cjs');
const delay = ms => new Promise(resolve => setTimeout(resolve, ms));
const emit = (event, value) => fs.appendFileSync(path.join(root, 'events.ndjson'),
  JSON.stringify({ event, value, at: Date.now() }) + '\n');
const net = {};
let stage = 'startup';
const phase = name => { stage = name; emit('phase', name); };
events.on('request', (allowed, local, token, backup, media) => {
  const counts = net[stage] ||= { local: 0, blocked: 0, external: 0, urlToken: 0, backup: 0, media: 0 };
  counts[!allowed ? 'blocked' : local ? 'local' : 'external']++;
  if (token) counts.urlToken++;
  if (backup) counts.backup++;
  if (media) counts.media++;
});
events.on('http', (api, status) => emit('response', [api, status]));
events.once('timeout', () => emit('timeout'));
events.once('spawned', pid => emit('pid', pid));
events.once('ready', elapsed => emit('ready', elapsed));
events.once('ended', () => { emit('net', net); emit('ended'); });
events.once('created', win => {
  emit('created', win.getNativeWindowHandle().toString('hex'));
  if (mode === 'screen') win.webContents.once('dom-ready', async () => {
    const image = await win.webContents.capturePage();
    if (!image.isEmpty()) fs.writeFileSync(path.join(root, 'startup.png'), image.toPNG());
  });
});
events.once('shown', async win => {
  emit('shown');
  const script = fs.readFileSync(path.join(__dirname, '../journey.js'), 'utf8');
  const actions = fs.readFileSync(path.join(__dirname, 'actions.js'), 'utf8');
  const png = fs.readFileSync(path.join(root, 'test.png')).toString('base64');
  const wc = win.webContents;
  const js = code => wc.executeJavaScript(code, true);
  const run = step => js('(' + script + ')(' + JSON.stringify(step) + ',' +
    JSON.stringify(step === 'upload' ? png : '') + ')');
  const action = step => js('(' + actions + ')(' + JSON.stringify(step) + ',' +
    JSON.stringify(step === 'reference' ? png : '') + ')');
  const shot = async name => {
    await delay(420);
    const image = await wc.capturePage();
    assert(!image.isEmpty());
    fs.writeFileSync(path.join(root, name + '.png'), image.toPNG());
    emit('screen', name);
    await delay(550);
  };
  const limit = async (promise, timeout = 6000) =>
    Promise.race([promise, delay(timeout).then(() => { throw Error('timeout'); })]);
  try {
    phase('gate');
    if (fs.existsSync(path.join(root, 'expect-setup'))) {
      await action('setupReady');
      assert.equal(await run(stage), 'setup');
      emit(stage, 'setup');
    } else emit(stage, await run(stage));
    if (mode === 'screen') await shot('login');
    if (mode === 'movie') await delay(5200);
    if (mode === 'state') emit('restarted', await action('state'));
    if (mode === 'renderer') { wc.forcefullyCrashRenderer(); return; }
    if (mode === 'parent' || mode === 'backend') return; // controlled by outer harness
    phase('login');
    emit(stage, await run(stage));
    if (mode === 'movie') {
      await delay(6200);
      phase('people');
      await action('persist');
      await delay(6400);
      phase('back');
      await action('again');
      await delay(1500);
      phase('review');
      await run('upload');
      await delay(9700);
      await action('lock');
      await delay(7000);
      emit('movie', true);
    } else if (mode === 'cycle') return win.close();
    else if (mode === 'register' || mode === 'persist') {
      phase(mode);
      await action(mode);
      emit(mode, true);
      await shot('people');
    } else if (mode === 'reference' || mode === 'reopen') {
      phase('openPerson');
      await action('openPerson');
      if (mode === 'reference') {
        phase('reference');
        await action('reference');
        await shot('warning');
        phase('confirm');
        await action('confirm');
      }
      phase('referencePresent');
      await action('referencePresent');
      await shot('reopened');
      emit(mode, true);
    } else if (mode === 'screen') {
      await shot('workspace');
      phase('chrome');
      const prefs = wc.getLastWebPreferences();
      assert(prefs.sandbox && prefs.contextIsolation && !prefs.nodeIntegration &&
        !prefs.devTools && !prefs.webviewTag && prefs.webSecurity && !prefs.preload);
      assert.equal(await js('typeof require === "undefined" && typeof process === "undefined" && !window.open("about:blank")'), true);
      assert.equal(BrowserWindow.getAllWindows().length, 1);
      const original = wc.getURL();
      const blocked = once(events, 'blocked');
      await js('location.assign("http://127.0.0.1:1/")');
      await limit(blocked);
      assert.equal(wc.getURL(), original);
      assert.equal(await action('permission'), 'denied');
      // Request a different *loopback* origin. A policy failure still cannot egress.
      assert(await js("fetch('http://127.0.0.1:32731/blocked-test').then(()=>false,()=>true)"));
      const policyBlocked = await wc.session.fetch('http://127.0.0.1:32731/private-probe')
        .then(() => false, () => true);
      assert(policyBlocked);
      emit('isolation', { denied: net.chrome?.blocked || 0, title: win.getTitle(),
        icon: !nativeImage.createFromPath(path.join(process.env.SFE_UI, 'sentriface-icon-64.png')).isEmpty(),
        size: win.getSize(), dpi: screen.getDisplayMatching(win.getBounds()).scaleFactor,
        viewport: await js('[innerWidth,innerHeight,devicePixelRatio,document.documentElement.scrollWidth]') });
      phase('geometry');
      const initial = win.getSize();
      win.setSize(1050, 710);
      await delay(450);
      emit('resize', win.getSize());
      win.setSize(...initial);
      win.maximize();
      await delay(800);
      emit('maximized', win.isMaximized());
      win.unmaximize();
      await delay(800);
      win.minimize();
      await delay(750);
      emit('minimized', win.isMinimized());
      phase('duplicate');
      const activated = once(events, 'activated');
      const second = spawn(process.execPath, app.isPackaged ? [] : [path.join(__dirname, '../main.cjs')],
        { stdio: 'ignore', windowsHide: true });
      const result = once(second, 'exit');
      await limit(activated, 10000);
      assert.equal((await limit(result))[0], 0);
      await delay(650);
      emit('restore', !win.isMinimized() && win.isVisible() && BrowserWindow.getAllWindows().length === 1);
      phase('lock');
      await action('lock');
      await shot('locked');
      emit('locked', true);
    } else if (mode === 'logout') {
      phase(mode);
      await action(mode);
      emit('logout', true);
    } else if (mode === 'picker') {
      for (const test of ['cancel', 'select']) {
        phase(test);
        const point = await run('picker');
        emit('picker', test);
        win.focus();
        wc.focus();
        if (process.platform === 'win32') await js("document.querySelector('input.hidden-file').click()");
        else for (const type of ['mouseDown', 'mouseUp'])
          wc.sendInputEvent({ type, ...point, button: 'left', clickCount: 1 });
        if (test === 'select') emit('picked', await run('picked'));
        else emit('cancelled', await action('cancelled'));
      }
    } else {
      if (mode === 'idle') {
        phase('idle');
        await delay(128000);
        emit('authenticated', await js('!!document.querySelector("#shell-navigation")'));
      }
      if (mode === 'bench') { phase('idle'); await delay(7000); }
      phase('navigate');
      emit(stage, await run(stage));
      phase('upload');
      if (mode === 'interrupt') {
        events.on('request', allowed => {
          if (allowed && stage === 'upload') {
            stage = 'draining';
            emit('interrupted');
            setTimeout(() => win.close(), 15);
          }
        });
        void run('upload').catch(() => {});
        return;
      }
      emit(stage, await run(stage));
      if (mode === 'review') await shot('review');
      if (mode === 'repeat' || mode === 'stress') {
        for (let i = 0; i < (mode === 'repeat' ? 11 : 59); i++) {
          await action('clear');
          emit('repeat', await run('upload'));
          await delay(450);
        }
        await delay(mode === 'repeat' ? 3000 : 15000);
        emit('settled', true);
      }
      if (mode === 'draft') {
        phase('draft');
        await action('draft');
        emit('pending', await action('state'));
        await shot('draft');
        await action('lock');
        emit('afterLock', await action('state'));
      }
      if (mode === 'bench') await delay(450);
    }
  } catch (error) {
    emit('failed', [stage, error.name]);
  }
  phase('shutdown');
  emit('closing');
  win.close();
});
