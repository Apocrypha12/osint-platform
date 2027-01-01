const test = require('node:test');
const assert = require('node:assert');
const { signedInProfile, waitForPage } = require('../electron/signed_in');

const instagram = (user) => ({ getJson: async () => ({ data: { user } }) });

test('keeps only the profile details', async () => {
  const user = await signedInProfile(instagram({ id: '1', profile_pic_url: 'p', edge_follow: { count: 3 }, extra: 1 }), 'a');
  assert.deepStrictEqual(user.edge_follow, { count: 3 });
  assert.strictEqual(user.profile_pic_url, 'p');
  assert.ok(!('extra' in user));
});

test('says so when the account cannot see the profile', async () => {
  await assert.rejects(signedInProfile(instagram(null), 'a'), /cannot see/);
});

test('waits for the Instagram view', async () => {
  let calls = 0;
  await waitForPage(() => (calls += 1) > 2, { wait: 1 });
  assert.strictEqual(calls, 3);
});
