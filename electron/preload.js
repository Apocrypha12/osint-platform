console.log('✅ PRELOAD LOADED');

const { contextBridge, ipcRenderer } = require('electron');

contextBridge.exposeInMainWorld('api', {
  addTarget: (payload) => ipcRenderer.invoke('add-target', payload),
  getTargets: () => ipcRenderer.invoke('get-targets'),
  deleteTarget: (id) => ipcRenderer.invoke('delete-target', id),
});
