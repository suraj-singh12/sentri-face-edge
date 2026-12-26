// Assemble the experimental Windows desktop application folder (#236 W3). Build time only.
// Input: one JSON argument written by scripts/package_desktop_windows.py.
//
//   runtime      extracted, SHA-256-verified Electron win32-x64 folder
//   ffmpeg       verified ffmpeg.dll built without proprietary codecs (Electron's ffmpeg zip)
//   output       empty folder to create
//   app          desktop/ source folder (main.cjs, lib/)
//   icon         SentriFace .ico
//   identity     { product, edition, commit, version, versionQuad, executable }
//
// Steps: copy the runtime, rename the executable, drop the default app, swap in the
// open-codec FFmpeg, pack the host into app.asar with per-file integrity, write icon,
// version strings and the ASAR integrity resource, then flip the security fuses and
// read them back. Any mismatch stops the build.
import crypto from 'node:crypto';
import fs from 'node:fs';
import path from 'node:path';
import * as asar from '@electron/asar';
import { FuseState, FuseV1Options, FuseVersion, flipFuses, getCurrentFuseWire } from '@electron/fuses';
import { Data, NtExecutable, NtExecutableResource, Resource } from 'resedit';

const input = JSON.parse(process.argv[2]);
const { runtime, ffmpeg, output, app, icon, identity } = input;
const HOST_FILES = ['main.cjs', ...fs.readdirSync(path.join(app, 'lib')).filter(name => name.endsWith('.cjs')).map(name => 'lib/' + name)];

// Fuses this build requires. Anything else stays at Electron's default.
export const FUSES = {
  [FuseV1Options.RunAsNode]: false,
  [FuseV1Options.EnableCookieEncryption]: true,
  [FuseV1Options.EnableNodeOptionsEnvironmentVariable]: false,
  [FuseV1Options.EnableNodeCliInspectArguments]: false,
  [FuseV1Options.EnableEmbeddedAsarIntegrityValidation]: true,
  [FuseV1Options.OnlyLoadAppFromAsar]: true,
  [FuseV1Options.LoadBrowserProcessSpecificV8Snapshot]: false,
  [FuseV1Options.GrantFileProtocolExtraPrivileges]: false,
};

function fail(message) {
  console.error('assemble: ' + message);
  process.exit(2);
}

function sha256(buffer) {
  return crypto.createHash('sha256').update(buffer).digest('hex');
}

if (fs.existsSync(output)) fail('output folder already exists');
if (!/^[A-Za-z][A-Za-z0-9]*\.exe$/.test(identity.executable)) fail('invalid executable name');
fs.cpSync(runtime, output, { recursive: true, errorOnExist: true, verbatimSymlinks: true });
const executable = path.join(output, identity.executable);
fs.renameSync(path.join(output, 'electron.exe'), executable);
fs.rmSync(path.join(output, 'resources', 'default_app.asar'), { force: true });
fs.copyFileSync(ffmpeg, path.join(output, 'ffmpeg.dll'));

