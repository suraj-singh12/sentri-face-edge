'use strict';
// Plain Node tests for the desktop host's policy, supervision and profile rules (#239).
const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');
const { EventEmitter } = require('node:events');
const { PassThrough } = require('node:stream');
const policy = require('../lib/policy.cjs');
const profile = require('../lib/profile.cjs');
const { Backend, childEnvironment, parseReadiness } = require('../lib/backend.cjs');
const { sourceConfiguration } = require('../lib/config.cjs');

const origin = 'http://127.0.0.1:43123';
const target = { origin, webContentsId: 7, proof: 'a'.repeat(64), session: 'S'.repeat(43) };
const request = (overrides = {}) => ({ url: origin + '/api/profile', method: 'GET', resourceType: 'xhr', webContentsId: 7, ...overrides });

test('requests are limited to the owning window, origin, methods and resource types', () => {
  assert.equal(policy.requestAllowed(request(), target), true);
  assert.equal(policy.requestAllowed(request({ method: 'POST' }), target), true);
  assert.equal(policy.requestAllowed(request({ webContentsId: 8 }), target), false);
  assert.equal(policy.requestAllowed(request({ webContentsId: undefined }), target), false);
  assert.equal(policy.requestAllowed(request({ url: 'http://127.0.0.1:43124/api/profile' }), target), false);
  assert.equal(policy.requestAllowed(request({ url: 'http://localhost:43123/api/profile' }), target), false);
  assert.equal(policy.requestAllowed(request({ url: 'https://example.com/' }), target), false);
  assert.equal(policy.requestAllowed(request({ url: 'http://user:pw@127.0.0.1:43123/' }), target), false);
  assert.equal(policy.requestAllowed(request({ method: 'PUT' }), target), false);
  for (const resourceType of ['subFrame', 'object', 'webSocket', 'ping', 'cspReport'])
    assert.equal(policy.requestAllowed(request({ resourceType }), target), false, resourceType);
  assert.equal(policy.requestAllowed(request({ url: origin + '/', resourceType: 'mainFrame' }), target), true);
  assert.equal(policy.requestAllowed(request({ url: origin + '/?next=x', resourceType: 'mainFrame' }), target), false);
  assert.equal(policy.requestAllowed(request({ url: origin + '/', resourceType: 'mainFrame', method: 'POST' }), target), false);
  assert.equal(policy.requestAllowed(request({ url: 'not a url' }), target), false);
  assert.equal(policy.requestAllowed(request(), null), false);
});

test('the host replaces any supplied proof and moves the page token out of media URLs', () => {
  const api = policy.requestHeaders({ 'X-SentriFace-Desktop': 'forged', 'x-sentriface-desktop': 'forged2', 'X-SentriFace-Session': 'page' }, request(), target);
  assert.deepEqual(Object.keys(api).filter(name => name.toLowerCase() === 'x-sentriface-desktop'), ['X-SentriFace-Desktop']);
  assert.equal(api['X-SentriFace-Desktop'], target.proof);
  assert.equal(api['X-SentriFace-Session'], 'page');
  const media = policy.requestHeaders({ 'x-sentriface-session': 'other' }, request({ url: origin + '/media?path=x', resourceType: 'image' }), target);
  assert.equal(media['X-SentriFace-Session'], target.session);
  assert.equal(media['x-sentriface-session'], undefined);
});

test('navigation, downloads and external links are refused unless they are the application itself', () => {
  assert.equal(policy.navigationAllowed(origin + '/', origin), true);
  assert.equal(policy.navigationAllowed(origin + '/other', origin), false);
  assert.equal(policy.navigationAllowed('mailto:support@example.invalid', origin), false);
  assert.equal(policy.navigationAllowed(origin + '/', null), false);
  assert.equal(policy.downloadAllowed('blob:' + origin + '/0b6e', origin), true);
  assert.equal(policy.downloadAllowed('https://example.com/file', origin), false);
  assert.equal(policy.downloadAllowed('blob:http://127.0.0.1:1/0b6e', origin), false);
  assert.equal(policy.externalLinkSummary('mailto:support@example.invalid'), 'support@example.invalid');
  assert.equal(policy.externalLinkSummary('https://example.com/path?token=secret'), 'https://example.com');
  assert.equal(policy.safeFileName('../..\\evil:name?.zip'), '.._.._evil_name_.zip'.replace(/^\.+/, ''));
  assert.equal(policy.safeFileName('CON'), 'sentriface-export');
  assert.equal(policy.safeFileName(''), 'sentriface-export');
});

