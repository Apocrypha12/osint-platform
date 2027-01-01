const { app, BrowserWindow, ipcMain, net, protocol, session, shell, webContents } = require('electron');
const { spawn, execFile } = require('child_process');
const fs = require('fs');
const path = require('path');
const { pathToFileURL } = require('url');
const sqlite3 = require('sqlite3');
const { getComments } = require('./comments');
const { createInstagram, keepLogin } = require('./instagram');
const { downloadStory } = require('./stories');

const ROOT = path.join(__dirname, '..');
const DB_PATH = path.join(ROOT, 'osint.db');
const SCHEDULER_PATH = path.join(ROOT, 'run_scheduler.exe');

let db;
let schedulerProcess = null;
let postsTargetId = null;

protocol.registerSchemesAsPrivileged([{ scheme: 'media', privileges: { standard: true, secure: true, stream: true } }]);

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
  console.log('DB open:', DB_PATH);
}

function stopScheduler() {
  if (!schedulerProcess) return;
  // The PyInstaller exe runs the real work in a child process, so kill the whole tree.
  execFile('taskkill', ['/PID', String(schedulerProcess.pid), '/T', '/F'], () => {});
}

function runScheduler(args) {
  if (schedulerProcess) {
    return { ok: false, output: 'Another check is already running. Wait for it to finish or stop it.' };
  }
  return new Promise((resolve) => {
    let output = '';
    const child = spawn(SCHEDULER_PATH, [...args, '--db', DB_PATH], {
      cwd: ROOT,
      windowsHide: true,
      env: { ...process.env, PYTHONIOENCODING: 'utf-8' },
    });
    schedulerProcess = child;
    const collect = (chunk) => {
      output = (output + chunk).slice(-20000);
      process.stdout.write(chunk);
    };
    child.stdout.on('data', collect);
    child.stderr.on('data', collect);
    child.on('error', (err) => {
      schedulerProcess = null;
      resolve({ ok: false, output: err.message });
    });
    child.on('close', (code) => {
      schedulerProcess = null;
      resolve({ ok: code === 0, output: output.trim() });
    });
  });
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

function downloadPost(shortcode) {
  if (!/^[\w-]+$/.test(shortcode)) return { ok: false, output: 'Not a valid post.' };
  return new Promise((resolve) => {
    execFile(
      SCHEDULER_PATH,
      ['--download', `code:${shortcode}`, downloadsDir()],
      { cwd: ROOT, windowsHide: true },
      (err, stdout, stderr) => resolve({ ok: !err, output: (stdout || stderr || err.message).trim() })
    );
  });
}

async function downloadOpenStory(url) {
  try {
    const { count, folder } = await downloadStory(instagram(), url, downloadsDir());
    return { ok: true, output: `Saved ${count} file(s) to ${folder}` };
  } catch (err) {
    return { ok: false, output: `Download failed: ${err.message}` };
  }
}

async function loadComments(shortcode, cursor) {
  try {
    const page = await getComments(instagram(), shortcode, cursor);
    return { ok: true, ...page };
  } catch (err) {
    return { ok: false, error: err.message, loginNeeded: Boolean(err.loginNeeded) };
  }
}

function openDownloads() {
  fs.mkdirSync(downloadsDir(), { recursive: true });
  return shell.openPath(downloadsDir());
}

// media://instagram/<file> -> media/instagram/<file>
function serveMedia(request) {
  const { hostname, pathname } = new URL(request.url);
  if (!/^[a-z]+$/.test(hostname) || !/^\/[\w-]+\.(jpg|mp4)$/.test(pathname)) {
    return new Response(null, { status: 404 });
  }
  return net.fetch(pathToFileURL(path.join(ROOT, 'media', hostname, pathname)).toString(), {
    headers: request.headers,
  });
}

function registerHandlers() {
  protocol.handle('media', serveMedia);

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

  ipcMain.handle('get-targets', () =>
    all(`SELECT t.*, s.interval_seconds / 3600.0 AS interval_hours
         FROM targets t LEFT JOIN target_schedule s ON s.target_id = t.id
         ORDER BY t.added_at DESC`)
  );

  ipcMain.handle('delete-target', async (_event, id) => {
    await run('DELETE FROM targets WHERE id = ?', [id]);
    return { ok: true };
  });

  ipcMain.handle('get-stats', () =>
    get(`SELECT
      (SELECT COUNT(*) FROM targets) AS totalTargets,
      (SELECT COUNT(DISTINCT target_id) FROM profile_snapshots) AS totalProfiles,
      (SELECT COUNT(*) FROM posts) AS totalPosts,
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

  ipcMain.handle('run-scheduler', () => runScheduler(['--once']));
  ipcMain.handle('fetch-posts', (_event, targetId) => fetchPosts(targetId));
  ipcMain.handle('download-post', (_event, shortcode) => downloadPost(shortcode));
  ipcMain.handle('download-story', (_event, url) => downloadOpenStory(url));
  ipcMain.handle('get-comments', (_event, shortcode, cursor) => loadComments(shortcode, cursor));
  ipcMain.handle('open-downloads', openDownloads);
  ipcMain.handle('get-posts-target', () => postsTargetId);
  ipcMain.handle('stop-scheduler', stopScheduler);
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
}

app.whenReady().then(async () => {
  await initDb();
  keepLogin(session.fromPartition('persist:instagram'));
  registerHandlers();
  createWindow();
});

app.on('before-quit', stopScheduler);

app.on('window-all-closed', () => {
  if (process.platform !== 'darwin') app.quit();
});
