const { app, BrowserWindow, ipcMain, net, Notification, protocol, safeStorage, session, shell, webContents } = require('electron');
const { spawn, execFile } = require('child_process');
const fs = require('fs');
const path = require('path');
require('dotenv').config({ path: path.join(__dirname, '..', '.env') });
const { pathToFileURL } = require('url');
const sqlite3 = require('sqlite3');
const { collectComments, getComments, getCommentsFromEmbed, getCommentsFromHiker } = require('./comments');
const { createInstagram, keepLogin } = require('./instagram');
const { checkFollows } = require('./follows');
const { createSettings, sendTelegram } = require('./settings');
const { createDownloads, deliver } = require('./mdm');
const { callPy } = require('./py_bridge');
const { storyFiles } = require('./stories');
const hiker = require('./hiker_stories');
const { searchUsername } = require('./username_search');
const { avatarFile } = require('./avatars');
const { signedInProfile, waitForPage } = require('./signed_in');
const { scrollThreads } = require('./threads_posts');
const { registerFeatureHandlers } = require('./ipc/features');

const ROOT = path.join(__dirname, '..');
const DB_PATH = process.env.OSINT_DB || path.join(ROOT, 'osint.db');
const SCHEDULER_PATH = path.join(ROOT, 'run_scheduler.exe');

let db;
let schedulerProcess = null;
let settings;
let postsTargetId = null;

protocol.registerSchemesAsPrivileged([{ scheme: 'media', privileges: { standard: true, secure: true, stream: true } }]);

// Stripe deep-link protocol
const PROTOCOL = 'venice';
if (process.defaultApp) {
  if (process.argv.length >= 2) {
    app.setAsDefaultProtocolClient(PROTOCOL, process.execPath, [path.resolve(process.argv[1])]);
  }
} else {
  app.setAsDefaultProtocolClient(PROTOCOL);
}

let mainWindow = null;

function handleDeepLink(url) {
  try {
    const u = new URL(url);
    const route = u.hostname || u.pathname.replace(/^\/+/, '');
    const params = Object.fromEntries(u.searchParams.entries());
    if (mainWindow && !mainWindow.isDestroyed()) {
      mainWindow.webContents.send('deeplink', { route, params });
    }
  } catch (e) {
    console.error('[deeplink] invalid url:', url, e.message);
  }
}

// Single-instance lock
const gotLock = app.requestSingleInstanceLock();
if (!gotLock) {
  app.quit();
} else {
  app.on('second-instance', (_event, argv) => {
    const url = argv.find(a => a.startsWith(PROTOCOL + '://'));
    if (url) handleDeepLink(url);
    if (mainWindow) {
      if (mainWindow.isMinimized()) mainWindow.restore();
      mainWindow.focus();
    }
  });
}

const run = (sql, params = []) =>
  new Promise((resolve, reject) => {
    db.run(sql, params, function (err) {
      if (err) reject(err);
      else resolve(this);
    });
  });

const get = (sql, params = []) =>
  new Promise((resolve, reject) => {
    db.get(sql, params, (err, row) => (err ? reject(err) : resolve(row)));
  });

const all = (sql, params = []) =>
  new Promise((resolve, reject) => {
    db.all(sql, params, (err, rows) => (err ? reject(err) : resolve(rows)));
  });

const exec = (sql) =>
  new Promise((resolve, reject) => {
    db.exec(sql, (err) => (err ? reject(err) : resolve()));
  });

async function initDb() {
  await new Promise((resolve, reject) => {
    db = new sqlite3.Database(DB_PATH, (err) => (err ? reject(err) : resolve()));
  });
  db.configure('busyTimeout', 5000);
  await exec('PRAGMA foreign_keys = ON');
  await exec(fs.readFileSync(path.join(ROOT, 'schema.sql'), 'utf8'));
  const columns = await all('PRAGMA table_info(follow_events)');
  if (!columns.some((c) => c.name === 'direction')) {
    await exec("ALTER TABLE follow_events ADD COLUMN direction TEXT NOT NULL DEFAULT 'followers'");
  }
  const targetColumns = await all('PRAGMA table_info(targets)');
  if (!targetColumns.some((c) => c.name === 'provider_override')) {
    await exec('ALTER TABLE targets ADD COLUMN provider_override TEXT');
  }
  console.log('DB open:', DB_PATH);
}

const HOUR = 3600 * 1000;
let autoPausedUntil = 0;

function setSchedulerProcess(child) {
  schedulerProcess = child;
  if (mainWindow && !mainWindow.isDestroyed()) mainWindow.webContents.send('scheduler-running', Boolean(child));
}

