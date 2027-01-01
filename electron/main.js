const { app, BrowserWindow, ipcMain } = require('electron');
const path = require('path');
const sqlite3 = require('sqlite3').verbose();

let db;

function initDb() {
  const dbPath = path.join(app.getPath('userData'), 'osint.db');
  db = new sqlite3.Database(dbPath, (err) => {
    if (err) console.error('DB error:', err);
    else console.log('DB open:', dbPath);
  });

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
  win.loadURL('http://localhost:3000');
  win.webContents.openDevTools();
}

app.whenReady().then(() => {
  initDb();

  ipcMain.handle('add-target', async (_event, { platform, username, interval }) => {
    return new Promise((resolve, reject) => {
      db.run(
        `INSERT OR IGNORE INTO targets (platform, username, interval_hours, added_at)
         VALUES (?, ?, ?, ?)`,
        [platform, username, interval || 24, new Date().toISOString()],
        function(err) {
          if (err) reject(err);
          else resolve({ ok: true, id: this.lastID });
        }
      );
    });
  });

  ipcMain.handle('get-targets', async () => {
    return new Promise((resolve, reject) => {
      db.all('SELECT * FROM targets ORDER BY added_at DESC', (err, rows) => {
        if (err) reject(err);
        else resolve(rows || []);
      });
    });
  });

  createWindow();
});

app.on('window-all-closed', () => {
  if (process.platform !== 'darwin') app.quit();
});
