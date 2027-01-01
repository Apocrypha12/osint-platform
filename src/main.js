const { app, BrowserWindow, Menu, ipcMain } = require('electron');
const path = require('path');
const isDev = require('electron-is-dev');
const axios = require('axios');
const { spawn } = require('child_process');
const sqlite3 = require('sqlite3').verbose();

let mainWindow;
let schedulerProcess;
let db;

// Initialize database
function initDatabase() {
  const dbPath = path.join(__dirname, '../osint.db');
  db = new sqlite3.Database(dbPath, (err) => {
    if (err) {
      console.error('Error opening database:', err);
    } else {
      console.log('Connected to SQLite database at', dbPath);
    }
  });
  return db;
}

// Helper function for database queries
function dbRun(sql, params = []) {
  return new Promise((resolve, reject) => {
    if (!db) {
      reject(new Error('Database not initialized'));
      return;
    }
    db.run(sql, params, function(err) {
      if (err) reject(err);
      else resolve({ lastID: this.lastID, changes: this.changes });
    });
  });
}

// Helper function for database gets
function dbGet(sql, params = []) {
  return new Promise((resolve, reject) => {
    if (!db) {
      reject(new Error('Database not initialized'));
      return;
    }
    db.get(sql, params, (err, row) => {
      if (err) reject(err);
      else resolve(row);
    });
  });
}

// Helper function for database alls
function dbAll(sql, params = []) {
  return new Promise((resolve, reject) => {
    if (!db) {
      reject(new Error('Database not initialized'));
      return;
    }
    db.all(sql, params, (err, rows) => {
      if (err) reject(err);
      else resolve(rows || []);
    });
  });
}

// Create browser window
function createWindow() {
  // Use more reliable path resolution
  const preloadPath = isDev
    ? path.join(process.cwd(), 'src', 'preload.js')
    : path.join(__dirname, 'preload.js');

  const fs = require('fs');
  const preloadExists = fs.existsSync(preloadPath);

  console.log('═══════════════════════════════════════════');
  console.log('🔧 WINDOW CREATION DEBUG');
  console.log('═══════════════════════════════════════════');
  console.log('Preload path:', preloadPath);
  console.log('Preload exists:', preloadExists);
  console.log('isDev:', isDev);
  console.log('process.cwd():', process.cwd());
  console.log('__dirname:', __dirname);

  if (!preloadExists) {
    console.error('❌ CRITICAL: Preload file not found!');
    console.error('Expected at:', preloadPath);
    console.error('Please check if src/preload.js exists');
  } else {
    console.log('✅ Preload file found');
  }
  console.log('═══════════════════════════════════════════');

  mainWindow = new BrowserWindow({
    width: 1400,
    height: 900,
    minWidth: 1024,
    minHeight: 600,
    webPreferences: {
      preload: preloadPath,
      nodeIntegration: false,
      contextIsolation: true,
      enableRemoteModule: false,
      sandbox: true,
    },
  });

  const startUrl = isDev
    ? 'http://localhost:3000'
    : `file://${path.join(__dirname, '../build/index.html')}`;

  console.log('📱 Loading URL:', startUrl);
  mainWindow.loadURL(startUrl);

  // Log when preload script loads
  mainWindow.webContents.on('preload-error', (event, preloadPath, error) => {
    console.error('❌ PRELOAD ERROR at:', preloadPath);
    console.error('Error:', error);
  });

  if (isDev) {
    mainWindow.webContents.openDevTools();
  }

  mainWindow.on('closed', () => {
    mainWindow = null;
  });

  createMenu();
}

// Create application menu
function createMenu() {
  const menu = [
    {
      label: 'File',
      submenu: [
        {
          label: 'Exit',
          accelerator: 'CmdOrCtrl+Q',
          click: () => {
            app.quit();
          },
        },
      ],
    },
    {
      label: 'Edit',
      submenu: [
        { role: 'undo' },
        { role: 'redo' },
        { type: 'separator' },
        { role: 'cut' },
        { role: 'copy' },
        { role: 'paste' },
      ],
    },
    {
      label: 'View',
      submenu: [
        { role: 'reload' },
        { role: 'forceReload' },
        { role: 'toggleDevTools' },
        { type: 'separator' },
        { role: 'resetZoom' },
        { role: 'zoomIn' },
        { role: 'zoomOut' },
      ],
    },
    {
      label: 'Help',
      submenu: [
        {
          label: 'About OSINT Platform',
          click: () => {
            // TODO: Show about dialog
          },
        },
      ],
    },
  ];

  Menu.setApplicationMenu(Menu.buildFromTemplate(menu));
}