// Checks the targets that are due. Offline checks would fail and push every target back by days.
async function pollIfDue() {
  if (!settings.get().autoPolling || schedulerProcess || Date.now() < autoPausedUntil || !net.isOnline()) return;
  const now = new Date().toISOString().replace('Z', '+00:00');
  if (!(await get('SELECT 1 FROM target_schedule WHERE next_due_at <= ? LIMIT 1', [now]))) return;
  const { ok } = await withAlerts(() => runScheduler(['--once']));
  // A target that could not even be rescheduled would otherwise be tried again every minute.
  if (!ok) autoPausedUntil = Math.max(autoPausedUntil, Date.now() + HOUR / 6);
}

function stopScheduler() {
  if (!schedulerProcess) return;
  // Without a break, automatic polling would start the stopped check again a minute later.
  autoPausedUntil = Date.now() + HOUR;
  schedulerProcess.stopped = true;
  if (!schedulerProcess.pid) return; // still scrolling Threads
  // The PyInstaller exe runs the real work in a child process, so kill the whole tree.
  execFile('taskkill', ['/PID', String(schedulerProcess.pid), '/T', '/F'], () => {});
}

// Scrolling finds more Threads posts than the checker can read by itself, which still works without it.
async function scrollThreadsFor(args, job) {
  const targets = args[0] === '--recent-posts'
    ? await all("SELECT username FROM targets WHERE platform = 'threads' ORDER BY id")
    : ['--posts', '--check'].includes(args[0])
      ? await all("SELECT username FROM targets WHERE platform = 'threads' AND id = ?", [args[1]])
      : [];
  for (const { username } of targets) {
    if (job.stopped) return;
    try {
      await scrollThreads(username, path.join(ROOT, 'sessions'), () => job.stopped);
    } catch (err) {
      console.error(`Scrolling Threads for ${username} failed:`, err.message);
    }
  }
}

async function runScheduler(args) {
  if (schedulerProcess) {
    return { ok: false, output: 'Another check is already running. Wait for it to finish or stop it.' };
  }
  const job = { stopped: false };
  setSchedulerProcess(job);
  try {
    await scrollThreadsFor(args, job);
  } catch (err) {
    console.error('Reading the Threads targets failed:', err.message);
  }
  if (job.stopped) {
    setSchedulerProcess(null);
    return { ok: false, output: 'Stopped.' };
  }
  return new Promise((resolve) => {
    let output = '';
    const media = settings.get().mediaDownload ? [] : ['--no-media'];
    const child = spawn(SCHEDULER_PATH, [...args, ...media, '--db', DB_PATH], {
      cwd: ROOT,
      windowsHide: true,
      env: { ...process.env, PYTHONIOENCODING: 'utf-8' },
    });
    setSchedulerProcess(child);
    const collect = (chunk) => {
      output = (output + chunk).slice(-20000);
      process.stdout.write(chunk);
    };
    child.stdout.on('data', collect);
    child.stderr.on('data', collect);
    child.on('error', (err) => {
      setSchedulerProcess(null);
      resolve({ ok: false, output: err.message });
    });
    child.on('close', (code) => {
      setSchedulerProcess(null);
      resolve({ ok: code === 0, output: output.trim() });
    });
  });
}

// New targets are checked one after another, each once nothing else is running.
let checks = Promise.resolve();

function checkTarget(targetId) {
  const check = checks.then(async () => {
    while (schedulerProcess) await new Promise((resolve) => setTimeout(resolve, 1000));
    return runScheduler(['--check', String(targetId)]);
  });
  checks = check.catch(() => {});
  return check;
}

async function fetchPosts(targetId) {
  if (schedulerProcess) return runScheduler([]);
  postsTargetId = targetId;
  try {
    return await runScheduler(['--posts', String(targetId)]);
  } finally {
    postsTargetId = null;
  }
}

const findInstagramPage = () =>
  webContents
    .getAllWebContents()
    .find((c) => c.getType() === 'webview' && c.getURL().startsWith('https://www.instagram.com/'));

const instagram = () => createInstagram(session.fromPartition('persist:instagram'), findInstagramPage);

const downloadsDir = () => path.join(app.getPath('downloads'), 'OSINT Platform');

async function download(findFiles) {
  try {
    const { owner, files } = await findFiles();
    const output = await deliver({ files, folder: path.join(downloadsDir(), owner), getFile: instagram().getFile });
    return { ok: true, output };
  } catch (err) {
    return { ok: false, output: `Download failed: ${err.message}` };
  }
}

function downloadPost(shortcode) {
  if (!/^[\w-]+$/.test(shortcode)) return { ok: false, output: 'Not a valid post.' };
  return download(() => callPy('download_post', 'post_files', { shortcode }));
}

const downloads = createDownloads({ folder: downloadsDir });

const downloadOpenStory = (url) => download(() => storyFiles(instagram(), url));

