'use strict';
// Launch configuration (#239, #236 W3). Source development takes absolute paths from
// the launcher. An installed build takes nothing from its command line: it derives the
// backend from its own install folder and the library from the signed-in user's profile.
const path = require('node:path');
const fs = require('node:fs');

const PREFIX = '--sentriface-';
const BACKEND_DIRECTORY = 'backend';
const BACKEND_EXECUTABLE = 'SentriFaceEdge.exe';
const EDITIONS = new Set(['edge', 'flex']);

function option(argv, name) {
  const flag = PREFIX + name + '=';
  const values = argv.filter(arg => arg.startsWith(flag)).map(arg => arg.slice(flag.length));
  if (values.length > 1) throw Error('Repeated option');
  return values[0];
}

function sourceConfiguration(argv, { packaged }) {
  if (packaged) throw Error('Use packagedConfiguration for an installed build');
  const dataDir = option(argv, 'data-dir');
  const python = option(argv, 'python');
  const runtime = option(argv, 'runtime') || 'dev';
  const profile = option(argv, 'profile');
  if (!dataDir || !python || !path.isAbsolute(dataDir) || !path.isAbsolute(python)) throw Error('Absolute paths required');
  if (!['dev', 'onnx'].includes(runtime)) throw Error('Unknown runtime');
  if (profile !== undefined && !['civilian', 'defence'].includes(profile)) throw Error('Unknown development profile');
  if (!fs.statSync(python, { throwIfNoEntry: false })?.isFile()) throw Error('Python runtime not found');
  const args = ['-I', '-m', 'sentriface.desktop_service', '--data-dir', dataDir, '--runtime', runtime];
  if (runtime === 'onnx') args.push('--allow-unpackaged-source-onnx');
  // Simulated in unlicensed source development only. The backend refuses it elsewhere (#242).
  if (profile) args.push('--development-profile', profile);
  return { dataDir: path.resolve(dataDir), command: python, args, runtime, profile: profile || null, packaged: false };
}

// Identity written into the packaged app by the W3 build. Source runs have none.
function buildIdentity(manifest) {
  const identity = manifest && manifest.sentriface;
  if (!identity) return null;
  if (!EDITIONS.has(identity.edition) || identity.channel !== 'experimental' ||
      typeof identity.commit !== 'string' || !/^[0-9a-f]{40}$/.test(identity.commit)) {
    throw Error('Invalid packaged build identity');
  }
  return { edition: identity.edition, channel: identity.channel, commit: identity.commit };
}

function packagedConfiguration(argv, { execPath, env, platform = process.platform, identity }) {
  if (platform !== 'win32') throw Error('Packaged desktop builds are produced for Windows only');
  if (!identity) throw Error('Packaged build identity missing');
  // An installed build takes no argument at all: no development switch, path or profile,
  // and no Chromium switch (--no-sandbox, --proxy-server and the like) either.
  if (argv.length > 1) throw Error('Command-line options refused');
  const appDir = path.dirname(path.resolve(execPath));
  const command = path.join(appDir, BACKEND_DIRECTORY, BACKEND_EXECUTABLE);
  const stat = fs.lstatSync(command, { throwIfNoEntry: false });
  if (!stat || !stat.isFile() || stat.isSymbolicLink()) throw Object.assign(Error('Installed backend missing'), { code: 'SFE_MISSING_SERVICE' });
  const base = env.LOCALAPPDATA;
  if (!base || !path.isAbsolute(base)) throw Error('Local application data is unavailable');
  // The same library the installed browser edition uses (sentriface.paths.default_data_dir).
  const dataDir = path.join(path.resolve(base), 'SentriFace');
  return {
    dataDir, command, args: ['--desktop-service', '--data-dir', dataDir, '--runtime', 'onnx'],
    runtime: 'onnx', profile: null, packaged: true, edition: identity.edition,
  };
}

module.exports = { BACKEND_EXECUTABLE, buildIdentity, packagedConfiguration, sourceConfiguration };
