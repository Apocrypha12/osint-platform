const test = require('node:test');
const assert = require('node:assert');
const { ownPosts } = require('../electron/threads_data');

test('finds only the person\'s own posts, at any depth', () => {
  const post = (code, username) => ({ post: { code, user: { username } } });
  const data = { data: { edges: [{ node: { thread_items: [post('a', 'Ann'), post('b', 'bob')] } }, { node: { thread_items: null } }, null] } };
  assert.deepStrictEqual(ownPosts(data, 'ann').map((p) => p.code), ['a']);
  assert.deepStrictEqual(ownPosts(null, 'ann'), []);
});