test('inspection and remote-debugging switches are detected', () => {
  assert.deepEqual(policy.debugSwitches(['app', '--remote-debugging-port=9222', '--inspect', '--inspect-brk=1', '--sentriface-data-dir=/x']),
    ['--remote-debugging-port=9222', '--inspect', '--inspect-brk=1']);
  assert.deepEqual(policy.debugSwitches(['app', '--sentriface-runtime=dev']), []);
});

test('readiness records are strict and bounded', () => {
  const good = { protocol: 1, status: 'ready', port: 50123, proof: 'b'.repeat(64), session: 'T'.repeat(43), product: 'SentriFace Edge' };
  assert.equal(parseReadiness(JSON.stringify(good)).origin, 'http://127.0.0.1:50123');
  for (const bad of [{ ...good, protocol: 2 }, { ...good, port: 80 }, { ...good, proof: 'short' },
    { ...good, product: 'Other' }, { ...good, session: 'bad token!' }])
    assert.equal(parseReadiness(JSON.stringify(bad)).status, 'failed');
  assert.deepEqual(parseReadiness(JSON.stringify({ protocol: 1, status: 'failed', reason: 'already_running' })), { status: 'failed', reason: 'already_running' });
  assert.equal(parseReadiness('x'.repeat(2000)).reason, 'protocol');
  assert.equal(parseReadiness('not json').reason, 'protocol');
});

test('the backend environment drops loader and interpreter overrides', () => {
  const env = childEnvironment({ PATH: '/bin', ELECTRON_RUN_AS_NODE: '1', NODE_OPTIONS: '--inspect', PYTHONPATH: '/x',
    PYTHONHOME: '/y', VIRTUAL_ENV: '/v', SENTRIFACE_DATA_DIR: '/d', LD_PRELOAD: 'x', HOME: '/h' }, 'linux');
  assert.deepEqual(Object.keys(env).sort(), ['HOME', 'PATH', 'PYTHONDONTWRITEBYTECODE', 'PYTHONUTF8']);
});

function fakeChild() {
  const child = new EventEmitter();
  child.stdout = new PassThrough();
  child.stdin = new PassThrough();
  child.pid = 4242;
  child.received = '';
  child.stdin.on('data', chunk => { child.received += chunk; });
  child.stdin.on('finish', () => setImmediate(() => child.emit('exit', 0, null)));
  return child;
}

test('the supervisor reports readiness once, forwards locks and stops through end of input', async () => {
  const child = fakeChild();
  const backend = new Backend({ command: 'python', args: [], env: {}, spawnImpl: () => child });
  const ready = new Promise(resolve => backend.once('ready', resolve));
  backend.start();
  child.stdout.write(JSON.stringify({ protocol: 1, status: 'ready', port: 50123, proof: 'c'.repeat(64), session: 'U'.repeat(43), product: 'SentriFace Edge' }) + '\n');
  assert.equal((await ready).port, 50123);
  child.stdout.write('ignored later output\n');
  assert.equal(backend.control('lock'), true);
  assert.equal(backend.control('rm -rf /'), false);
  const exit = new Promise(resolve => backend.once('exit', resolve));
  assert.equal(await backend.stop(), 0);
  assert.equal((await exit).expected, true);
  assert.equal(child.received, 'lock\nstop\n');
});

