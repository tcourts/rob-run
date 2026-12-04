// Lets the pages know they are running inside the desktop app (Keep or Drop shows its Tools tab).
const { contextBridge, ipcRenderer } = require('electron');
contextBridge.exposeInMainWorld('robrunApp', {
  version: ipcRenderer.sendSync('app-version'),
});