// Comment sentiment works on the comments of saved posts.
async function saveComments(shortcode, comments) {
  const post = await get("SELECT target_id FROM posts WHERE platform = 'instagram' AND post_id = ?", [shortcode]);
  if (!post) return 0;
  let added = 0;
  for (const c of comments) {
    const { changes } = await run(
      `INSERT OR IGNORE INTO comments
       (target_id, platform, post_id, comment_id, author_username, text, like_count, created_at)
       VALUES (?, 'instagram', ?, ?, ?, ?, ?, ?)`,
      [post.target_id, shortcode, c.id, c.username, c.text, c.likes, new Date(c.time).toISOString()]
    );
    added += changes;
  }
  return added;
}

// Only one job at a time reads from Instagram with the user's login.
let instagramJob = null;

async function runInstagramJob(sender, channel, work) {
  if (instagramJob) return { ok: false, output: 'Another Instagram job is running. Wait for it to finish or stop it.' };
  const job = { stopped: false };
  instagramJob = job;
  try {
    const output = await work({
      isStopped: () => job.stopped || sender.isDestroyed(),
      onProgress: (now) => {
        if (!sender.isDestroyed()) sender.send(channel, now);
      },
    });
    return { ok: true, output };
  } catch (err) {
    return { ok: false, output: err.message, loginNeeded: Boolean(err.loginNeeded) };
  } finally {
    instagramJob = null;
  }
}

function collectTargetComments(sender, targetId) {
  return runInstagramJob(sender, 'comments-progress', async ({ isStopped, onProgress }) => {
    const posts = await all(
      `SELECT post_id FROM posts
       WHERE target_id = ? AND platform = 'instagram' AND COALESCE(comment_count, 1) != 0
       ORDER BY taken_at DESC`,
      [targetId]
    );
    if (!posts.length) throw new Error('This account has no saved posts with comments. Get its posts first.');
    let savedSoFar = 0;
    try {
      await waitForPage(findInstagramPage);
      const { saved, done } = await collectComments({
        instagram: instagram(),
        shortcodes: posts.map((p) => p.post_id),
        save: saveComments,
        isStopped,
        onProgress: (now) => {
          savedSoFar = now.saved;
          onProgress(now);
        },
      });
      return `${isStopped() ? 'Stopped' : 'Done'}: ${saved} new comment(s) from ${done} post(s).`;
    } catch (err) {
      if (savedSoFar) err.message += ` ${savedSoFar} new comment(s) were saved.`;
      throw err;
    }
  });
}

function checkTargetFollows(sender, targetId) {
  return withAlerts(() =>
    runInstagramJob(sender, 'follows-progress', async ({ isStopped, onProgress }) => {
      const targets = await all(
        "SELECT id, platform, username, user_id FROM targets WHERE platform = 'instagram' AND (? IS NULL OR id = ?) ORDER BY id",
        [targetId, targetId]
      );
      if (!targets.length) throw new Error('Follows can only be checked for Instagram accounts.');
      const lines = await checkFollows({ instagram: instagram(), db: { run, get, all, exec }, targets, isStopped, onProgress });
      return lines.join('\n');
    })
  );
}

// Tries without a login first. The signed-in account is used only when that finds nothing.
async function reprobe(sender, targetId) {
  const anonymous = await callPy('scripts.reprobe_restricted', 'run_one', { target_id: targetId });
  // A pinned target goes through its provider only, never your account.
  if (anonymous.ok || anonymous.pinned) return anonymous;
  const result = await runInstagramJob(sender, 'reprobe-progress', async () => {
    const { username } = await get("SELECT username FROM targets WHERE id = ? AND platform = 'instagram'", [targetId]);
    await waitForPage(findInstagramPage);
    const user = await signedInProfile(instagram(), username);
    await callPy('scripts.reprobe_restricted', 'save_signed_in', { target_id: targetId, user });
  });
  return { ok: result.ok, message: result.output, loginNeeded: result.loginNeeded };
}

const followSentence = (e) => {
  const [who, whom] = e.direction === 'following' ? [e.target, e.username] : [e.username, e.target];
  return `${who} ${e.event === 'follow' ? 'followed' : 'unfollowed'} ${whom}`;
};

// Tells the user about follow changes and new posts that the work found.
async function withAlerts(work) {
  const last = () =>
    get('SELECT (SELECT COALESCE(MAX(id), 0) FROM follow_events) AS follow, (SELECT COALESCE(MAX(id), 0) FROM post_events) AS post');
  const before = await last();
  const result = await work();
  try {
    const follows = await all(
      'SELECT e.*, t.username AS target FROM follow_events e JOIN targets t ON t.id = e.target_id WHERE e.id > ? ORDER BY e.id',
      [before.follow]
    );
    const posts = await all(
      'SELECT e.url, t.username AS target FROM post_events e JOIN targets t ON t.id = e.target_id WHERE e.id > ? ORDER BY e.id',
      [before.post]
    );
    const lines = [...follows.map(followSentence), ...posts.map((p) => `New post by ${p.target}: ${p.url}`)];
    if (!lines.length) return result;
    const { notifications, telegramBot, telegramChatId } = settings.get();
    const more = lines.length > 20 ? [`and ${lines.length - 20} more`] : [];
    if (notifications) new Notification({ title: `${lines.length} change(s) found`, body: lines.slice(0, 4).join('\n') }).show();
    if (telegramBot) await sendTelegram(settings.token(), telegramChatId, [...lines.slice(0, 20), ...more].join('\n'));
  } catch (err) {
    console.error('Alert failed:', err.message);
  }
  return result;
}

