'use strict';
const test = require('node:test');
const assert = require('node:assert/strict');
const { allowed } = require('./policy.cjs');
const origin = 'http://127.0.0.1:34123';
const request = { webContentsId: 9, url: origin + '/', method: 'GET', resourceType: 'mainFrame' };
test('permit only the bound window and exact root document', () => {
  assert.ok(allowed(request, origin, 9));
  for (const url of ['invalid', origin + '/api/health', 'file:///test', 'data:text/plain,hello',
    'http://localhost:34123/', 'https://127.0.0.1:34123/', 'http://127.0.0.1:34124/',
    'http://user@127.0.0.1:34123/', 'http://127.0.0.1:34123@example.invalid/']) {
    assert.ok(!allowed({ ...request, url }, origin, 9));
  }
  assert.ok(!allowed(request, origin, 8));
  for (const resourceType of ['subFrame', 'object', 'webSocket'])
    assert.ok(!allowed({ ...request, resourceType }, origin, 9));
});
test('same-origin resources retain application methods', () => {
  for (const method of ['GET', 'POST', 'DELETE', 'CONNECT']) {
    const xhr = { ...request, method, resourceType: 'xhr', url: origin + '/api/profile' };
    assert.equal(allowed(xhr, origin, 9), method !== 'CONNECT');
  }
});
