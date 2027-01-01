const test = require('node:test');
const assert = require('node:assert');
const { searchUsername } = require('../electron/username_search');

const sites = {
  Real: { url: 'https://real.test/{}', errorType: 'status_code' },
  Anything: { url: 'https://anything.test/{}', errorType: 'status_code' },
  Says: { url: 'https://says.test/{}', errorType: 'message', errorMsg: 'no such user' },
  Blocked: { url: 'https://blocked.test/{}', errorType: 'status_code' },
  Adult: { url: 'https://adult.test/{}', errorType: 'status_code', isNSFW: true },
};

const request = async (url) => {
  const { hostname, pathname } = new URL(url);
  const known = pathname === '/someone';
  const status = { 'real.test': known ? 200 : 404, 'anything.test': 200, 'says.test': 200, 'blocked.test': 403 }[hostname];
  return { status, text: async () => (known ? 'profile' : 'no such user') };
};

test('keeps only finds that a made-up name does not also get', async () => {
  const result = await searchUsername('someone', { sites, request });
  assert.deepStrictEqual(result.found.map((f) => f.site), ['Real', 'Says']);
  assert.strictEqual(result.checked, 4);
  assert.strictEqual(result.unanswered, 1);
});

test('refuses text that is not a username', async () => {
  await assert.rejects(searchUsername('a/../b', { sites, request }), /username/);
});

test('finishes when a site never answers, and can be stopped', async () => {
  const hang = () => new Promise(() => {});
  const result = await searchUsername('someone', { sites, request: hang, limit: 20 });
  assert.strictEqual(result.unanswered, 4);
  const stopped = await searchUsername('someone', { sites, request, isStopped: () => true });
  assert.strictEqual(stopped.checked, 0);
});
