'use strict';
// The desktop window's Chromium profile is application-owned and ephemeral (#237, #239).
// It holds no library data, credentials or drafts. Those stay in the encrypted library.
const fs = require('node:fs');
const path = require('node:path');

const MARKER = '.sentriface-desktop-profile';
const MARKER_TEXT = 'SentriFace desktop profile v1. Contents are temporary and removed on startup.\n';
// Kept between launches: the ownership marker and non-sensitive window bounds.
const KEEP = new Set([MARKER, 'window-state.json', 'SingletonLock', 'SingletonSocket', 'SingletonCookie', 'lockfile']);

function profileDirectory(dataDir) {
  const resolved = path.resolve(dataDir);
  const parent = path.dirname(resolved);
  if (parent === resolved) throw Error('The library directory cannot be a filesystem root');
  return path.join(parent, path.basename(resolved) + '-Desktop');
}

// Create or adopt only an empty directory or one that already carries the marker.
function claimProfile(dir) {
  const stat = fs.lstatSync(dir, { throwIfNoEntry: false });
  if (stat && (!stat.isDirectory() || stat.isSymbolicLink())) throw Error('The desktop profile location is unsafe');
  if (!stat) fs.mkdirSync(dir, { recursive: true, mode: 0o700 });
  const marker = path.join(dir, MARKER);
  if (!fs.existsSync(marker)) {
    if (fs.readdirSync(dir).length) throw Error('The desktop profile location holds files SentriFace did not create');
    fs.writeFileSync(marker, MARKER_TEXT, { mode: 0o600 });
  }
  if (process.platform !== 'win32') fs.chmodSync(dir, 0o700);
  return dir;
}

// Remove every entry except the keep-list. Links are removed, never followed.
// At exit Chromium still holds files open on Windows, so retries only add delay.
function sweepProfile(dir, { retries = 2 } = {}) {
  if (!fs.existsSync(path.join(dir, MARKER))) return { removed: 0, failed: 0 };
  let removed = 0;
  let failed = 0;
  for (const name of fs.readdirSync(dir)) {
    if (KEEP.has(name)) continue;
    try {
      fs.rmSync(path.join(dir, name), { recursive: true, force: true, maxRetries: retries });
      removed += 1;
    } catch {
      failed += 1; // Still open on Windows. Removed at the next startup.
    }
  }
  return { removed, failed };
}

function inventory(dir) {
  const files = [];
  const walk = current => {
    for (const entry of fs.readdirSync(current, { withFileTypes: true })) {
      const full = path.join(current, entry.name);
      if (entry.isSymbolicLink()) files.push({ path: path.relative(dir, full), bytes: 0, link: true });
      else if (entry.isDirectory()) walk(full);
      else files.push({ path: path.relative(dir, full), bytes: fs.statSync(full).size });
    }
  };
  if (fs.existsSync(dir)) walk(dir);
  return files;
}

function readWindowState(dir) {
  try {
    const value = JSON.parse(fs.readFileSync(path.join(dir, 'window-state.json'), 'utf8'));
    const numbers = ['x', 'y', 'width', 'height'].every(key => Number.isInteger(value[key]));
    return numbers && value.width >= 640 && value.height >= 480 ? value : null;
  } catch {
    return null;
  }
}

function writeWindowState(dir, bounds, maximized) {
  try {
    const { x, y, width, height } = bounds;
    fs.writeFileSync(path.join(dir, 'window-state.json'), JSON.stringify({ x, y, width, height, maximized: Boolean(maximized) }), { mode: 0o600 });
  } catch {
    // Window placement is a convenience only.
  }
}

module.exports = { KEEP, MARKER, claimProfile, inventory, profileDirectory, readWindowState, sweepProfile, writeWindowState };
