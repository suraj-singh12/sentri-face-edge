'use strict';
// Test entry point only. No debugging server or renderer bridge.
const fs = require('node:fs');
const path = require('node:path');
const { once } = require('node:events');
const { spawn } = require('node:child_process');
const assert = require('node:assert/strict');
const { BrowserWindow } = require('electron');
const events = require('./main.cjs');
const emit = (event, value) => console.log('LAB ' + JSON.stringify({ event, value }));
events.once('ready', elapsed => emit('ready', elapsed));
events.once('ended', () => emit('ended'));
events.once('shown', async win => {
  const script = fs.readFileSync(path.join(__dirname, 'journey.js'), 'utf8');
  const png = fs.readFileSync(path.join(process.env.SFE_LAB, 'test.png')).toString('base64');
  const run = step => win.webContents.executeJavaScript(
    '(' + script + ')(' + JSON.stringify(step) + ',' +
    JSON.stringify(step === 'upload' ? png : '') + ')', true);
  const delay = ms => new Promise(resolve => setTimeout(resolve, ms));
  let stage = 'gate';
  try {
    emit(stage, await run(stage));
    stage = 'login';
    emit(stage, await run(stage));
    await delay(7000);
    stage = 'navigate';
    emit(stage, await run(stage));
    stage = 'upload';
    if (process.env.SFE_CHECK === 'picker') {
      emit('picker');
      const point = await run('picker');
      for (const type of ['mouseDown', 'mouseUp']) {
        win.webContents.sendInputEvent({ type, ...point, button: 'left', clickCount: 1 });
      }
      emit('picked', await run('picked'));
    } else emit(stage, await run(stage));
    await delay(400);
    stage = 'isolation';
    const wc = win.webContents;
    assert.equal(await wc.executeJavaScript(
      'typeof require === "undefined" && typeof process === "undefined" && !window.open("about:blank")'
    ), true);
    assert.equal(BrowserWindow.getAllWindows().length, 1);
    const original = wc.getURL();
    const blocked = once(events, 'blocked');
    await wc.executeJavaScript('location.assign("http://127.0.0.1:1/")');
    await Promise.race([blocked, delay(1500).then(() => { throw Error('navigation'); })]);
    assert.equal(wc.getURL(), original);
    emit(stage);
    stage = 'activate';
    const activated = once(events, 'activated');
    const second = spawn(process.execPath, [path.join(__dirname, 'main.cjs')],
      { stdio: 'ignore', windowsHide: true });
    const result = once(second, 'exit');
    await Promise.race([activated, delay(10000).then(() => { throw Error('activation'); })]);
    assert.equal((await result)[0], 0);
    assert.equal(BrowserWindow.getAllWindows().length, 1);
    emit(stage);
  } catch {
    if (process.env.SFE_CHECK === 'picker') {
      console.error('Picker diagnostic', await win.webContents.executeJavaScript(
        'document.body.dataset.picker || "no file event"'));
    }
    emit('failed', stage);
  } finally {
    emit('closing');
    win.close();
  }
});