// The same page can be asked for twice at once; it is read, and paid for, only once.
const loading = new Map();

function loadComments(shortcode, cursor) {
  const key = `${shortcode} ${cursor || ''}`;
  if (!loading.has(key)) loading.set(key, readComments(shortcode, cursor).finally(() => loading.delete(key)));
  return loading.get(key);
}

async function readComments(shortcode, cursor) {
  try {
    await waitForPage(findInstagramPage);
    const page = await getComments(instagram(), shortcode, cursor);
    await saveComments(shortcode, page.comments).catch((err) => console.error('Saving comments failed:', err));
    console.log(`Comments for ${shortcode}: ${page.comments.length}`);
    return { ok: true, ...page };
  } catch (err) {
    console.error(`Comments for ${shortcode} failed: ${err.message}`);
    if (err.loginNeeded && process.env.HIKERAPI_KEY) {
      try {
        const page = await getCommentsFromHiker(shortcode, cursor, process.env.HIKERAPI_KEY);
        await saveComments(shortcode, page.comments).catch((e) => console.error('Saving comments failed:', e));
        console.log(`Comments for ${shortcode} from HikerAPI: ${page.comments.length}`);
        return { ok: true, ...page };
      } catch (hikerErr) {
        console.error(`Comments for ${shortcode} from HikerAPI failed: ${hikerErr.message}`);
        return { ok: false, error: hikerErr.message };
      }
    }
    if (err.loginNeeded && !cursor) {
      // Fall back to embed endpoint (public, limited comments)
      try {
        const page = await getCommentsFromEmbed(shortcode);
        // An empty public page says nothing about whether the post has comments.
        if (!page.comments.length) return { ok: false, error: err.message, loginNeeded: true };
        return { ok: true, ...page, limited: true, loginNeeded: true };
      } catch (embedErr) {
        return { ok: false, error: `No login & embed failed: ${embedErr.message}`, loginNeeded: true };
      }
    }
    return { ok: false, error: err.message, loginNeeded: Boolean(err.loginNeeded) };
  }
}

function openDownloads() {
  fs.mkdirSync(downloadsDir(), { recursive: true });
  return shell.openPath(downloadsDir());
}

// media://avatar/<target id> -> the latest profile photo, cached in media/avatars
async function serveAvatar(targetId) {
  const row = await get(
    'SELECT avatar_url FROM profile_snapshots WHERE target_id = ? ORDER BY captured_at DESC, id DESC LIMIT 1',
    [targetId]
  );
  const file = await avatarFile({
    targetId,
    url: row?.avatar_url,
    folder: path.join(ROOT, 'media', 'avatars'),
    fetch: (url, options) => net.fetch(url, options),
  }).catch((err) => {
    console.error('Profile photo failed:', err.message);
    return null;
  });
  return file ? net.fetch(pathToFileURL(file).toString()) : new Response(null, { status: 404 });
}

// Media found through HikerAPI. The page only gets a short key, never an address to fetch.
const remoteMedia = [];
const remoteSets = [];
const mediaKey = (url) => (url ? `media://remote/${remoteMedia.push(url) - 1}` : null);

async function serveRemote(request, index) {
  const url = remoteMedia[index];
  if (!url) return new Response(null, { status: 404 });
  const range = request.headers.get('range');
  const reply = await net.fetch(url, { headers: range ? { range } : {} });
  // Only these are passed on; Instagram's cross-origin header would stop the page from showing it.
  const headers = {};
  for (const name of ['content-type', 'content-length', 'content-range', 'accept-ranges']) {
    if (reply.headers.get(name)) headers[name] = reply.headers.get(name);
  }
  return new Response(reply.body, { status: reply.status, headers });
}

// Runs one HikerAPI request for a saved Instagram target.
async function askHiker(targetId, work) {
  try {
    const target = await get(
      `SELECT username, COALESCE(NULLIF(user_id, ''), (SELECT user_id FROM profile_snapshots s
         WHERE s.target_id = targets.id ORDER BY s.id DESC LIMIT 1)) AS user_id
       FROM targets WHERE id = ? AND platform = 'instagram'`,
      [targetId]
    );
    if (!target?.user_id) throw new Error('This account has no saved id yet. Check it first.');
    return { ok: true, ...(await work(target, process.env.HIKERAPI_KEY)) };
  } catch (err) {
    console.error(`HikerAPI stories failed: ${err.message}`);
    return { ok: false, error: err.message };
  }
}

