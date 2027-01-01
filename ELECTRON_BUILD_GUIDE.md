# Electron UI - Build & Deployment Guide

## Development Setup

### Prerequisites
- Node.js 18+ 
- npm or yarn
- Python 3.10+ (for backend scheduler)
- Visual C++ Build Tools (Windows)

### Installation

```bash
# Install dependencies
npm install

# Start development server (React + Electron in parallel)
npm run dev

# Or run them separately:
npm start                    # React dev server on :3000
npm run electron             # Electron window (requires React to be running)
```

## Building

### Development Build
```bash
# Build React application
npm run build

# Package executable
npm run electron .
```

### Production Build (PyInstaller)

For the complete platform with Python backend:

```powershell
# Build scheduler executable
pyinstaller run_scheduler.spec --noconfirm

# Build main executable
pyinstaller OSINT.spec --noconfirm

# Output: dist\OSINT\OSINT.exe and dist\OSINT\run_scheduler.exe
```

### Building with Electron Builder

```bash
# Install electron-builder
npm install --save-dev electron-builder

# Create Windows installer
npm run build:win

# Create macOS app
npm run build:mac

# Create Linux packages
npm run build:linux
```

## Electron Main Process (electron/main.js)

The main process handles:
- Window creation and management
- IPC communication with React
- Python subprocess management (scheduler)
- SQLite database operations
- File operations and media serving

### IPC Handlers

All IPC handlers are exposed via `window.api` in React:

```javascript
// Targets
window.api.addTarget({ platform, username, interval })
window.api.getTargets()
window.api.deleteTarget(id)

// Analysis
window.api.getProfile(targetId)
window.api.getPosts(targetId)
window.api.getFollowers(targetId, limit)
window.api.getComments(shortcode, cursor)

// Scheduler
window.api.runScheduler()
window.api.stopScheduler()
window.api.fetchPosts(targetId)

// Premium Features
window.api.getInsights(targetId)
window.api.analyzeSentiment(targetId)
window.api.getCreditsBalance(userId)
window.api.grantCredits({ userId, credits, cents, stripeSessionId })

// Tools
window.api.storyViewer(username)
window.api.postViewer(username, postId)
window.api.hashtagGenerator(seedText)
window.api.generateSeoPages(targets)

// Settings
window.api.saveSettings(settingsObject)
window.api.loadSettings()
```

## Database

SQLite database (`osint.db`) is used for data storage.

### Key Tables
- `targets` - Tracked usernames
- `profile_snapshots` - Historical profile data
- `posts`, `comments` - Collected content
- `users`, `purchases` - Credit system
- `insights` - AI analysis results
- `sentiment_analysis` - Sentiment scoring data
- `app_settings` - User settings

### Auto-migration

The database schema is auto-initialized on first run via `schema.sql`.

## Architecture

### React Components (src/)

```
src/
├── App.jsx              # Main layout with routing
├── context/
│   └── AuthContext.jsx  # User authentication state
├── pages/
│   ├── Dashboard.jsx
│   ├── Profile.jsx
│   ├── PostGrid.jsx
│   ├── SignIn.jsx       # User login
│   ├── Insights.jsx     # AI analysis
│   ├── Sentiment.jsx    # Sentiment analysis
│   ├── CheckoutPage.jsx # Payment/credits
│   ├── FreeTools.jsx    # Public tools
│   └── Settings.jsx     # App settings
└── styles/              # CSS files
```

### Electron Layer (electron/)

```
electron/
├── main.js       # Main process + IPC handlers
├── preload.js    # API bridge to React
├── instagram.js  # Instagram integration
├── comments.js   # Comment fetching
└── stories.js    # Story downloading
```

### Backend (Python)

```
├── features.py        # AI analysis modules
├── run_scheduler.py   # Scheduler CLI
├── adapters/          # Platform adapters
├── analysis_*.py      # Analysis modules
├── db.py              # Database helpers
└── schema.sql         # Database schema
```

## Deployment

### Windows (Standalone EXE)

1. Build with PyInstaller
2. Distribute `OSINT.exe` and `run_scheduler.exe`
3. Users run `OSINT.exe` to start the UI
4. Database and settings stored locally

### npm Package

```bash
npm publish

# Users install with:
npm install osint-platform
```

### GitHub Releases

```bash
# Tag a release
git tag v0.1.1
git push origin v0.1.1

# GitHub Actions builds and uploads artifacts
```

## Development Tips

### Hot Reload
- React automatically hot-reloads on file changes
- Electron requires manual reload: Ctrl+R or menu

### Debugging

```javascript
// In React:
console.log('Debug message')
window.api.methodName().then(result => console.log(result))

// In Electron main process:
console.log('Main process message')

// View logs:
// Dev Console: Ctrl+Shift+I
// Console tab shows React + Electron logs
```

### Performance

- UI state in React context (`AuthContext`)
- Heavy operations in Electron main process (IPC)
- Database queries use async/await
- Python subprocess runs separately, doesn't block UI

## Troubleshooting

### "Cannot find module" errors
```bash
npm install
npm run build
```

### React dev server not starting
```bash
# Clear node_modules and reinstall
rm -r node_modules package-lock.json
npm install
npm start
```

### Database lock errors
- Ensure only one app instance is running
- Close any other database connections

### Python subprocess crashes
- Check console for error messages
- Ensure Python 3.10+ is installed
- Run preflight check: `python run_scheduler.py --help`

## Next Steps

1. Add more platform adapters
2. Machine learning-based clustering
3. Real-time dashboard updates
4. Cloud deployment options
5. Mobile app (React Native)
