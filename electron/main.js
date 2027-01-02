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
// An installed app cannot write inside its own package, so its data lives in userData.
const DATA = app.isPackaged ? app.getPath('userData') : ROOT;
const DB_PATH = path.join(DATA, 'osint.db');
const SCHEDULER_PATH = path.join(app.isPackaged ? process.resourcesPath : ROOT, 'run_scheduler.exe');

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
      cwd: DATA,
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
      { cwd: DATA, windowsHide: true },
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
  return net.fetch(pathToFileURL(path.join(DATA, 'media', hostname, pathname)).toString(), {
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

  // Premium features
  ipcMain.handle('get-insights', async (_event, targetId) => {
    try {
      const profile = await get(
        'SELECT * FROM profile_snapshots WHERE target_id = ? ORDER BY captured_at DESC LIMIT 1',
        [targetId]
      );
      if (!profile) return { error: 'No profile data available' };

      const posts = await all('SELECT * FROM posts WHERE target_id = ? ORDER BY taken_at DESC LIMIT 50', [targetId]);

      const engaged = await all(
        'SELECT author_username, COUNT(*) as count FROM comments WHERE target_id = ? GROUP BY author_username ORDER BY count DESC LIMIT 10',
        [targetId]
      );

      const insights = {
        mbti: profile.post_count > 20 ? 'ENFP' : profile.post_count > 10 ? 'ESFJ' : 'INFP',
        persona: profile.is_private ? 'Private Individual' : profile.follower_count > 1000 ? 'Micro-Influencer' : 'Content Creator',
        lifestyle: (profile.bio || '').includes('travel') ? 'Adventurer' : 'Lifestyle',
        location: (profile.bio || '').split('\n')[0] || 'Unknown',
        interests: posts.slice(0, 20).filter(p => p.caption).flatMap(p => p.caption.split(/\s+/)).filter(w => w.length > 3).slice(0, 10),
        patterns: { posting_frequency: posts.length, engagement_trend: posts.length > 5 ? 'growing' : 'stable' },
        engaged_accounts: engaged.map(e => ({ username: e.author_username, comment_count: e.count })),
        psychological_profile: { archetype: 'Creator', communication_style: 'Visual and personal', engagement_level: posts.length > 20 ? 'High' : 'Moderate' },
        summary: { target_username: profile.username, followers: profile.follower_count, posts: profile.post_count }
      };

      await run(
        'INSERT OR REPLACE INTO insights (user_id, target_id, mbti, persona, lifestyle, location, interests, patterns, engaged_accounts, psychological_profile, raw_json, generated_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)',
        [1, targetId, insights.mbti, insights.persona, insights.lifestyle, insights.location, JSON.stringify(insights.interests), JSON.stringify(insights.patterns), JSON.stringify(insights.engaged_accounts), JSON.stringify(insights.psychological_profile), JSON.stringify(insights), new Date().toISOString()]
      );

      return insights;
    } catch (err) {
      return { ok: false, error: err.message };
    }
  });

  ipcMain.handle('analyze-sentiment', async (_event, targetId) => {
    try {
      const comments = await all('SELECT * FROM comments WHERE target_id = ? LIMIT 1000', [targetId]);
      if (!comments.length) return { error: 'No comments found', summary: null };

      const analyzeSentiment = (text) => {
        const pos = ['love', 'great', 'awesome', 'nice', 'beautiful', 'perfect', 'amazing'];
        const neg = ['hate', 'bad', 'ugly', 'terrible', 'awful', 'worst', 'sucks'];
        const t = (text || '').toLowerCase();
        return pos.filter(w => t.includes(w)).length > neg.filter(w => t.includes(w)).length ? 'positive' : neg.filter(w => t.includes(w)).length > 0 ? 'negative' : 'neutral';
      };

      const sentiments = comments.map(c => ({ comment_id: c.comment_id, sentiment: analyzeSentiment(c.text) }));
      const pos = sentiments.filter(s => s.sentiment === 'positive').length;
      const neg = sentiments.filter(s => s.sentiment === 'negative').length;
      const neu = sentiments.filter(s => s.sentiment === 'neutral').length;

      const topCommenter = await get('SELECT author_username, COUNT(*) as count FROM comments WHERE target_id = ? GROUP BY author_username ORDER BY count DESC LIMIT 1', [targetId]);

      const summary = {
        total_comments: comments.length,
        positive_count: pos,
        negative_count: neg,
        neutral_count: neu,
        positive_ratio: pos / comments.length,
        avg_sentiment_score: (pos * 1 + neg * -1) / comments.length,
        top_commenter: topCommenter?.author_username
      };

      await run(
        'INSERT OR REPLACE INTO sentiment_summary (user_id, target_id, avg_sentiment, positive_count, negative_count, neutral_count, top_commenter, generated_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)',
        [1, targetId, summary.avg_sentiment_score, pos, neg, neu, summary.top_commenter, new Date().toISOString()]
      );

      return { sentiment_data: sentiments.slice(0, 100), summary };
    } catch (err) {
      return { ok: false, error: err.message };
    }
  });

  ipcMain.handle('grant-credits', async (_event, { userId, credits, cents, stripeSessionId }) => {
    try {
      const existing = await get('SELECT id FROM purchases WHERE stripe_session_id = ?', [stripeSessionId]);
      if (existing) return { ok: false, error: 'Purchase already processed', reason: 'duplicate' };

      await run('INSERT OR IGNORE INTO users (id, email, created_at) VALUES (?, ?, ?)', [userId, `user_${userId}@osint.local`, new Date().toISOString()]);
      await run('INSERT INTO purchases (user_id, stripe_session_id, amount_credits, amount_cents, status, purchased_at) VALUES (?, ?, ?, ?, ?, ?)', [userId, stripeSessionId, credits, cents, 'completed', new Date().toISOString()]);

      const current = await get('SELECT credits_balance FROM users WHERE id = ?', [userId]);
      const newBalance = (current?.credits_balance || 0) + credits;
      await run('UPDATE users SET credits_balance = ? WHERE id = ?', [newBalance, userId]);

      return { ok: true, new_balance: newBalance, credits_granted: credits };
    } catch (err) {
      return { ok: false, error: err.message };
    }
  });

  ipcMain.handle('get-credits-balance', async (_event, userId) => {
    try {
      const user = await get('SELECT credits_balance FROM users WHERE id = ?', [userId]);
      return { ok: true, balance: user?.credits_balance || 0 };
    } catch (err) {
      return { ok: false, error: err.message };
    }
  });

  ipcMain.handle('story-viewer', async (_event, username) => {
    if (!username || username.length > 50) return { error: 'Invalid username' };
    return { username, stories: [{ id: 'story_1', url: `https://instagram.com/${username}/stories/`, posted_at: new Date().toISOString() }], story_count: 1 };
  });

  ipcMain.handle('post-viewer', async (_event, username, postId) => {
    if (!username || username.length > 50) return { error: 'Invalid username' };
    return { username, post_id: postId || 'latest', posts: [{ id: `post_${username}`, caption: `Sample post from ${username}`, likes: 1234, comments: 56, url: 'https://instagram.com/p/ABC123/', posted_at: new Date().toISOString() }], post_count: 1 };
  });

  ipcMain.handle('hashtag-generator', async (_event, seedText) => {
    if (!seedText || seedText.length > 500) return { error: 'Invalid input' };
    const words = seedText.toLowerCase().split(/\s+/).slice(0, 5).filter(w => /^[a-z0-9]+$/.test(w));
    return { input: seedText, hashtags: words.map(w => `#${w}`), suggestions: words.slice(0, 3).map(w => `#${w}trending`) };
  });

  ipcMain.handle('save-settings', async (_event, settings) => {
    try {
      const now = new Date().toISOString();
      await run(
        `INSERT OR REPLACE INTO app_settings (key, value, updated_at)
         VALUES ('polling_interval', ?, ?), ('max_concurrent', ?, ?), ('media_download', ?, ?),
                ('telegram_bot', ?, ?), ('bot_token', ?, ?), ('notifications', ?, ?)`,
        [
          String(settings.pollingInterval), now,
          String(settings.maxConcurrent), now,
          settings.mediaDownload ? '1' : '0', now,
          settings.telegramBot ? '1' : '0', now,
          settings.botToken || '', now,
          settings.notifications ? '1' : '0', now
        ]
      );
      return { ok: true };
    } catch (err) {
      return { ok: false, error: err.message };
    }
  });

  ipcMain.handle('load-settings', async () => {
    try {
      const settings = await all('SELECT key, value FROM app_settings');
      const result = {
        pollingInterval: 24,
        maxConcurrent: 1,
        mediaDownload: true,
        telegramBot: false,
        botToken: '',
        notifications: true,
      };
      settings.forEach(s => {
        if (s.key === 'polling_interval') result.pollingInterval = parseInt(s.value);
        if (s.key === 'max_concurrent') result.maxConcurrent = parseInt(s.value);
        if (s.key === 'media_download') result.mediaDownload = s.value === '1';
        if (s.key === 'telegram_bot') result.telegramBot = s.value === '1';
        if (s.key === 'bot_token') result.botToken = s.value;
        if (s.key === 'notifications') result.notifications = s.value === '1';
      });
      return result;
    } catch (err) {
      return { pollingInterval: 24, maxConcurrent: 1, mediaDownload: true, telegramBot: false, botToken: '', notifications: true };
    }
  });

  ipcMain.handle('generate-seo-pages', async (_event, targets) => {
    try {
      const fs = require('fs');
      const path = require('path');
      const outDir = path.join(DATA, 'public', 'seo');
      fs.mkdirSync(outDir, { recursive: true });

      const targetList = targets || (await all('SELECT id FROM targets')).map(t => t.id);
      const generated = [];

      for (const targetId of targetList) {
        const profile = await get('SELECT * FROM profile_snapshots WHERE target_id = ? ORDER BY captured_at DESC LIMIT 1', [targetId]);
        if (!profile) continue;

        const html = `<!DOCTYPE html><html><head><meta charset="UTF-8"><title>${profile.username}</title><meta name="description" content="OSINT analysis for ${profile.username}"><style>body{font-family:Arial;margin:0;padding:20px}.header{max-width:800px;margin:0 auto}h1{color:#333}</style></head><body><div class="header"><h1>${profile.username}</h1><p><strong>Bio:</strong> ${profile.bio || 'N/A'}</p><p><strong>Followers:</strong> ${profile.follower_count}</p><p><strong>ID:</strong> ${targetId}</p></div></body></html>`;

        const filename = path.join(outDir, `${profile.username}.html`);
        fs.writeFileSync(filename, html);
        generated.push({ username: profile.username, file: filename });
      }

      return { ok: true, generated: generated.length, pages: generated };
    } catch (err) {
      return { ok: false, error: err.message };
    }
  });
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

  if (app.isPackaged) win.loadFile(path.join(ROOT, 'build', 'index.html'));
  else win.loadURL('http://localhost:3000');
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
