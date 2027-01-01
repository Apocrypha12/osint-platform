# Electron Desktop App Setup Guide

## Overview

The OSINT Platform now includes a modern **Electron desktop application** with a React frontend for managing and monitoring the scraper.

## Features

### Dashboard
- 📊 Real-time statistics (targets, profiles, posts, followers)
- 📈 Growth charts and activity graphs
- 🔔 Recent activity feed
- ▶️ One-click scheduler control

### Targets Management
- ➕ Add new targets for tracking
- 🎯 View target statistics
- 📅 Set custom polling intervals
- 🗑️ Remove targets
- 📱 Multi-platform support

### Settings
- ⚙️ Configure polling intervals
- 📥 Media download options
- 🔔 Notification preferences
- 💬 Telegram bot integration
- ℹ️ About and help information

## Installation

### Prerequisites
- **Node.js** 14+ (https://nodejs.org/)
- **npm** (comes with Node.js)
- Python backend running (see main README)

### Step 1: Install Node.js and npm

```bash
# Verify Node.js and npm are installed
node --version
npm --version
```

### Step 2: Install Dependencies

```powershell
cd C:\Users\djstr\osint-platform

# Install all dependencies
npm install
```

This will install:
- Electron (desktop framework)
- React (UI library)
- React Router (navigation)
- Recharts (data visualization)
- Axios (HTTP client)

Installation takes 2-5 minutes depending on internet speed.

## Running the App

### Development Mode

Run both the React dev server and Electron in one command:

```powershell
npm run electron-dev
```

Or in separate terminals:
```powershell
# Terminal 1: React dev server
npm run react-start

# Terminal 2: Electron app
npm run electron
```

The app will:
1. Start the React development server on `http://localhost:3000`
2. Launch the Electron window with hot-reload
3. Show DevTools for debugging

### Production Build

Build a standalone Windows executable:

```powershell
npm run build
```

This creates:
- `dist/OSINT Platform 0.1.0.exe` - Installer
- `dist/OSINT Platform 0.1.0.exe` - Portable version

## Project Structure

```
osint-platform/
├── src/
│   ├── main.js                 # Electron main process
│   ├── preload.js              # Electron security layer
│   ├── index.jsx               # React entry point
│   ├── App.jsx                 # Main app layout
│   ├── pages/
│   │   ├── Dashboard.jsx       # Dashboard page
│   │   ├── Targets.jsx         # Targets management
│   │   ├── Profile.jsx         # Profile view
│   │   └── Settings.jsx        # Settings page
│   └── styles/
│       ├── index.css           # Global styles
│       ├── App.css             # App layout styles
│       ├── Dashboard.css       # Dashboard styles
│       ├── Targets.css         # Targets styles
│       └── Settings.css        # Settings styles
├── public/
│   └── index.html              # HTML template
├── package.json                # Dependencies & scripts
├── main.js                      # Electron entry point
└── README.md                    # This file
```

## Key Files Explained

### `src/main.js` (Electron Main Process)
- Manages window creation
- Handles IPC (Inter-Process Communication)
- Communicates with Python backend
- Manages app lifecycle

### `src/preload.js` (Security Bridge)
- Exposes safe APIs to React
- Prevents direct Node.js access
- Communicates with main process via IPC

### `src/index.jsx` (React Entry Point)
- Initializes React Router
- Sets up navigation routes
- Renders app components

### `src/App.jsx` (Main Layout)
- Sidebar navigation
- Route outlet
- Scheduler controls
- Menu system

## API Documentation

### IPC Handlers (available in React via `window.api`)

#### Target Management
```javascript
// Get all targets
const targets = await window.api.getTargets();

// Add a new target
await window.api.addTarget('instagram', 'username', 24);

// Remove a target
await window.api.removeTarget(targetId);
```

#### Data Fetching
```javascript
// Get statistics
const stats = await window.api.getStats();
// Returns: { totalTargets, totalProfiles, totalPosts, totalFollowers, lastPoll }

// Get profile data
const profile = await window.api.getProfile(targetId);

// Get posts for target
const posts = await window.api.getPosts(targetId, limit);

// Get followers
const followers = await window.api.getFollowers(targetId, limit);
```

#### Scheduler Control
```javascript
// Run scheduler once
await window.api.runScheduler();

// Stop scheduler
await window.api.stopScheduler();
```

## Customization

### Change Color Scheme

Edit `src/styles/index.css` to modify CSS variables:

```css
:root {
  --primary: #667eea;      /* Main accent color */
  --secondary: #764ba2;    /* Secondary color */
  --danger: #ff6b6b;       /* Danger/error color */
  --success: #00d084;      /* Success color */
}
```

### Add New Pages

1. Create file in `src/pages/NewPage.jsx`
2. Add route in `src/index.jsx`
3. Add navigation link in `src/App.jsx`

### Update Database Connection

Edit `src/main.js` IPC handlers to connect to SQLite:

```javascript
ipcMain.handle('get-targets', async () => {
  const db = new Database('./osint.db');
  const targets = db.prepare('SELECT * FROM targets').all();
  return targets;
});
```

## Building Installers

### Windows NSIS Installer

```powershell
npm run build
```

Creates an installer with:
- System-wide installation
- Start menu shortcuts
- Auto-update support
- Uninstaller

### Portable Executable

The build also creates a portable .exe that doesn't require installation.

## Troubleshooting

### "npm: command not found"
- Node.js not installed
- Solution: Install from https://nodejs.org/

### "Cannot find module 'react'"
- Dependencies not installed
- Solution: Run `npm install`

### App won't start
- Port 3000 in use
- Solution: Kill process using port 3000, or change port in `package.json`

### Database not showing data
- Python backend not running
- Solution: Start the scheduler with `run_scheduler.exe`

### DevTools not opening
- Uncomment `mainWindow.webContents.openDevTools()` in `src/main.js`

## Development Tips

### Hot Reload
- React changes auto-reload in the window
- Electron changes require manual restart

### Debugging
- Use DevTools (Ctrl+Shift+I) to debug React
- Check console for errors
- Use `ipcRenderer.send()` for logging

### Performance
- Use React Developer Tools extension
- Check Electron DevTools Performance tab
- Profile with Chrome DevTools

## Security Notes

⚠️ **Important Security Practices**:

1. **Context Isolation**: Enabled in preload.js
2. **Sandbox**: Enabled in window creation
3. **No Node Integration**: Disabled for security
4. **IPC Validation**: All messages validated
5. **Credential Storage**: Use environment variables

## Next Steps

1. **Connect to Database**: Update IPC handlers to fetch real data
2. **Add Real-time Updates**: Use WebSockets or polling
3. **Implement User Preferences**: Save settings to database
4. **Add Export Features**: Export data to CSV/JSON
5. **Build CI/CD**: Automate builds and releases

## Resources

- Electron Docs: https://www.electronjs.org/docs
- React Docs: https://react.dev
- Recharts Docs: https://recharts.org
- Electron Builder: https://www.electron.build

## Support

For issues or questions:
1. Check the troubleshooting section
2. Review Electron documentation
3. Check React error messages in console
4. Review application logs

---

**Version**: 0.1.0
**Last Updated**: January 1, 2027
**Status**: Development