// The host only: no tests, build tools, runtime pin or development launcher.
const stage = fs.mkdtempSync(path.join(path.dirname(output), 'desktop-app-'));
try {
  for (const file of HOST_FILES) {
    fs.mkdirSync(path.dirname(path.join(stage, file)), { recursive: true });
    fs.copyFileSync(path.join(app, file), path.join(stage, file));
  }
  const manifest = {
    name: 'sentriface-edge-desktop', productName: identity.product, version: identity.version,
    private: true, license: 'UNLICENSED', main: 'main.cjs',
    sentriface: { edition: identity.edition, channel: 'experimental', commit: identity.commit },
  };
  fs.writeFileSync(path.join(stage, 'package.json'), JSON.stringify(manifest, null, 2) + '\n');
  const archive = path.join(output, 'resources', 'app.asar');
  await asar.createPackage(stage, archive);
  const { headerString } = asar.getRawHeader(archive);
  const headerHash = sha256(Buffer.from(headerString, 'utf8'));
  const listed = asar.listPackage(archive, { isPack: false }).map(entry => entry.replace(/\\/g, '/')).sort();

  // Icon, version strings and the ASAR integrity resource, as Electron Packager writes them.
  const exe = NtExecutable.from(fs.readFileSync(executable), { ignoreCert: true });
  const res = NtExecutableResource.from(exe);
  const groups = Resource.IconGroupEntry.fromEntries(res.entries);
  if (groups.length !== 1) fail('expected one icon group in the runtime executable');
  const iconFile = Data.IconFile.from(fs.readFileSync(icon));
  Resource.IconGroupEntry.replaceIconsForResource(res.entries, groups[0].id, groups[0].lang, iconFile.icons.map(item => item.data));
  const versions = Resource.VersionInfo.fromEntries(res.entries);
  if (versions.length !== 1) fail('expected one version resource');
  const [major, minor, patch, build] = identity.versionQuad.split('.').map(Number);
  versions[0].setFileVersion(major, minor, patch, build);
  versions[0].setProductVersion(major, minor, patch, build);
  const languages = versions[0].getAllLanguagesForStringValues();
  if (languages.length !== 1) fail('expected one version language');
  versions[0].setStringValues(languages[0], {
    CompanyName: 'Suraj Singh',
    FileDescription: identity.product,
    FileVersion: identity.versionQuad,
    InternalName: identity.executable.replace(/\.exe$/, ''),
    LegalCopyright: 'Copyright (c) 2026 Suraj Singh. All rights reserved.',
    OriginalFilename: identity.executable,
    ProductName: identity.product,
    ProductVersion: `${identity.version} experimental ${identity.commit.slice(0, 12)}`,
  });
  // Electron marks its runtime Squirrel-aware. This build is installed by Inno Setup.
  versions[0].removeStringValue(languages[0], 'SquirrelAwareVersion');
  versions[0].outputToResourceEntries(res.entries);
  const integrity = Buffer.from(JSON.stringify([{ file: 'resources\\app.asar', alg: 'sha256', value: headerHash }]), 'utf8');
  res.entries = res.entries.filter(entry => !(entry.type === 'INTEGRITY' && entry.id === 'ELECTRONASAR'));
  res.entries.push({
    type: 'INTEGRITY', id: 'ELECTRONASAR', lang: languages[0].lang, codepage: languages[0].codepage,
    bin: integrity.buffer.slice(integrity.byteOffset, integrity.byteOffset + integrity.length),
  });
  res.outputResource(exe);
  // The runtime's Microsoft signature no longer matches after these edits. The build is unsigned.
  fs.writeFileSync(executable, Buffer.from(exe.generate()));

  await flipFuses(executable, { version: FuseVersion.V1, strictlyRequireAllFuses: false, ...FUSES });
  const wire = await getCurrentFuseWire(executable);
  const fuses = {};
  for (const [option, wanted] of Object.entries(FUSES)) {
    const state = wire[option];
    fuses[FuseV1Options[option]] = state === FuseState.ENABLE ? 'enabled' : state === FuseState.DISABLE ? 'disabled' : 'removed';
    if ((wanted && state !== FuseState.ENABLE) || (!wanted && state !== FuseState.DISABLE)) fail('fuse did not take effect: ' + FuseV1Options[option]);
  }

  // Read the integrity resource back from the final executable.
  const final = NtExecutableResource.from(NtExecutable.from(fs.readFileSync(executable), { ignoreCert: true }));
  const stored = final.entries.filter(entry => entry.type === 'INTEGRITY' && entry.id === 'ELECTRONASAR');
  if (stored.length !== 1 || Buffer.from(stored[0].bin).toString('utf8') !== integrity.toString('utf8')) fail('integrity resource was not written');

  const report = {
    executable: identity.executable, product: identity.product, edition: identity.edition, commit: identity.commit,
    asar: { files: listed, header_sha256: headerHash, sha256: sha256(fs.readFileSync(archive)) },
    fuses, ffmpeg_sha256: sha256(fs.readFileSync(path.join(output, 'ffmpeg.dll'))),
    executable_sha256: sha256(fs.readFileSync(executable)),
  };
  fs.writeFileSync(path.join(path.dirname(output), 'desktop-assembly.json'), JSON.stringify(report, null, 2) + '\n');
  console.log(JSON.stringify({ fuses, asar_files: listed.length }));
} finally {
  fs.rmSync(stage, { recursive: true, force: true });
}
