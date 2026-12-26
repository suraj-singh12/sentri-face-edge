'use strict';
// Operator copy for host-level failures. No paths, stack traces or secrets.
const STARTUP = {
  already_running: 'SentriFace is already open on this computer, possibly in a web browser. Close it there, then open the desktop app again.',
  models: 'SentriFace could not load its recognition setup. Open SentriFace in the usual way to finish setup or recovery.',
  runtime: 'This desktop build cannot use the selected recognition runtime.',
  timeout: 'SentriFace took too long to open the library.',
  protocol: 'SentriFace could not start its local service safely.',
  spawn: 'SentriFace could not start its local service.',
  not_supervised: 'SentriFace could not start its local service safely.',
  profile: 'A development profile is available only in unlicensed source development. Start without --profile.',
  protection: 'SentriFace could not confirm its offline protection (Windows Defender Firewall rules for this installation). Reinstall SentriFace or ask your administrator.',
  edition: 'This desktop app and its local service belong to different SentriFace editions. Reinstall SentriFace.',
  startup: 'SentriFace could not open the library safely.',
};

function startupMessage(reason) {
  return (STARTUP[reason] || STARTUP.startup) + ' Your files have been kept.';
}

// Startup failures a retry cannot fix: offer Close only (#240 review correction 5).
const FINAL_STARTUP_REASONS = Object.freeze(['already_running', 'profile', 'runtime', 'protection', 'edition']);

module.exports = {
  FINAL_STARTUP_REASONS,
  startupMessage,
  backendStopped: 'SentriFace stopped unexpectedly. Saved records and checkpointed drafts are kept. Sign in again after it restarts.',
  rendererLost: 'The SentriFace window stopped responding twice. SentriFace will close to protect your records. Saved records and checkpointed drafts are kept.',
  finishing: 'SentriFace is finishing saving your work and will close automatically.',
  protectionLost: 'SentriFace stopped to protect your records. Its offline protection (the Windows Defender Firewall rules ' +
    'for this installation) is no longer in place, so it will not run until the protection is restored. Work that was ' +
    'already being saved was completed. Saved records and checkpointed drafts are kept. Ask your administrator to ' +
    'restore the protection, or reinstall SentriFace, then choose Try again. Support code: protection-lost.',
  missingService: 'SentriFace is not installed completely: its local service is missing. Reinstall SentriFace. Your files have been kept.',
  finishingText: (active, seconds, stalled) => {
    const work = active === null ? 'Your work' : active === 1 ? '1 operation' : `${active} operations`;
    const lines = [`Finishing saving your work. ${work} still in progress${seconds ? ` (${seconds} s)` : ''}.`,
      'SentriFace closes by itself when everything is saved.'];
    if (stalled) lines.push('This is taking longer than usual. Nothing is lost while you wait. Keep this window open. Support code: drain-slow.');
    return lines;
  },
  externalLink: target => `The desktop app does not open links outside SentriFace. If you need it, copy this address: ${target}`,
  configuration: 'SentriFace desktop mode was started without a valid library location.',
  debugging: 'SentriFace does not allow debugging or inspection options.',
  arguments: 'SentriFace does not accept command-line options. Open it from the Start menu.',
};
