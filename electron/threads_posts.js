// Scrolls a Threads profile in a hidden signed-out window, the way a visitor would, and keeps
// the posts that load. Threads soon covers the page with a login box, and the reading ends there.
const { BrowserWindow } = require('electron');
const fs = require('fs');
const path = require('path');
const { ownPosts } = require('./threads_data');

const STEP_MS = 300;
const MAX_STEPS = 80;
const QUIET_STEPS = 20;
const wait = (ms) => new Promise((resolve) => setTimeout(resolve, ms));

async function readTab(win, username, tab, found, isStopped) {
  const keep = (data) => ownPosts(data, username).forEach((post) => found.set(post.pk, post));
  const { debugger: network } = win.webContents;
  // executeJavaScript would wait for the whole page to load first.
  const run = async (expression) =>
    (await network.sendCommand('Runtime.evaluate', { expression, returnByValue: true })).result.value;
  // Each batch is read on its way to the page; afterwards the browser has often let go of it.
  const onMessage = async (_event, method, { requestId }) => {
    if (method !== 'Fetch.requestPaused') return;
    try {
      const { body, base64Encoded } = await network.sendCommand('Fetch.getResponseBody', { requestId });
      const text = base64Encoded ? Buffer.from(body, 'base64').toString() : body;
      text.split('\n').filter((line) => line.includes('"thread_items"')).forEach((line) => keep(JSON.parse(line)));
    } catch (err) {
      console.error('A batch of Threads posts could not be read:', err.message);
    }
    network.sendCommand('Fetch.continueRequest', { requestId }).catch(() => {});
  };
  network.on('message', onMessage);
  try {
    // The login box can come before the page has fully loaded, so the scrolling starts as soon as it is readable.
    const readable = new Promise((resolve) => win.webContents.once('dom-ready', resolve));
    await Promise.race([readable, win.loadURL(`https://www.threads.com/@${encodeURIComponent(username)}${tab}`)]);
    const blocks = await run(
      `[...document.querySelectorAll('script[type="application/json"]')].map((s) => s.textContent).filter((t) => t.includes('"thread_items"'))`
    );
    blocks.forEach((block) => keep(JSON.parse(block)));
    let quiet = 0;
    for (let step = 0; step < MAX_STEPS && quiet < QUIET_STEPS && !isStopped(); step += 1) {
      const before = found.size;
      const loginBox = await run(
        `(() => { if (document.querySelector('[role="dialog"]')) return true; window.scrollTo(0, document.body.scrollHeight); return false; })()`
      );
      await wait(loginBox ? 2500 : STEP_MS); // a batch may still be on its way
      if (loginBox) break;
      quiet = found.size > before ? 0 : quiet + 1;
    }
  } finally {
    network.off('message', onMessage);
  }
}

// Saves what it found for the Threads adapter to add to its own list. Returns the number of posts.
async function scrollThreads(username, folder, isStopped = () => false) {
  const found = new Map();
  const win = new BrowserWindow({
    show: false,
    width: 1200,
    height: 1400,
    webPreferences: { offscreen: true, partition: `threads-${Date.now()}` },
  });
  try {
    win.webContents.setAudioMuted(true);
    win.webContents.setWindowOpenHandler(() => ({ action: 'deny' }));
    win.webContents.setUserAgent(win.webContents.getUserAgent().replace(/ (?!Mozilla|AppleWebKit|Chrome|Safari)[\w-]+\/[\d.]+/g, ''));
    await win.loadURL('about:blank'); // the debugger never answers a window without a page
    win.webContents.debugger.attach();
    await win.webContents.debugger.sendCommand('Fetch.enable', { patterns: [{ urlPattern: '*graphql*', requestStage: 'Response' }] });
    for (const tab of ['', '/media']) if (!isStopped()) await readTab(win, username, tab, found, isStopped);
  } finally {
    win.destroy();
    if (found.size) {
      fs.mkdirSync(folder, { recursive: true });
      fs.writeFileSync(path.join(folder, `threads_${username.toLowerCase()}.json`), JSON.stringify([...found.values()]));
    }
  }
  return found.size;
}

module.exports = { scrollThreads };
