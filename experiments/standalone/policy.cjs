'use strict';
function allowed(details, origin, id) {
  try {
    const url = new URL(details.url);
    return details.webContentsId === id && url.protocol === 'http:' &&
      url.origin === origin && !url.username && !url.password &&
      ['GET', 'POST', 'DELETE'].includes(details.method) &&
      !['subFrame', 'object', 'webSocket'].includes(details.resourceType) &&
      (details.resourceType !== 'mainFrame' ||
       (details.method === 'GET' && url.href === origin + '/'));
  } catch {
    return false;
  }
}
module.exports = { allowed };
