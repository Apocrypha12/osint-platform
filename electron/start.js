// Starts the app as osint-platform.exe instead of electron.exe, so closing every
// "electron.exe" (as other Electron projects on this computer do) leaves it running.
const fs = require('fs');
const path = require('path');
const { spawn } = require('child_process');

function ownExecutable(electronPath) {
  if (process.platform !== 'win32') return electronPath;
  const own = path.join(path.dirname(electronPath), 'osint-platform.exe');
  try {
    // Made again each time, so an Electron update is picked up.
    fs.rmSync(own, { force: true });
    fs.linkSync(electronPath, own);
  } catch (err) {
    // The app is already open, so its file is in use: the existing one is fine.
    if (!fs.existsSync(own)) fs.copyFileSync(electronPath, own);
  }
  return own;
}

const child = spawn(ownExecutable(require('electron')), [path.join(__dirname, '..'), ...process.argv.slice(2)], {
  stdio: 'inherit',
  windowsHide: false,
});
child.on('close', (code) => process.exit(code === null ? 1 : code));
for (const signal of ['SIGINT', 'SIGTERM']) {
  process.on(signal, () => { if (!child.killed) child.kill(signal); });
}
