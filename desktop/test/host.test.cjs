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
  const good = { protocol: 1, status: 'ready', port: 50123, proof: 'b'.repeat(64), session: 'T'.repeat(43), product: 'SentriFace Edge', edition: 'edge' };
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
  child.stdout.write(JSON.stringify({ protocol: 1, status: 'ready', port: 50123, proof: 'c'.repeat(64), session: 'U'.repeat(43), product: 'SentriFace Edge', edition: 'source' }) + '\n');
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

const { parseStatus } = require('../lib/backend.cjs');
const { buildIdentity, packagedConfiguration } = require('../lib/config.cjs');
const messages = require('../lib/messages.cjs');

test('status records after readiness are bounded, typed and never trusted beyond their fields', () => {
  assert.deepEqual(parseStatus(JSON.stringify({ protocol: 1, status: 'draining', active: 2, elapsed: 14 })),
    { status: 'draining', active: 2, elapsed: 14, reason: null });
  assert.deepEqual(parseStatus(JSON.stringify({ protocol: 1, status: 'stopping', reason: 'requested' })),
    { status: 'stopping', active: null, elapsed: null, reason: 'requested' });
  assert.equal(parseStatus(JSON.stringify({ protocol: 1, status: 'ready', port: 1 })), null);
  assert.equal(parseStatus(JSON.stringify({ protocol: 2, status: 'draining' })), null);
  assert.equal(parseStatus('not json'), null);
  assert.equal(parseStatus('x'.repeat(5000)), null);
  assert.equal(parseStatus(JSON.stringify({ protocol: 1, status: 'stopping', reason: '../../etc' })).reason, null);
  assert.equal(parseStatus(JSON.stringify({ protocol: 1, status: 'draining', active: -1 })).active, null);
});

test('the supervisor forwards drain progress and treats a reported stop as expected', async () => {
  const child = fakeChild();
  const backend = new Backend({ command: 'backend', args: [], env: {}, spawnImpl: () => child });
  const statuses = [];
  backend.on('status', status => statuses.push(status.status));
  const ready = new Promise(resolve => backend.once('ready', resolve));
  backend.start();
  child.stdout.write(JSON.stringify({ protocol: 1, status: 'ready', port: 50123, proof: 'd'.repeat(64), session: 'V'.repeat(43), product: 'SentriFace Edge', edition: 'edge' }) + '\n');
  await ready;
  child.stdout.write('{"protocol":1,"status":"draining","active":1,"elapsed":2}\n{"protocol":1,"status":"stopped","elapsed":3}\n');
  await new Promise(resolve => setImmediate(resolve));
  const exit = new Promise(resolve => backend.once('exit', resolve));
  child.emit('exit', 0, null); // the backend stopped by itself, for example for the installer
  const result = await exit;
  assert.deepEqual(statuses, ['draining', 'stopped']);
  assert.equal(result.expected, true);
  assert.equal(result.finished.status, 'stopped');
});

test('a crash without a stop record is not expected, and readiness must name its edition', async () => {
  const child = fakeChild();
  const backend = new Backend({ command: 'backend', args: [], env: {}, spawnImpl: () => child });
  const ready = new Promise(resolve => backend.once('ready', resolve));
  backend.start();
  child.stdout.write(JSON.stringify({ protocol: 1, status: 'ready', port: 50124, proof: 'e'.repeat(64), session: 'W'.repeat(43), product: 'SentriFace Edge Flex', edition: 'flex' }) + '\n');
  assert.equal((await ready).edition, 'flex');
  const exit = new Promise(resolve => backend.once('exit', resolve));
  child.emit('exit', 1, null);
  assert.equal((await exit).expected, false);
  const noEdition = { protocol: 1, status: 'ready', port: 50125, proof: 'f'.repeat(64), session: 'X'.repeat(43), product: 'SentriFace Edge' };
  assert.equal(parseReadiness(JSON.stringify(noEdition)).status, 'failed');
});

