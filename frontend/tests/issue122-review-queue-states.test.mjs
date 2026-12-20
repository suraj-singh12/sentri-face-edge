// Issue #122 A3: Review photos never shows an empty "Review Queue" list. Each batch state routes
// to the screen that matches what is left to do, and nothing is concluded from unloaded data.
import test, { before, after } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import React from 'react';
import { renderToStaticMarkup } from 'react-dom/server';
import { MantineProvider } from '@mantine/core';
import { createServer } from 'vite';

let server, QueueView;
before(async () => {
  server = await createServer({ server: { middlewareMode: true, hmr: false }, appType: 'custom' });
  ({ QueueView } = await server.ssrLoadModule('/src/views/QueueView.jsx'));
});
after(async () => { await server?.close(); });

const render = (props) => {
  const originalDocument = globalThis.document;
  globalThis.document = { querySelector: () => null };
  try {
    return renderToStaticMarkup(React.createElement(MantineProvider, {}, React.createElement(QueueView, {
      queueSessions: [{ session_id: 's', created_at: '2026-12-09T08:00:00Z' }], queueGroups: [], visibleQueueGroups: [],
      queueSessionId: 's', queueLoadedSessionId: 's', queueReviewStats: {}, encounterReviews: [], encounterMedia: [], ...props,
    })));
  } finally {
    if (originalDocument === undefined) delete globalThis.document;
    else globalThis.document = originalDocument;
  }
};
const face = (id, decision = null) => ({ face_id: id, decision, crop_path: '', media_id: 'm' });
const review = (values = {}) => ({ review_id: 'r', status: 'IN_PROGRESS', phase: 'IDENTITIES', sequence_number: 0,
  event_details_complete: true, identity_resolved: 2, identity_total: 2, media: [{ media_id: 'm', media_path: '' }],
  faces: [face('a', 'ACCEPT_NEW_PERSON'), face('b', 'EXCLUDE')], event_details: { event_occasion: 'Briefing' }, ...values });
const group = (id, status, faceId) => ({ group_id: id, session_id: 's', status, faces: [{ init_face_id: faceId, image_path: '' }], matches: [] });

test('a selected batch that has not loaded yet shows that it is opening, not an empty queue', () => {
  const html = render({ queueLoadedSessionId: '' });
  assert.match(html, /Opening this batch…/);
  assert.doesNotMatch(html, /Review Queue|0 groups|pending groups/);
});

test('a failed read keeps the batch recoverable with Try again', () => {
  const html = render({ queueLoadedSessionId: '', queueLoadFailure: { sessionId: 's', message: 'Failed to fetch.' } });
  assert.match(html, /This batch could not be opened/);
  assert.match(html, /Failed to fetch\. Your photos and decisions are kept\./);
  assert.match(html, />Try again</);
  assert.doesNotMatch(html, /Review Queue/);
});

test('a loaded batch with nothing left to review returns to the Review photos landing', () => {
  const html = render({ encounterReviews: [review({ status: 'COMPLETED' })] });
  assert.match(html, /<h2>Review photos<\/h2>/);
  assert.doesNotMatch(html, /Review Queue|0 groups/);
});

test('photos still to be grouped show grouping, and Event details pending shows the Event step', () => {
  const grouping = render({ encounterMedia: [{ media_id: 'm', media_path: '', face_count: 1, original_name: 'a.jpg' }] });
  assert.match(grouping, /Group photos by Event/);
  const event = review({ phase: 'EVENT', event_details_complete: false, identity_resolved: 0 });
  const details = render({ encounterReviews: [event], activeEncounter: event, encounterMedia: [{ media_id: 'm', media_path: '', face_count: 1 }] });
  assert.match(details, /Opening Event details…/);
  for (const html of [grouping, details]) assert.doesNotMatch(html, /Review Queue/);
});

test('when every face is decided the Faces step offers Continue instead of an empty group list', () => {
  const active = review();
  const html = render({ encounterReviews: [active], activeEncounter: active, encounterMedia: [{ media_id: 'm', media_path: '', face_count: 2 }] });
  assert.match(html, /Every face has a decision/);
  assert.match(html, /2 of 2 faces resolved/);
  assert.match(html, /Continue to Relations/);
  assert.doesNotMatch(html, /Review Queue|0 groups|pending groups|No groups match this filter/);
});

test('faces left for later stay recoverable from the Faces step', () => {
  const active = review({ identity_resolved: 1, faces: [face('a', 'ACCEPT_NEW_PERSON'), face('b', 'SKIP')] });
  const skipped = [group('deferred', 'skipped', 'b')];
  const html = render({ encounterReviews: [active], activeEncounter: active, visibleQueueGroups: skipped, queueGroups: skipped,
    encounterMedia: [{ media_id: 'm', media_path: '', face_count: 2 }] });
  assert.match(html, /1 face left for later/);
  assert.match(html, /Review skipped now \(1\)/);
  assert.match(html, /<button[^>]*disabled=""[^>]*>(?:(?!<\/button>)[\s\S])*Continue to Relations/);
});

test('processing failures keep their message and Dismiss without the group list', () => {
  const html = render({ queueProgress: { status: 'failed', error: 'The folder could not be read.' } });
  assert.match(html, /Processing stopped/);
  assert.match(html, /The folder could not be read\./);
  assert.doesNotMatch(html, /Review Queue/);
});

test('batches saved before Event review keep their group list, which distinguishes an empty filter', () => {
  const legacy = [group('g1', 'pending', 'x')];
  const html = render({ queueGroups: legacy });
  assert.match(html, /Review Queue/);
  assert.match(html, /1 group/);
  assert.match(html, /Showing 1 of 1 pending groups/);
});

test('Issue #122 review: Discard Event and Cancel attachment stay reachable from the review bar', () => {
  const queue = readFileSync(new URL('../src/views/QueueView.jsx', import.meta.url), 'utf8');
  assert.match(queue, /aria-label="More review actions"/);
  assert.match(queue, /openReviewConfirmation\(\(\) => attaching \? setAttachmentToClose\(attachment\) : setDiscardEncounterOpen\(true\)\)\}>\s*\{attaching \? "Cancel attachment…" : "Discard Event…"\}/);
});

test('Issue #122 review: the backup summary is green only when the latest copy can be restored', () => {
  const debug = readFileSync(new URL('../src/views/DebugView.jsx', import.meta.url), 'utf8');
  assert.match(debug, /const latestUsable = latest && latest\.verified && latest\.complete && latest\.restorable !== false;/);
  assert.match(debug, /This backup cannot be restored because its integrity check found a problem\./);
});

test('photo discard follows the displayed face and skips undetected leading photos by default', async () => {
  const { reviewPhotoPath } = await server.ssrLoadModule('/src/components/ReviewPhoto.jsx');
  const review = {
    media: ['empty', 'first', 'second'].map(media_path => ({ media_path })),
    faces: [{ face_id: 'b', source_image: 'second' }, { face_id: 'a', source_image: 'first' }],
  };
  assert.equal(reviewPhotoPath(review, null), 'first');
  assert.equal(reviewPhotoPath(review, 'removed'), 'first');
  assert.equal(reviewPhotoPath(review, 'b'), 'second');
});
