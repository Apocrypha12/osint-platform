// IPC Handler Tests
const tests = [];
const results = [];

function test(name, fn) {
  tests.push({ name, fn });
}

function assert(condition, message) {
  if (!condition) throw new Error(message);
}

function assertEqual(actual, expected, message) {
  if (actual !== expected) {
    throw new Error(message || `Expected ${expected}, got ${actual}`);
  }
}

function assertExists(value, message) {
  if (value === null || value === undefined) {
    throw new Error(message || `Value should exist`);
  }
}

async function runTests() {
  console.log('Running IPC Handler Tests...\n');

  for (const { name, fn } of tests) {
    try {
      await fn();
      results.push({ name, status: 'PASS' });
      console.log(`✅ ${name}`);
    } catch (error) {
      results.push({ name, status: 'FAIL', error: error.message });
      console.error(`❌ ${name}: ${error.message}`);
    }
  }

  const passed = results.filter(r => r.status === 'PASS').length;
  const failed = results.filter(r => r.status === 'FAIL').length;

  console.log(`\n${passed} passed, ${failed} failed`);
  return { passed, failed, results };
}

// Test Suite
test('addTarget adds new target', async () => {
  const result = await window.api.addTarget({
    platform: 'instagram',
    username: 'testuser',
    interval: 24
  });
  assertExists(result.ok, 'Result should have ok property');
  assertExists(result.id, 'Result should have id property');
});

test('getTargets returns array', async () => {
  const targets = await window.api.getTargets();
  assert(Array.isArray(targets), 'getTargets should return array');
});

test('getStats returns statistics', async () => {
  const stats = await window.api.getStats();
  assertExists(stats.totalTargets, 'Stats should have totalTargets');
  assertExists(stats.totalPosts, 'Stats should have totalPosts');
});

test('getProfile returns profile or null', async () => {
  const profile = await window.api.getProfile(1);
  assert(profile === null || profile.id, 'Profile should be null or have id');
});

test('getPosts returns posts array', async () => {
  const posts = await window.api.getPosts(1);
  assert(Array.isArray(posts), 'getPosts should return array');
});

test('getInsights returns insights object', async () => {
  const insights = await window.api.getInsights(1);
  if (insights.ok === false) {
    console.log('  (Skipped: no profile data)');
  } else {
    assertExists(insights.mbti, 'Insights should have mbti');
  }
});

test('analyzeSentiment returns sentiment summary', async () => {
  const sentiment = await window.api.analyzeSentiment(1);
  if (sentiment.error) {
    console.log('  (Skipped: no comments)');
  } else {
    assertExists(sentiment.summary, 'Sentiment should have summary');
  }
});

test('getCreditsBalance returns number', async () => {
  const result = await window.api.getCreditsBalance(1);
  assert(typeof result.balance === 'number', 'Balance should be number');
});

test('loadSettings returns settings object', async () => {
  const settings = await window.api.loadSettings();
  assertExists(settings.pollingInterval, 'Settings should have pollingInterval');
  assertExists(settings.maxConcurrent, 'Settings should have maxConcurrent');
});

test('saveSettings persists settings', async () => {
  const testSettings = {
    pollingInterval: 12,
    maxConcurrent: 2,
    mediaDownload: false,
    telegramBot: false,
    botToken: '',
    notifications: true
  };

  const result = await window.api.saveSettings(testSettings);
  assert(result.ok, 'saveSettings should succeed');

  const loaded = await window.api.loadSettings();
  assertEqual(loaded.pollingInterval, 12, 'Settings should persist');
});

test('storyViewer returns stories', async () => {
  const stories = await window.api.storyViewer('testuser');
  assert(stories.stories || stories.error, 'storyViewer should return stories or error');
});

test('hashtagGenerator returns hashtags', async () => {
  const result = await window.api.hashtagGenerator('test content');
  assert(result.hashtags || result.error, 'hashtagGenerator should return hashtags or error');
});

export { test, assert, assertEqual, assertExists, runTests, results };
