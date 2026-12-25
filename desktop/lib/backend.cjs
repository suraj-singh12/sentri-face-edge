'use strict';
// Supervises the one Python backend owned by this window (#239).
// Readiness arrives once on the child's standard output. Control records go to
// its standard input. Closing standard input asks the backend to stop safely.
const { spawn } = require('node:child_process');
const { EventEmitter } = require('node:events');

const PROTOCOL = 1;
const RECORD_LIMIT = 1024;
const STARTUP_TIMEOUT_MS = 90_000;

function parseReadiness(line) {
  if (typeof line !== 'string' || line.length > RECORD_LIMIT) return { status: 'failed', reason: 'protocol' };
  let record;
  try {
    record = JSON.parse(line);
  } catch {
    return { status: 'failed', reason: 'protocol' };
  }
  if (!record || record.protocol !== PROTOCOL) return { status: 'failed', reason: 'protocol' };
  if (record.status === 'failed') {
    return { status: 'failed', reason: typeof record.reason === 'string' ? record.reason.slice(0, 40) : 'startup' };
  }
  const { port, proof, session, product } = record;
  if (record.status !== 'ready' || !Number.isInteger(port) || port < 1024 || port > 65535 ||
      typeof proof !== 'string' || !/^[a-f0-9]{64}$/.test(proof) ||
      typeof session !== 'string' || !/^[A-Za-z0-9_-]{20,128}$/.test(session) ||
      !['SentriFace Edge', 'SentriFace Edge Flex'].includes(product)) {
    return { status: 'failed', reason: 'protocol' };
  }
  return { status: 'ready', port, proof, session, product, origin: 'http://127.0.0.1:' + port };
}

function childEnvironment(env, platform = process.platform) {
  // Drop variables that change how Electron, Node or Python load code.
  const blocked = /^(ELECTRON_|NODE_|PYTHON|VIRTUAL_ENV$|SENTRIFACE_|LD_PRELOAD$|DYLD_)/i;
  const next = {};
  for (const [name, value] of Object.entries(env)) if (!blocked.test(name)) next[name] = value;
  next.PYTHONUTF8 = '1';
  next.PYTHONDONTWRITEBYTECODE = '1';
  if (platform === 'win32') next.PYTHONIOENCODING = 'utf-8';
  return next;
}

class Backend extends EventEmitter {
  constructor({ command, args, env, timeoutMs = STARTUP_TIMEOUT_MS, spawnImpl = spawn }) {
    super();
    Object.assign(this, { command, args, env, timeoutMs, spawnImpl });
    this.state = 'idle';
    this.child = null;
  }

  start() {
    if (this.state !== 'idle') throw Error('Backend already started');
    this.state = 'starting';
    this.startedAt = Date.now();
    const child = this.child = this.spawnImpl(this.command, this.args, {
      env: this.env, shell: false, windowsHide: true, stdio: ['pipe', 'pipe', 'ignore'],
    });
    let buffer = '';
    const timer = setTimeout(() => this.fail('timeout'), this.timeoutMs);
    const onData = chunk => {
      buffer += chunk.toString('utf8');
      if (buffer.length > RECORD_LIMIT && !buffer.includes('\n')) return this.fail('protocol');
      const end = buffer.indexOf('\n');
      if (end < 0) return;
      clearTimeout(timer);
      child.stdout.off('data', onData);
      child.stdout.resume(); // Discard anything later. The backend writes nothing else.
      const record = parseReadiness(buffer.slice(0, end).trim());
      if (record.status !== 'ready') return this.fail(record.reason);
      if (this.state !== 'starting') return;
      this.state = 'ready';
      this.ready = record;
      this.emit('ready', record, Date.now() - this.startedAt);
    };
    child.stdout.on('data', onData);
    child.stdin.on('error', () => {});
    child.once('error', () => this.fail('spawn'));
    child.once('exit', (code, signal) => {
      clearTimeout(timer);
      const previous = this.state;
      this.state = 'exited';
      this.exitCode = code;
      this.emit('exit', { code, signal, expected: previous === 'stopping', previous });
    });
    return this;
  }

  fail(reason) {
    if (this.state !== 'starting') return;
    this.state = 'failing';
    this.emit('failed', reason);
    this.stop();
  }

  control(command) {
    if (!['lock', 'recover'].includes(command) || this.state !== 'ready') return false;
    try {
      this.child.stdin.write(command + '\n');
      return true;
    } catch {
      return false;
    }
  }

  stop() {
    // A stop record or end of input lets the backend finish durable work first.
    if (!this.child || this.state === 'exited') return Promise.resolve(this.exitCode);
    if (this.state !== 'failing') this.state = 'stopping';
    const exited = new Promise(resolve => this.child.once('exit', code => resolve(code)));
    try {
      this.child.stdin.end('stop\n');
    } catch {
      // The pipe is already closed. The child sees end of input.
    }
    return exited;
  }

  get pid() {
    return this.child?.pid;
  }
}

module.exports = { Backend, PROTOCOL, RECORD_LIMIT, childEnvironment, parseReadiness };
