'use strict';
// Launch configuration for source development (#239). Packaged distribution is
// W3 work and is refused here until it defines the installed backend path.
const path = require('node:path');
const fs = require('node:fs');

const PREFIX = '--sentriface-';

function option(argv, name) {
  const flag = PREFIX + name + '=';
  const values = argv.filter(arg => arg.startsWith(flag)).map(arg => arg.slice(flag.length));
  if (values.length > 1) throw Error('Repeated option');
  return values[0];
}

function sourceConfiguration(argv, { packaged }) {
  if (packaged) throw Error('Packaged desktop distribution is not enabled in this build');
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
  return { dataDir: path.resolve(dataDir), command: python, args, runtime, profile: profile || null };
}

module.exports = { sourceConfiguration };