// App lifecycle
app.on('ready', () => {
  initDatabase();
  createWindow();

  // IPC Handlers - MUST be inside app.on('ready')
  ipcMain.handle('get-targets', async () => {
  try {
    const targets = await dbAll('SELECT * FROM targets ORDER BY id DESC');
    return targets;
  } catch (error) {
    console.error('Error fetching targets:', error);
    throw error;
  }
});

ipcMain.handle('add-target', async (event, platform, username, interval) => {
  try {
    const result = await dbRun(
      'INSERT INTO targets (platform, username, polling_interval, created_at, updated_at) VALUES (?, ?, ?, datetime("now"), datetime("now"))',
      [platform, username, interval || 24]
    );
    return { success: true, id: result.lastID, message: 'Target added' };
  } catch (error) {
    console.error('Error adding target:', error);
    throw error;
  }
});

ipcMain.handle('remove-target', async (event, targetId) => {
  try {
    await dbRun('DELETE FROM targets WHERE id = ?', [targetId]);
    return { success: true, message: 'Target removed' };
  } catch (error) {
    console.error('Error removing target:', error);
    throw error;
  }
});

ipcMain.handle('get-stats', async () => {
  try {
    const stats = await dbGet(`
      SELECT
        (SELECT COUNT(*) FROM targets) as totalTargets,
        (SELECT COUNT(*) FROM profile_snapshots) as totalProfiles,
        (SELECT COUNT(*) FROM posts) as totalPosts,
        (SELECT COUNT(*) FROM follower_snapshots) as totalFollowers,
        (SELECT MAX(created_at) FROM scrape_runs) as lastPoll
    `);
    return stats || {
      totalTargets: 0,
      totalProfiles: 0,
      totalPosts: 0,
      totalFollowers: 0,
      lastPoll: null,
    };
  } catch (error) {
    console.error('Error fetching stats:', error);
    throw error;
  }
});

ipcMain.handle('get-profile', async (event, targetId) => {
  try {
    const profile = await dbGet(
      'SELECT * FROM profile_snapshots WHERE target_id = ? ORDER BY taken_at DESC LIMIT 1',
      [targetId]
    );
    return profile || {};
  } catch (error) {
    console.error('Error fetching profile:', error);
    throw error;
  }
});

ipcMain.handle('get-posts', async (event, targetId, limit = 10) => {
  try {
    const posts = await dbAll(
      'SELECT * FROM posts WHERE target_id = ? ORDER BY taken_at DESC LIMIT ?',
      [targetId, limit]
    );
    return posts;
  } catch (error) {
    console.error('Error fetching posts:', error);
    throw error;
  }
});

ipcMain.handle('get-followers', async (event, targetId, limit = 10) => {
  try {
    const followers = await dbAll(
      'SELECT DISTINCT * FROM follow_events WHERE target_id = ? ORDER BY id DESC LIMIT ?',
      [targetId, limit]
    );
    return followers;
  } catch (error) {
    console.error('Error fetching followers:', error);
    throw error;
  }
});

ipcMain.handle('run-scheduler', async (event, args) => {
  try {
    const dbPath = path.join(__dirname, '../osint.db');
    const schedulerPath = path.join(__dirname, '../run_scheduler.exe');

    schedulerProcess = spawn(schedulerPath, ['--once', '--skip-preflight', '--db', dbPath]);

    return { success: true, message: 'Scheduler started' };
  } catch (error) {
    console.error('Error running scheduler:', error);
    throw error;
  }
});

ipcMain.handle('stop-scheduler', async () => {
  try {
    if (schedulerProcess) {
      schedulerProcess.kill();
    }
    return { success: true, message: 'Scheduler stopped' };
  } catch (error) {
    console.error('Error stopping scheduler:', error);
    throw error;
  }
  });

  console.log('✅ IPC handlers registered successfully');
});

app.on('window-all-closed', () => {
  if (process.platform !== 'darwin') {
    app.quit();
  }
});

app.on('activate', () => {
  if (mainWindow === null) {
    createWindow();
  }
});

app.on('before-quit', () => {
  if (schedulerProcess) {
    schedulerProcess.kill();
  }
  if (db) {
    db.close();
  }
});