// Remembers the files so they can be downloaded without asking HikerAPI again.
function showItems(target, prefix, items) {
  console.log(`HikerAPI ${prefix}: ${items.length} item(s)`);
  const files = items.map((i) => ({ url: i.url, name: `${i.date}_${prefix}_${i.pk}.${i.video ? 'mp4' : 'jpg'}` }));
  return {
    set: remoteSets.push({ owner: target.username, files }) - 1,
    items: items.map((i) => ({ src: mediaKey(i.url), thumb: mediaKey(i.image), video: i.video, date: i.date })),
  };
}

function registerHikerHandlers() {
  ipcMain.handle('hiker-stories', (_event, targetId) =>
    askHiker(targetId, async (t, key) => showItems(t, 'story', await hiker.getStories(t.user_id, key))));
  ipcMain.handle('hiker-highlights', (_event, targetId, cursor) =>
    askHiker(targetId, async (t, key) => {
      const page = await hiker.getHighlights(t.user_id, key, cursor);
      return { next: page.next, highlights: page.highlights.map((h) => ({ ...h, cover: mediaKey(h.cover) })) };
    }));
  ipcMain.handle('hiker-highlight', (_event, targetId, id) =>
    askHiker(targetId, async (t, key) => {
      if (!/^\d+$/.test(id)) throw new Error('Not a valid highlight');
      return showItems(t, `highlight_${id}`, await hiker.getHighlight(id, key));
    }));
  ipcMain.handle('hiker-download', async (_event, set) => {
    const found = remoteSets[set];
    if (!found || !/^[\w.]+$/.test(found.owner) || /^\.+$/.test(found.owner)) {
      return { ok: false, error: 'Open the stories again first.' };
    }
    const result = await download(async () => found);
    return { ok: result.ok, output: result.output, error: result.output };
  });
}

// Only links that a search saved can be opened in the browser.
const foundLinks = new Set();
let stopSearch = null;

async function savedFindings(username) {
  const findings = await callPy('scripts.username_findings', 'saved', { username });
  findings.accounts.forEach((a) => /^https?:/.test(a.url) && foundLinks.add(a.url));
  return findings;
}

// Two searches at once: a quick one over hundreds of sites, and Maigret's slower one that reads each page.
async function searchOtherSites(sender, username, displayName) {
  let stopped = false;
  const stop = new Promise((resolve) => {
    stopSearch = () => {
      stopped = true;
      resolve();
    };
  });
  const problems = [];
  const tell = (now) => !sender.isDestroyed() && sender.send('username-progress', { username, ...now });
  const quick = (async () => {
    const result = await searchUsername(username, {
      isStopped: () => stopped || sender.isDestroyed(),
      onProgress: ({ done, total, found }) => tell({ done, total, found: found.length }),
    });
    await callPy('scripts.username_findings', 'save_list', {
      username, display_name: displayName, found: result.found, complete: !stopped && result.checked === result.total,
    });
  })().catch((err) => problems.push(err.message));
  const slow = callPy('scripts.username_dossier', 'find_handle', { username, display_name: displayName })
    .catch((err) => problems.push(err.message));
  await Promise.race([Promise.all([quick, slow]), stop.then(() => quick)]);
  if (!stopped) {
    await callPy('scripts.same_person', 'compare', { username }).catch((err) => problems.push(err.message));
  }
  return { ...(await savedFindings(username)), problems };
}

const PROFILE_PAGES = {
  instagram: 'https://www.instagram.com/',
  tiktok: 'https://www.tiktok.com/@',
  snapchat: 'https://www.snapchat.com/@',
  x: 'https://x.com/',
  threads: 'https://www.threads.net/@',
  facebook: 'https://www.facebook.com/',
};

