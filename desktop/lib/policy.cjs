'use strict';
// Pure request, navigation and launch policy for the desktop host (#239).
// Every decision fails closed. Unit tests run under plain Node without Electron.

const ALLOWED_METHODS = new Set(['GET', 'POST', 'DELETE']);
// Resource types the React interface actually uses. Frames, plugins, sockets
// and beacons are refused.
const ALLOWED_RESOURCES = new Set(['mainFrame', 'stylesheet', 'script', 'image', 'font', 'xhr', 'media', 'other']);
const PROOF_HEADER = 'x-sentriface-desktop';
const SESSION_HEADER = 'x-sentriface-session';
// Chromium and Node switches that open an inspection or remote-control channel.
const DEBUG_SWITCHES = [
  '--inspect', '--inspect-brk', '--inspect-port', '--inspect-publish-uid', '--remote-debugging-port',
  '--remote-debugging-pipe', '--remote-allow-origins', '--js-flags', '--enable-logging', '--v=', '--vmodule',
];

function parse(url) {
  try {
    return new URL(url);
  } catch {
    return null;
  }
}

function requestAllowed(details, target) {
  if (!target || !target.origin || details.webContentsId !== target.webContentsId) return false;
  const url = parse(details.url);
  if (!url || url.protocol !== 'http:' || url.origin !== target.origin || url.username || url.password) return false;
  if (!ALLOWED_METHODS.has(details.method) || !ALLOWED_RESOURCES.has(details.resourceType)) return false;
  // The only document is the application root.
  if (details.resourceType === 'mainFrame') return details.method === 'GET' && url.href === target.origin + '/';
  return true;
}

function requestHeaders(headers, details, target) {
  const next = {};
  for (const [name, value] of Object.entries(headers || {})) {
    const lower = name.toLowerCase();
    if (lower === PROOF_HEADER) continue;
    // Media elements cannot send headers. The host supplies the page token instead of the URL.
    if (lower === SESSION_HEADER && isMedia(details.url)) continue;
    next[name] = value;
  }
  next['X-SentriFace-Desktop'] = target.proof;
  if (isMedia(details.url)) next['X-SentriFace-Session'] = target.session;
  return next;
}

function isMedia(url) {
  const parsed = parse(url);
  return Boolean(parsed && parsed.pathname === '/media');
}

function navigationAllowed(url, origin) {
  return Boolean(origin) && url === origin + '/';
}

function downloadAllowed(url, origin) {
  // Only files the interface generated itself, after an explicit operator action.
  return Boolean(origin) && typeof url === 'string' && url.startsWith('blob:' + origin + '/');
}

function safeFileName(name, fallback = 'sentriface-export') {
  const cleaned = String(name || '').normalize('NFC')
    .replace(/[\u0000-\u001f\u007f<>:"/\\|?*]/g, '_')
    .replace(/^[.\s]+|[.\s]+$/g, '')
    .slice(0, 120);
  if (!cleaned || /^(con|prn|aux|nul|com\d|lpt\d)(\..*)?$/i.test(cleaned)) return fallback;
  return cleaned;
}

function debugSwitches(argv) {
  return argv.filter(arg => DEBUG_SWITCHES.some(flag => arg === flag || arg.startsWith(flag.endsWith('=') ? flag : flag + '=')));
}

// Copy for an external link the desktop window will not open. Never echo a full URL.
function externalLinkSummary(url) {
  const parsed = parse(url);
  if (!parsed) return 'an address outside SentriFace';
  if (parsed.protocol === 'mailto:') return parsed.pathname.slice(0, 120);
  return (parsed.protocol + '//' + parsed.host).slice(0, 120);
}

module.exports = {
  ALLOWED_RESOURCES, debugSwitches, downloadAllowed, externalLinkSummary, isMedia,
  navigationAllowed, requestAllowed, requestHeaders, safeFileName,
};
