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
  startup: 'SentriFace could not open the library safely.',
};

function startupMessage(reason) {
  return (STARTUP[reason] || STARTUP.startup) + ' Your files have been kept.';
}

module.exports = {
  startupMessage,
  backendStopped: 'SentriFace stopped unexpectedly. Saved records and checkpointed drafts are kept. Sign in again after it restarts.',
  rendererLost: 'The SentriFace window stopped responding twice. SentriFace will close to protect your records. Saved records and checkpointed drafts are kept.',
  finishing: 'SentriFace is finishing saving your work and will close automatically.',
  externalLink: target => `The desktop app does not open links outside SentriFace. If you need it, copy this address: ${target}`,
  configuration: 'SentriFace desktop mode was started without a valid library location.',
  debugging: 'SentriFace does not allow debugging or inspection options.',
};