function registerUsernameHandlers() {
  ipcMain.handle('username-stop', () => stopSearch?.());
  ipcMain.handle('username-findings', (_event, username) => savedFindings(username));
  ipcMain.handle('username-search', (event, username, displayName) =>
    searchOtherSites(event.sender, username, displayName || ''));
  ipcMain.handle('username-open', (_event, url) => foundLinks.has(url) && shell.openExternal(url));
  ipcMain.handle('open-target', async (_event, targetId) => {
    const target = await get('SELECT platform, username FROM targets WHERE id = ?', [targetId]);
    const page = PROFILE_PAGES[target?.platform];
    if (page) await shell.openExternal(page + encodeURIComponent(target.username));
  });
  ipcMain.handle('open-saved-post', async (_event, postId) => {
    const post = await get('SELECT url FROM posts WHERE id = ?', [postId]);
    if (post?.url?.startsWith('https://')) await shell.openExternal(post.url);
  });
  ipcMain.handle('email-search', async (_event, email) => {
    try {
      return { ok: true, ...(await callPy('scripts.email_lookup', 'find_accounts', { email })) };
    } catch (err) {
      return { ok: false, error: err.message };
    }
  });
  ipcMain.handle('phone-info', async (_event, number) => {
    try {
      return { ok: true, ...(await callPy('scripts.phone_info', 'analyze', { number })) };
    } catch (err) {
      return { ok: false, error: err.message };
    }
  });
  ipcMain.handle('domain-lookup', async (_event, domain) => {
    try {
      return { ok: true, ...(await callPy('scripts.domain_lookup', 'lookup', { domain })) };
    } catch (err) {
      return { ok: false, error: err.message };
    }
  });
  ipcMain.handle('phone-lookup', async (_event, phone, section) => {
    try {
      return { ok: true, ...(await callPy('scripts.whatsapp_lookup', 'lookup', { phone, section })) };
    } catch (err) {
      return { ok: false, error: err.message };
    }
  });
  ipcMain.handle('target-analysis', (_event, targetId) =>
    callPy('scripts.post_analysis', 'analyze', { target_id: targetId }));
}

// media://instagram/<file> -> media/instagram/<file>
function serveMedia(request) {
  const { hostname, pathname } = new URL(request.url);
  if (hostname === 'avatar' && /^\/\d+$/.test(pathname)) return serveAvatar(Number(pathname.slice(1)));
  if (hostname === 'remote' && /^\/\d+$/.test(pathname)) return serveRemote(request, Number(pathname.slice(1)));
  if (!/^[a-z]+$/.test(hostname) || !/^\/[\w-]+\.(jpg|mp4)$/.test(pathname)) {
    return new Response(null, { status: 404 });
  }
  return net.fetch(pathToFileURL(path.join(ROOT, 'media', hostname, pathname)).toString(), {
    headers: request.headers,
  });
}

