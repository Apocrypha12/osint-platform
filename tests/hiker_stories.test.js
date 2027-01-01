const test = require('node:test');
const assert = require('node:assert');
const { getStories, getHighlights, getHighlight } = require('../electron/hiker_stories');

const reply = (body) => async () => ({ ok: true, status: 200, json: async () => body });
const photo = 'https://x.cdninstagram.com/a.jpg';
const item = { pk: '5', taken_at: 1700000000, image_versions2: { candidates: [{ width: 10, url: photo }] } };

test('reads current stories', async () => {
  const items = await getStories('1', 'k', reply({ reel: { items: [item] } }));
  assert.deepStrictEqual(items, [{ pk: '5', video: false, url: photo, image: photo, date: '2023-11-14' }]);
  assert.deepStrictEqual(await getStories('1', 'k', reply({ reel: null })), []);
});

test('lists highlights and drops addresses outside Instagram', async () => {
  const tray = [{ id: 'highlight:9', title: 'T', cover_media: { cropped_image_version: { url: 'https://evil.test/x' } } }];
  const { highlights } = await getHighlights('1', 'k', null, reply({ response: { tray } }));
  assert.deepStrictEqual(highlights, [{ id: '9', title: 'T', cover: null, count: null }]);
});

test('opens one highlight and refuses an unknown reply', async () => {
  const body = { response: { reels: { 'highlight:9': { items: [item] } } } };
  assert.strictEqual((await getHighlight('9', 'k', reply(body))).length, 1);
  await assert.rejects(getHighlight('9', 'k', reply({ response: { odd: 1 } })), /odd/);
});
