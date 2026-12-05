// Rob Run Toolkit: a desktop window around the Keep or Drop page and the other Rob Run tools.
// Everything is local HTML. The app reads no game files or memory and never touches the game
// process (Rob Run uses Easy Anti-Cheat): all data is typed in by the player.
const { app, BrowserWindow, Menu, shell, ipcMain, dialog, net } = require('electron');
const path = require('path');
const fs = require('fs');

const HOME = path.join(__dirname, 'web', 'item-catalog', 'keep-or-drop.html');
const STATE_FILE = () => path.join(app.getPath('userData'), 'window-state.json');

ipcMain.on('app-version', (e) => { e.returnValue = app.getVersion(); });

function loadState() {
  try { return JSON.parse(fs.readFileSync(STATE_FILE(), 'utf8')); } catch { return { width: 1400, height: 900 }; }
}
function saveState(win) {
  try {
    const s = { ...win.getNormalBounds(), maximized: win.isMaximized() };
    fs.writeFileSync(STATE_FILE(), JSON.stringify(s));
  } catch { /* not important */ }
}

const isWeb = (url) => /^https?:/i.test(url);

function createWindow() {
  const st = loadState();
  const win = new BrowserWindow({
    x: st.x, y: st.y, width: st.width || 1400, height: st.height || 900,
    minWidth: 900, minHeight: 600,
    title: 'Rob Run Toolkit',
    backgroundColor: '#141413',
    autoHideMenuBar: true,
    icon: path.join(__dirname, 'build', 'icon.png'),
    webPreferences: {
      preload: path.join(__dirname, 'preload.js'),
      contextIsolation: true,
      nodeIntegration: false,
      sandbox: true,
      spellcheck: false,
    },
  });
  if (st.maximized) win.maximize();
  win.on('close', () => saveState(win));

  const wc = win.webContents;
  // Web links (wiki, robrun.info, sources) open in the normal browser, not inside the app.
  wc.setWindowOpenHandler(({ url }) => {
    if (isWeb(url)) shell.openExternal(url);
    return { action: 'deny' };
  });
  wc.on('will-navigate', (e, url) => { if (isWeb(url)) { e.preventDefault(); shell.openExternal(url); } });
  wc.on('will-frame-navigate', (e) => {
    if (!e.isMainFrame && isWeb(e.url)) { e.preventDefault(); shell.openExternal(e.url); }
  });

  win.loadFile(HOME);
  return win;
}

function buildMenu() {
  const isMac = process.platform === 'darwin';
  const template = [
    ...(isMac ? [{ role: 'appMenu' }] : []),
    { label: 'File', submenu: [isMac ? { role: 'close' } : { role: 'quit' }] },
    { label: 'View', submenu: [
      { label: 'Home (Keep or Drop)', accelerator: 'CmdOrCtrl+H', click: (_, w) => w && w.loadFile(HOME) },
      { role: 'reload' }, { type: 'separator' },
      { role: 'resetZoom' }, { role: 'zoomIn' }, { role: 'zoomOut' }, { type: 'separator' },
      { role: 'togglefullscreen' }, { role: 'toggleDevTools' },
    ] },
    { label: 'Help', submenu: [
      { label: 'Project page and downloads', click: () => shell.openExternal('https://github.com/tcourts/rob-run/releases') },
      { label: 'Check for updates', click: () => checkUpdates(true) },
      { label: 'About', click: () => dialog.showMessageBox({ type: 'info', title: 'Rob Run Toolkit',
        message: `Rob Run Toolkit ${app.getVersion()}`,
        detail: 'Fan-made planning tools for Rob Run. Not affiliated with the game\'s developers.\n\nItem names, prices and pictures come from community sources (robrun.info, robrunwiki.com, wikily.gg). Everything you enter is saved on this computer only. Use the Checklist\'s Backup box to move your progress to another computer or browser.' }) },
    ] },
  ];
  Menu.setApplicationMenu(Menu.buildFromTemplate(template));
}

// Auto-update from GitHub Releases. Works for the Windows installer; the unsigned Mac build
// can't self-update, so Mac users get a "new version" prompt with the download link instead.
async function checkUpdates(manual) {
  if (!app.isPackaged) return;
  try {
    if (process.platform === 'darwin') {
      const res = await net.fetch('https://api.github.com/repos/tcourts/rob-run/releases/latest');
      const v = res.ok ? String((await res.json()).tag_name || '').replace(/^v/, '') : '';
      if (v && v !== app.getVersion()) {
        const { response } = await dialog.showMessageBox({ type: 'info', buttons: ['Download', 'Later'],
          message: `Rob Run Toolkit ${v} is available.` });
        if (response === 0) shell.openExternal('https://github.com/tcourts/rob-run/releases/latest');
      } else if (manual) dialog.showMessageBox({ message: 'You have the latest version.' });
      return;
    }
    const { autoUpdater } = require('electron-updater');
    autoUpdater.on('update-downloaded', async (info) => {
      const { response } = await dialog.showMessageBox({ type: 'info', buttons: ['Restart now', 'Later'],
        message: `Rob Run Toolkit ${info.version} is ready.`, detail: 'Restart to update. Your saved progress is kept.' });
      if (response === 0) autoUpdater.quitAndInstall();
    });
    const r = await autoUpdater.checkForUpdates();
    if (manual && !(r && r.isUpdateAvailable)) dialog.showMessageBox({ message: 'You have the latest version.' });
  } catch (err) {
    if (manual) dialog.showMessageBox({ type: 'warning', message: 'Could not check for updates.', detail: String(err && err.message || err) });
  }
}

if (!app.requestSingleInstanceLock()) {
  app.quit();
} else {
  app.on('second-instance', () => {
    const w = BrowserWindow.getAllWindows()[0];
    if (w) { if (w.isMinimized()) w.restore(); w.focus(); }
  });
  app.whenReady().then(() => {
    buildMenu();
    createWindow();
    setTimeout(() => checkUpdates(false), 5000);
    app.on('activate', () => { if (BrowserWindow.getAllWindows().length === 0) createWindow(); });
  });
  app.on('window-all-closed', () => { if (process.platform !== 'darwin') app.quit(); });
}
