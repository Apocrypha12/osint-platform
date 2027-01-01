const test = require('node:test');
const assert = require('node:assert');
const { getCommentsFromHiker } = require('../electron/comments');

const reply = (status, body) => async () => ({ ok: status === 200, status, json: async () => body });

test('maps a page of comments', async () => {
  const body = {
    response: { comments: [{ pk: '9', text: 'hi', like_count: 2, created_at_utc: 1700000000, user: { username: 'u' } }] },
    next_page_id: 'n',
  };
  let asked;
  const request = (url, options) => ((asked = { url, options }), reply(200, body)());
  const page = await getCommentsFromHiker('DhQLg-_FQMg', 'c1', 'k', request);
  assert.deepStrictEqual(page.comments[0], { id: '9', username: 'u', text: 'hi', likes: 2, replies: 0, time: 1700000000000 });
  assert.strictEqual(page.next, 'n');
  assert.match(asked.url, /id=\d+&page_id=c1$/);
  assert.strictEqual(asked.options.headers['x-access-key'], 'k');
});

test('explains a refusal', async () => {
  await assert.rejects(getCommentsFromHiker('DhQLg-_FQMg', null, 'k', reply(402, {})), /no balance/);
});

test('does not pass off an unexpected reply as no comments', async () => {
  await assert.rejects(getCommentsFromHiker('DhQLg-_FQMg', null, 'k', reply(200, { response: { items: [] } })), /items/);
});
