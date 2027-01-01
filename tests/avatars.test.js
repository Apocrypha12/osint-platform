const test = require('node:test');
const assert = require('node:assert');
const fs = require('fs');
const os = require('os');
const path = require('path');
const { avatarFile } = require('../electron/avatars');

const folder = fs.mkdtempSync(path.join(os.tmpdir(), 'avatars-'));
const fetch = async () => new Response('picture', { headers: { 'content-type': 'image/jpeg' } });
const get = (url) => avatarFile({ targetId: 1, url, folder, fetch });

test('accepts photos from each platform and nowhere else', async () => {
  for (const host of ['scontent.cdninstagram.com', 'p16-sign.tiktokcdn-us.com', 'p16.tiktokcdn.com', 'cf-st.sc-cdn.net', 'pbs.twimg.com']) {
    assert.ok(await get(`https://${host}/a.jpg`), host);
  }
  for (const url of ['https://evil.test/a.jpg', 'https://tiktokcdn.com.evil.test/a.jpg', 'http://pbs.twimg.com/a.jpg', null]) {
    assert.strictEqual(await get(url), null);
  }
});