function registerHandlers() {
  protocol.handle('media', serveMedia);
  registerHikerHandlers();
  registerUsernameHandlers();

  ipcMain.handle('add-target', async (_event, { platform, username, interval }) => {
    const now = new Date().toISOString().replace('Z', '+00:00');
    await run(
      'INSERT OR IGNORE INTO targets (platform, username, added_at) VALUES (?, ?, ?)',
      [platform, username, now]
    );
    const { id } = await get(
      'SELECT id FROM targets WHERE platform = ? AND username = ?',
      [platform, username]
    );
    await run(
      `INSERT INTO target_schedule (target_id, interval_seconds, next_due_at, created_at)
       VALUES (?, ?, ?, ?)
       ON CONFLICT(target_id) DO UPDATE SET interval_seconds = excluded.interval_seconds`,
      [id, Math.round((interval || 24) * 3600), now, now]
    );
    return { ok: true, id };
  });

  ipcMain.handle('check-target', (_event, targetId) => checkTarget(targetId));

  ipcMain.handle('get-targets', () =>
    all(`SELECT t.*, s.interval_seconds / 3600.0 AS interval_hours, s.next_due_at,
           (SELECT COUNT(*) FROM posts p WHERE p.target_id = t.id) AS saved_posts,
           b.strategy AS bypass_strategy, b.created_at AS bypass_at,
           ps.id AS snapshot_id, ps.display_name, ps.follower_count, ps.following_count,
           ps.post_count, ps.is_private, COALESCE(ps.avatar_url, '') != '' AS has_avatar
         FROM targets t LEFT JOIN target_schedule s ON s.target_id = t.id
         LEFT JOIN profile_snapshots ps ON ps.id = (
           SELECT id FROM profile_snapshots WHERE target_id = t.id ORDER BY captured_at DESC, id DESC LIMIT 1)
         LEFT JOIN bypass_attempts b ON b.id = (
           SELECT MAX(id) FROM bypass_attempts WHERE target_id = t.id AND ok = 1)
         ORDER BY t.added_at DESC`)
  );

  ipcMain.handle('cases:list', () => callPy('cases_api', 'list_cases', {}));
  ipcMain.handle('cases:create', (_event, { name, description }) =>
    callPy('cases_api', 'create_case', { name, description }));
  ipcMain.handle('cases:detail', (_event, caseId) => callPy('cases_api', 'case_detail', { case_id: caseId }));
  ipcMain.handle('cases:targets', () => callPy('cases_api', 'all_targets', {}));
  ipcMain.handle('cases:add-target', (_event, { caseId, targetId }) =>
    callPy('cases_api', 'add_target', { case_id: caseId, target_id: targetId }));
  ipcMain.handle('cases:remove-target', (_event, { caseId, targetId }) =>
    callPy('cases_api', 'remove_target', { case_id: caseId, target_id: targetId }));
  ipcMain.handle('cases:export', (_event, caseId) => callPy('cases_api', 'export_zip', { case_id: caseId }));

  ipcMain.handle('bypass:health', () => callPy('adapters.bypass_log', 'health', {}));
  ipcMain.handle('bypass:state', () => callPy('adapters.bypass_log', 'state', {}));
  ipcMain.handle('bypass:trends', (_event, { days }) =>
    callPy('adapters.bypass_log', 'health_trends', { days: days || 30 }));
  ipcMain.handle('bypass:alerts', () => callPy('adapters.bypass_log', 'week_over_week', {}));
  ipcMain.handle('bypass:reenable', (_event, strategy) => callPy('adapters.bypass_log', 'reenable', { strategy }));
  ipcMain.handle('bypass:reprobe', (event, targetId) => reprobe(event.sender, targetId));

  ipcMain.handle('delete-target', async (_event, id) => {
    await run('DELETE FROM targets WHERE id = ?', [id]);
    return { ok: true };
  });

  ipcMain.handle('get-stats', () =>
    get(`SELECT
      (SELECT COUNT(*) FROM targets) AS totalTargets,
      (SELECT COUNT(DISTINCT target_id) FROM profile_snapshots) AS totalProfiles,
      (SELECT COUNT(*) FROM posts) AS totalPosts,
      (SELECT COUNT(*) FROM posts WHERE taken_at >= strftime('%Y-%m-%dT%H:%M:%S', 'now', '-7 days')) AS weekPosts,
      (SELECT COALESCE(SUM(follower_count), 0) FROM profile_snapshots p
        WHERE captured_at = (SELECT MAX(captured_at) FROM profile_snapshots
                             WHERE target_id = p.target_id)) AS totalFollowers,
      (SELECT MAX(started_at) FROM scrape_runs) AS lastPoll`)
  );

  ipcMain.handle('get-follower-history', () =>
    all(`SELECT p.target_id, t.platform, t.username, p.follower_count, p.captured_at
         FROM profile_snapshots p JOIN targets t ON t.id = p.target_id
         ORDER BY p.captured_at`)
  );

  ipcMain.handle('get-activity', () =>
    all(`SELECT r.id, r.status, r.error, r.started_at, r.platform, t.username
         FROM scrape_runs r LEFT JOIN targets t ON t.id = r.target_id
         WHERE r.status IS NOT NULL
         ORDER BY r.id DESC LIMIT 10`)
  );

  ipcMain.handle('get-latest-posts', () =>
    all(`SELECT p.id, p.platform, p.post_id, p.caption, p.taken_at, p.target_id, t.username,
           EXISTS (SELECT 1 FROM post_events e WHERE e.target_id = p.target_id AND e.post_id = p.post_id
                   AND e.detected_at >= strftime('%Y-%m-%dT%H:%M:%S', 'now', '-7 days')) AS is_new
         FROM posts p JOIN targets t ON t.id = p.target_id
         WHERE p.taken_at IS NOT NULL
         ORDER BY p.taken_at DESC LIMIT 6`)
  );

  ipcMain.handle('get-profile', async (_event, targetId) => {
    const profile = await get(
      'SELECT * FROM profile_snapshots WHERE target_id = ? ORDER BY captured_at DESC LIMIT 1',
      [targetId]
    );
    return profile || null;
  });

  ipcMain.handle('get-posts', (_event, targetId) =>
    all('SELECT * FROM posts WHERE target_id = ? ORDER BY taken_at DESC', [targetId])
  );

  ipcMain.handle('get-followers', (_event, targetId, limit = 10) =>
    all('SELECT * FROM follow_events WHERE target_id = ? ORDER BY id DESC LIMIT ?', [targetId, limit])
  );

  ipcMain.handle('run-scheduler', () => withAlerts(() => runScheduler(['--once'])));
  ipcMain.handle('fetch-posts', (_event, targetId) => withAlerts(() => fetchPosts(targetId)));
  ipcMain.handle('download-post', (_event, shortcode) => downloadPost(shortcode));
  ipcMain.handle('download-story', (_event, url) => downloadOpenStory(url));
  ipcMain.handle('get-comments', (_event, shortcode, cursor) => loadComments(shortcode, cursor));
  ipcMain.handle('fetch-recent-posts', () => withAlerts(() => runScheduler(['--recent-posts', '50'])));
  ipcMain.handle('collect-comments', (event, targetId) => collectTargetComments(event.sender, targetId));
  ipcMain.handle('check-follows', (event, targetId) => checkTargetFollows(event.sender, targetId));
  ipcMain.handle('stop-instagram-job', () => {
    if (instagramJob) instagramJob.stopped = true;
  });

  // A change between two targets can be found from both sides, so the second sighting is left out.
  ipcMain.handle('get-follow-events', async (_event, targetId) => {
    const events = await all(
      `SELECT e.*, t.username AS target, o.id AS other_id
       FROM follow_events e
       JOIN targets t ON t.id = e.target_id
       LEFT JOIN targets o ON o.platform = e.platform AND o.user_id = e.user_id
       WHERE (? IS NULL OR e.target_id = ?)
         AND (? IS NOT NULL OR e.direction = 'following' OR NOT EXISTS (
           SELECT 1 FROM follow_events x
           WHERE x.target_id = o.id AND x.user_id = t.user_id AND x.direction = 'following' AND x.event = e.event
             AND ABS(julianday(x.detected_at) - julianday(e.detected_at)) < 3))
       ORDER BY e.detected_at DESC, e.id DESC LIMIT 200`,
      [targetId, targetId, targetId]
    );
    return events.map((e) => ({ ...e, sentence: followSentence(e) }));
  });
  ipcMain.handle('get-target-follows', () =>
    all(`SELECT DISTINCT
           CASE m.direction WHEN 'following' THEN t.username ELSE o.username END AS follower,
           CASE m.direction WHEN 'following' THEN o.username ELSE t.username END AS followed
         FROM follow_members m
         JOIN targets t ON t.id = m.target_id
         JOIN targets o ON o.platform = t.platform AND o.user_id = m.user_id
         WHERE m.missing_since IS NULL
         ORDER BY follower, followed`)
  );
  ipcMain.handle('get-follow-checks', () =>
    all(`SELECT t.username, c.direction, c.count, c.complete, c.checked_at
         FROM follow_checks c JOIN targets t ON t.id = c.target_id
         WHERE c.id IN (SELECT MAX(id) FROM follow_checks GROUP BY target_id, direction)
         ORDER BY t.username, c.direction`)
  );

  ipcMain.handle('get-settings', () => settings.get());
  ipcMain.handle('save-settings', (_event, input) => settings.save(input));
  ipcMain.handle('reset-settings', () => settings.reset());
  ipcMain.handle('test-telegram', async () => {
    const { telegramChatId, hasBotToken } = settings.get();
    if (!hasBotToken || !telegramChatId) throw new Error('Save a bot token and a chat ID first.');
    await sendTelegram(settings.token(), telegramChatId, 'OSINT Platform can reach you here.');
  });
  ipcMain.handle('open-downloads', openDownloads);
  ipcMain.handle('downloads:start', (_event, input) => downloads.start(input));
  ipcMain.handle('downloads:jobs', () => downloads.jobs());
  ipcMain.handle('downloads:stop', (_event, id) => downloads.stop(id));
  ipcMain.handle('downloads:list', () => downloads.list());
  ipcMain.handle('downloads:control', (_event, action, ids) => downloads.control(action, ids));
  ipcMain.handle('downloads:queue', (_event, action, name) => downloads.queue(action, name));
  ipcMain.handle('downloads:turn-on', () => downloads.turnOnApi());
  ipcMain.handle('downloads:install-gallery', () => downloads.installGallery());
  ipcMain.handle('get-posts-target', () => postsTargetId);
  ipcMain.handle('stop-scheduler', stopScheduler);
  ipcMain.handle('is-scheduler-running', () => Boolean(schedulerProcess));
}

