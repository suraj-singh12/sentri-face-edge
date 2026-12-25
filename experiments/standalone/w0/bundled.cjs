'use strict';
// Staged application entry only. A standalone launch owns a fresh synthetic lab.
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');
const { app } = require('electron');
if (!app.isPackaged) throw Error('Staged runtime required');
const prefix = path.join(process.resourcesPath, 'python');
const test = process.env.SFE_CHECK;
for (const key of Object.keys(process.env)) {
  if (/^(SENTRIFACE_|NODE_|PYTHON|VIRTUAL_ENV|ELECTRON_|SFE_)/i.test(key) &&
      !(test && ['SFE_LAB', 'SFE_CHECK'].includes(key))) delete process.env[key];
}
const env = process.env;
if (!test) {
  const crypto = require('node:crypto');
  env.SFE_LAB = path.join(os.tmpdir(), 'sfe-lab-' + crypto.randomBytes(4).toString('hex'));
  fs.mkdirSync(env.SFE_LAB, { mode: 0o700 });
  fs.mkdirSync(path.join(env.SFE_LAB, 'profile'));
  fs.writeFileSync(path.join(env.SFE_LAB, '.synthetic'), '');
  app.on('quit', () => {
    // Do not recursively remove any user-provided path.
    try { fs.rmSync(env.SFE_LAB, { recursive: true, force: true }); } catch {}
  });
}
env.SFE_PYTHON = path.join(prefix, process.platform === 'win32' ? 'python.exe' : 'bin/python3.12');
env.SFE_UI = path.join(prefix, 'site/sentriface/ui_static');
env.SENTRIFACE_DATA_DIR = path.join(env.SFE_LAB, 'library');
env.SENTRIFACE_MODEL_DIR = path.join(env.SENTRIFACE_DATA_DIR, 'models');
env.SFE_BUNDLE = prefix;
if (process.platform === 'linux') env.LD_LIBRARY_PATH = path.join(prefix, 'lib');
require(test ? './w0/check.cjs' : './main.cjs');
