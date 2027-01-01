const { app, BrowserWindow, ipcMain } = require('electron');
const path = require('path');
const Database = require('better-sqlite3');

let db;

function initDb() {
  db = new Database(path.join(app.getPath('userData'), 'osint.db'));
  db.exec(`
    CREATE TABLE IF NOT EXISTS targets (
      id             INTEGER PRIMARY KEY,
      platform       TEXT NOT NULL,
      username       TEXT NOT NULL,
      interval_hours REAL DEFAULT 24,
      added_at       TEXT NOT NULL,
      UNIQUE (platform, username)
    );
  `);
}

function createWindow() {
  const win = new BrowserWindow({
    width: 1200,
    height: 800,
    webPreferences: {
      preload: path.join(__dirname, 'preload.js'),
      contextIsolation: true,
      nodeIntegration: false,
    },
  });
  win.webContents.on('preload-error', (event, preloadPath, error) => {
    console.error('❌ PRELOAD ERROR:', preloadPath, error);
  });

  win.loadURL('http://localhost:3000');
}

app.whenReady().then(() => {
  initDb();

  ipcMain.handle('add-target', async (_event, { platform, username, interval }) => {
    const stmt = db.prepare(
      `INSERT OR IGNORE INTO targets (platform, username, interval_hours, added_at)
       VALUES (?, ?, ?, ?)`
    );
    const info = stmt.run(
      platform, username, interval || 24, new Date().toISOString()
    );
    return { ok: true, id: info.lastInsertRowid };
  });

  ipcMain.handle('get-targets', async () => {
    return db.prepare('SELECT * FROM targets ORDER BY added_at DESC').all();
  });

  ipcMain.handle('delete-target', async (_event, id) => {
    db.prepare('DELETE FROM targets WHERE id = ?').run(id);
    return { ok: true };
  });

  createWindow();
});

app.on('window-all-closed', () => {
  if (process.platform !== 'darwin') app.quit();
});
