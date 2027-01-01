console.log('🔍 [PRELOAD] Script is executing!');

try {
  console.log('🔍 [PRELOAD] Requiring electron modules...');
  const { contextBridge, ipcRenderer } = require('electron');

  console.log('🔍 [PRELOAD] Exposing API via contextBridge...');
  contextBridge.exposeInMainWorld('api', {
    // Target management
    getTargets: () => ipcRenderer.invoke('get-targets'),
    addTarget: (platform, username, interval) =>
      ipcRenderer.invoke('add-target', platform, username, interval),
    removeTarget: (targetId) => ipcRenderer.invoke('remove-target', targetId),

    // Data fetching
    getStats: () => ipcRenderer.invoke('get-stats'),
    getProfile: (targetId) => ipcRenderer.invoke('get-profile', targetId),
    getPosts: (targetId, limit) => ipcRenderer.invoke('get-posts', targetId, limit),
    getFollowers: (targetId, limit) =>
      ipcRenderer.invoke('get-followers', targetId, limit),

    // Scheduler control
    runScheduler: (args) => ipcRenderer.invoke('run-scheduler', args),
    stopScheduler: () => ipcRenderer.invoke('stop-scheduler'),

    // Events
    onSchedulerOutput: (callback) => ipcRenderer.on('scheduler-output', callback),
    onSchedulerError: (callback) => ipcRenderer.on('scheduler-error', callback),
  });

  console.log('✅ Preload script loaded - IPC API exposed');
} catch (error) {
  console.error('❌ Preload script error:', error);
  console.log('Running outside Electron context - IPC unavailable');
}
