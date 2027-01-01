const { app, BrowserWindow, Menu, ipcMain } = require('electron');
const path = require('path');
const isDev = require('electron-is-dev');
const axios = require('axios');
const { spawn } = require('child_process');

let mainWindow;
let schedulerProcess;

// Create browser window
function createWindow() {
  mainWindow = new BrowserWindow({
    width: 1400,
    height: 900,
    minWidth: 1024,
    minHeight: 600,
    webPreferences: {
      preload: path.join(__dirname, 'preload.js'),
      nodeIntegration: false,
      contextIsolation: true,
      enableRemoteModule: false,
      sandbox: true,
    },
  });

  const startUrl = isDev
    ? 'http://localhost:3000'
    : `file://${path.join(__dirname, '../build/index.html')}`;

  mainWindow.loadURL(startUrl);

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

// IPC Handlers
ipcMain.handle('get-targets', async () => {
  try {
    // TODO: Connect to database
    return [];
  } catch (error) {
    console.error('Error fetching targets:', error);
    throw error;
  }
});

ipcMain.handle('add-target', async (event, platform, username, interval) => {
  try {
    // TODO: Add target to database
    return { success: true, message: 'Target added' };
  } catch (error) {
    console.error('Error adding target:', error);
    throw error;
  }
});

ipcMain.handle('remove-target', async (event, targetId) => {
  try {
    // TODO: Remove target from database
    return { success: true, message: 'Target removed' };
  } catch (error) {
    console.error('Error removing target:', error);
    throw error;
  }
});

ipcMain.handle('get-stats', async () => {
  try {
    // TODO: Get database statistics
    return {
      totalTargets: 0,
      totalProfiles: 0,
      totalPosts: 0,
      totalFollowers: 0,
      lastPoll: new Date(),
    };
  } catch (error) {
    console.error('Error fetching stats:', error);
    throw error;
  }
});

ipcMain.handle('get-profile', async (event, targetId) => {
  try {
    // TODO: Get profile data
    return {};
  } catch (error) {
    console.error('Error fetching profile:', error);
    throw error;
  }
});

ipcMain.handle('get-posts', async (event, targetId, limit) => {
  try {
    // TODO: Get posts for target
    return [];
  } catch (error) {
    console.error('Error fetching posts:', error);
    throw error;
  }
});

ipcMain.handle('get-followers', async (event, targetId, limit) => {
  try {
    // TODO: Get followers for target
    return [];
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

// App lifecycle
app.on('ready', createWindow);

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
});
