const test = require('node:test');
const assert = require('node:assert');
const { parseAccount } = require('../src/components/parseAccount');

test('reads names and profile links', () => {
  const cases = {
    ' @khaby.lame ': ['instagram', 'khaby.lame'],
    'https://www.tiktok.com/@khaby.lame?lang=en': ['tiktok', 'khaby.lame'],
    'tiktok.com/@nasa/video/123': ['tiktok', 'nasa'],
    'https://www.snapchat.com/add/nasa': ['snapchat', 'nasa'],
    'https://twitter.com/NASA': ['x', 'NASA'],
    'https://www.instagram.com/nasa/': ['instagram', 'nasa'],
  };
  for (const [text, [platform, username]] of Object.entries(cases)) {
    assert.deepStrictEqual(parseAccount(text, 'instagram'), { platform, username }, text);
  }
});

test('refuses links that are not profiles', () => {
  for (const text of ['https://vm.tiktok.com/ZM123/', 'https://www.instagram.com/p/abc/', 'https://evil-tiktok.com/@a', 'two words', '']) {
    assert.throws(() => parseAccount(text, 'tiktok'), /profile link|profile page/, text);
  }
});