function createWindow() {
  const win = new BrowserWindow({
    width: 1200,
    height: 800,
    webPreferences: {
      preload: path.join(__dirname, 'preload.js'),
      contextIsolation: true,
      nodeIntegration: false,
      webviewTag: true,
    },
  });

  win.webContents.on('will-attach-webview', (event, webPreferences, params) => {
    delete webPreferences.preload;
    webPreferences.nodeIntegration = false;
    webPreferences.contextIsolation = true;
    webPreferences.sandbox = true;
    if (!params.src.startsWith('https://www.instagram.com/')) event.preventDefault();
  });

  win.webContents.on('preload-error', (_event, preloadPath, error) => {
    console.error('PRELOAD ERROR:', preloadPath, error);
  });

  win.loadURL('http://localhost:3000');
  mainWindow = win;
}

app.whenReady().then(async () => {
  if (!gotLock) return;

  // macOS: handle open-url event for deep links
  app.on('open-url', (event, url) => {
    event.preventDefault();
    handleDeepLink(url);
  });

  settings = createSettings({ file: path.join(app.getPath('userData'), 'settings.json'), safeStorage });
  await initDb();
  keepLogin(session.fromPartition('persist:instagram'));
  registerHandlers();
  registerFeatureHandlers();
  createWindow();
  setInterval(() => pollIfDue().catch((err) => console.error('Automatic check failed:', err)), 60 * 1000);
});

app.on('before-quit', () => {
  stopScheduler();
  downloads.stopAll();
});

app.on('window-all-closed', () => {
  if (process.platform !== 'darwin') app.quit();
});