test('an installed build takes its backend and library from the installation, never the command line', () => {
  const root = fs.mkdtempSync(path.join(os.tmpdir(), 'sfe-installed- É '));
  try {
    const exe = path.join(root, 'SentriFaceEdgeDesktop.exe');
    fs.writeFileSync(exe, '');
    const identity = buildIdentity({ sentriface: { edition: 'flex', channel: 'experimental', commit: 'a'.repeat(40) } });
    const env = { LOCALAPPDATA: path.join(root, 'Local AppData') };
    assert.throws(() => packagedConfiguration([exe], { execPath: exe, env, platform: 'win32', identity }), /backend/i);
    fs.mkdirSync(path.join(root, 'backend'));
    fs.writeFileSync(path.join(root, 'backend', 'SentriFaceEdge.exe'), '');
    const config = packagedConfiguration([exe], { execPath: exe, env, platform: 'win32', identity });
    assert.equal(config.command, path.join(root, 'backend', 'SentriFaceEdge.exe'));
    assert.equal(config.dataDir, path.join(root, 'Local AppData', 'SentriFace'));
    assert.deepEqual(config.args, ['--desktop-service', '--data-dir', config.dataDir, '--runtime', 'onnx']);
    assert.equal(config.edition, 'flex');
    assert.equal(config.profile, null);
    for (const refused of ['--sentriface-profile=defence', '--SENTRIFACE-data-dir=C:\\x', '--sentriface-python=C:\\py.exe',
      '--no-sandbox', '--proxy-server=http://10.0.0.1:8080', '--disable-web-security', 'C:\\Users\\x\\file.txt'])
      assert.throws(() => packagedConfiguration([exe, refused], { execPath: exe, env, platform: 'win32', identity }), /Command-line options refused/);
    assert.throws(() => packagedConfiguration([exe], { execPath: exe, env: {}, platform: 'win32', identity }));
    assert.throws(() => packagedConfiguration([exe], { execPath: exe, env, platform: 'linux', identity }));
    assert.throws(() => packagedConfiguration([exe], { execPath: exe, env, platform: 'win32', identity: null }));
  } finally {
    fs.rmSync(root, { recursive: true, force: true });
  }
});

test('build identity is strict and source runs have none', () => {
  assert.equal(buildIdentity({ productName: 'SentriFace Edge' }), null);
  for (const bad of [{ edition: 'pro', channel: 'experimental', commit: 'a'.repeat(40) },
    { edition: 'edge', channel: 'stable', commit: 'a'.repeat(40) }, { edition: 'edge', channel: 'experimental', commit: 'HEAD' }])
    assert.throws(() => buildIdentity({ sentriface: bad }));
});

test('the finishing notice always explains what it is waiting for', () => {
  assert.match(messages.finishingText(2, 12, false).join(' '), /2 operations still in progress \(12 s\)/);
  assert.match(messages.finishingText(1, 0, false).join(' '), /1 operation still in progress\./);
  assert.match(messages.finishingText(null, 4, true).join(' '), /longer than usual.*drain-slow/);
  for (const reason of ['protection', 'edition']) assert.doesNotMatch(messages.startupMessage(reason), /could not open the library safely/);
});

test('startup failures that a retry cannot fix offer only Close', () => {
  assert.deepEqual([...messages.FINAL_STARTUP_REASONS].sort(), ['already_running', 'edition', 'profile', 'protection', 'runtime']);
  for (const retryable of ['startup', 'timeout', 'protocol', 'spawn', 'models']) assert.ok(!messages.FINAL_STARTUP_REASONS.includes(retryable));
  assert.throws(() => messages.FINAL_STARTUP_REASONS.push('x'));
});

test('a crash after a stop record is still a crash, and a protection stop carries its reason', async () => {
  const child = fakeChild();
  const backend = new Backend({ command: 'backend', args: [], env: {}, spawnImpl: () => child });
  const statuses = [];
  backend.on('status', status => statuses.push(status));
  const ready = new Promise(resolve => backend.once('ready', resolve));
  backend.start();
  child.stdout.write(JSON.stringify({ protocol: 1, status: 'ready', port: 50126, proof: 'a'.repeat(64), session: 'Y'.repeat(43), product: 'SentriFace Edge', edition: 'edge' }) + '\n');
  await ready;
  child.stdout.write('{"protocol":1,"status":"stopping","reason":"protection"}\n{"protocol":1,"status":"stopped","elapsed":0}\n');
  await new Promise(resolve => setImmediate(resolve));
  assert.equal(statuses[0].reason, 'protection');
  const exit = new Promise(resolve => backend.once('exit', resolve));
  child.emit('exit', 3221225477, null); // access violation after the record
  const result = await exit;
  assert.equal(result.expected, false);
  assert.equal(result.finished.status, 'stopping');
});

test('loss of offline protection is explained, offers recovery and names a support code', () => {
  assert.match(messages.protectionLost, /offline protection/);
  assert.match(messages.protectionLost, /Windows Defender Firewall/);
  assert.match(messages.protectionLost, /Try again/);
  assert.match(messages.protectionLost, /kept/);
  assert.match(messages.protectionLost, /protection-lost/);
  assert.match(messages.missingService, /Reinstall/);
  // The host routes the reason to its own handler and ignores the following exit.
  const main = fs.readFileSync(path.join(__dirname, '..', 'main.cjs'), 'utf8');
  assert.match(main, /status\.reason === 'protection'\) return protectionLost\(backend\)/);
  assert.match(main, /host\.phase === 'protection'\) return;/);
  assert.match(main, /ELECTRON_ENABLE_LOGGING/);
});