test('a silent or malformed backend fails closed', async () => {
  const silent = fakeChild();
  const timed = new Backend({ command: 'python', args: [], env: {}, timeoutMs: 20, spawnImpl: () => silent });
  const failure = new Promise(resolve => timed.once('failed', resolve));
  timed.start();
  assert.equal(await failure, 'timeout');
  const noisy = fakeChild();
  const malformed = new Backend({ command: 'python', args: [], env: {}, spawnImpl: () => noisy });
  const reason = new Promise(resolve => malformed.once('failed', resolve));
  malformed.start();
  noisy.stdout.write('SentriFace could not start safely: /private/path\n');
  assert.equal(await reason, 'protocol');
});

test('the profile is application-owned, swept on startup and never adopts foreign files', () => {
  const root = fs.mkdtempSync(path.join(os.tmpdir(), 'sfe-profile-'));
  try {
    const dir = profile.profileDirectory(path.join(root, 'SentriFace-Dev'));
    assert.equal(dir, path.join(root, 'SentriFace-Dev-Desktop'));
    profile.claimProfile(dir);
    fs.mkdirSync(path.join(dir, 'GPUCache'));
    fs.writeFileSync(path.join(dir, 'GPUCache', 'data_0'), 'x');
    fs.writeFileSync(path.join(dir, 'Local State'), '{}');
    profile.writeWindowState(dir, { x: 1, y: 2, width: 1000, height: 700 }, false);
    const outside = path.join(root, 'outside.txt');
    fs.writeFileSync(outside, 'keep');
    if (process.platform !== 'win32') fs.symlinkSync(outside, path.join(dir, 'link'));
    const result = profile.sweepProfile(dir);
    assert.equal(result.failed, 0);
    assert.deepEqual(fs.readdirSync(dir).sort(), [profile.MARKER, 'window-state.json'].sort());
    assert.equal(fs.readFileSync(outside, 'utf8'), 'keep');
    assert.deepEqual(profile.readWindowState(dir), { x: 1, y: 2, width: 1000, height: 700, maximized: false });
    const foreign = path.join(root, 'Foreign-Desktop');
    fs.mkdirSync(foreign);
    fs.writeFileSync(path.join(foreign, 'Bookmarks'), 'user data');
    assert.throws(() => profile.claimProfile(foreign));
    assert.deepEqual(profile.sweepProfile(foreign), { removed: 0, failed: 0 });
    assert.equal(fs.readFileSync(path.join(foreign, 'Bookmarks'), 'utf8'), 'user data');
  } finally {
    fs.rmSync(root, { recursive: true, force: true });
  }
});

test('source launch requires absolute paths and never accepts arbitrary commands', () => {
  const python = process.execPath;
  const config = sourceConfiguration(['electron', '.', '--sentriface-data-dir=' + path.resolve('lib-x'), '--sentriface-python=' + python], { packaged: false });
  assert.deepEqual(config.args.slice(0, 3), ['-I', '-m', 'sentriface.desktop_service']);
  assert.throws(() => sourceConfiguration(['--sentriface-data-dir=relative', '--sentriface-python=' + python], { packaged: false }));
  assert.throws(() => sourceConfiguration(['--sentriface-data-dir=/a', '--sentriface-data-dir=/b', '--sentriface-python=' + python], { packaged: false }));
  assert.throws(() => sourceConfiguration(['--sentriface-data-dir=/a', '--sentriface-python=' + python, '--sentriface-runtime=shell'], { packaged: false }));
  assert.throws(() => sourceConfiguration(['--sentriface-data-dir=/a', '--sentriface-python=' + python], { packaged: true }));
  assert.equal(config.profile, null);
  const defence = sourceConfiguration(['--sentriface-data-dir=' + path.resolve('lib-x'), '--sentriface-python=' + python, '--sentriface-profile=defence'], { packaged: false });
  assert.deepEqual(defence.args.slice(-2), ['--development-profile', 'defence']);
  assert.throws(() => sourceConfiguration(['--sentriface-data-dir=/a', '--sentriface-python=' + python, '--sentriface-profile=commercial'], { packaged: false }));
  assert.throws(() => sourceConfiguration(['--sentriface-data-dir=/a', '--sentriface-python=' + python, '--sentriface-profile=civilian', '--sentriface-profile=defence'], { packaged: false }));
});
