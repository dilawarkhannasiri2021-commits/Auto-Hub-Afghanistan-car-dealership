'use strict';

/**
 * AutoHub Afghanistan — Electron main process.
 *
 * Spawns Django via `python manage.py runwaitress` on 127.0.0.1:8765,
 * shows a splash while it starts, then opens a frameless native window.
 */

const { app, BrowserWindow, dialog, shell, Menu } = require('electron');
const path = require('path');
const { spawn } = require('child_process');
const http = require('http');
const fs = require('fs');

const PORT = 8765;
const HOST = '127.0.0.1';
const APP_URL = `http://${HOST}:${PORT}`;

let mainWindow = null;
let djangoProcess = null;
let isQuitting = false;

// ── Find paths ─────────────────────────────────────────────────────────────

function getDjangoAppPath() {
  return app.isPackaged
    ? path.join(process.resourcesPath, 'django_app')
    : path.join(__dirname, '..', '..');
}

function getPythonPath(djangoPath) {
  const candidates = [
    path.join(djangoPath, 'venv', 'Scripts', 'python.exe'),
    path.join(djangoPath, 'venv', 'bin', 'python'),
    path.join(djangoPath, '.venv', 'Scripts', 'python.exe'),
    path.join(djangoPath, '.venv', 'bin', 'python'),
  ];
  for (const p of candidates) {
    if (fs.existsSync(p)) return p;
  }
  return process.platform === 'win32' ? 'python' : 'python3';
}

// ── Django startup ─────────────────────────────────────────────────────────

async function runMigrations(pythonPath, djangoPath) {
  return new Promise(resolve => {
    const proc = spawn(pythonPath, [path.join(djangoPath, 'manage.py'), 'migrate', '--run-syncdb'], {
      cwd: djangoPath,
      env: { ...process.env, AUTOHUB_DEBUG: 'False', DJANGO_SETTINGS_MODULE: 'autohub.settings' },
    });
    proc.on('close', resolve);
    proc.on('error', resolve);
  });
}

async function startDjango() {
  const djangoPath = getDjangoAppPath();
  const pythonPath = getPythonPath(djangoPath);

  await runMigrations(pythonPath, djangoPath);

  djangoProcess = spawn(
    pythonPath,
    [path.join(djangoPath, 'manage.py'), 'runwaitress', '--host', HOST, '--port', String(PORT)],
    {
      cwd: djangoPath,
      env: { ...process.env, AUTOHUB_DEBUG: 'False', DJANGO_SETTINGS_MODULE: 'autohub.settings', PYTHONUNBUFFERED: '1' },
    }
  );

  djangoProcess.stdout.on('data', d => console.log('[Django]', d.toString().trim()));
  djangoProcess.stderr.on('data', d => { const m = d.toString().trim(); if (m) console.error('[Django]', m); });

  djangoProcess.on('error', err => {
    if (!isQuitting) {
      dialog.showErrorBox('AutoHub: Python Not Found',
        `Could not start the server.\n\nError: ${err.message}\n\nEnsure Python 3.10+ and requirements.txt packages are installed.`);
      app.quit();
    }
  });
}

// ── Poll until ready ───────────────────────────────────────────────────────

function waitForDjango(maxAttempts = 40, intervalMs = 500) {
  return new Promise((resolve, reject) => {
    let attempts = 0;
    const check = () => {
      http.get(APP_URL, () => resolve())
        .on('error', () => {
          if (++attempts >= maxAttempts) reject(new Error('Server did not start in time.'));
          else setTimeout(check, intervalMs);
        });
    };
    setTimeout(check, 1500);
  });
}

// ── Windows ────────────────────────────────────────────────────────────────

function createSplash() {
  const w = new BrowserWindow({
    width: 420, height: 280, frame: false, resizable: false, center: true,
    backgroundColor: '#14171c', webPreferences: { nodeIntegration: false },
  });
  w.loadFile(path.join(__dirname, 'splash.html'));
  return w;
}

function createMainWindow() {
  mainWindow = new BrowserWindow({
    width: 1280, height: 800, minWidth: 900, minHeight: 600,
    title: 'AutoHub Afghanistan',
    icon: path.join(__dirname, 'assets', 'icon.ico'),
    backgroundColor: '#14171c',
    show: false,
    webPreferences: { nodeIntegration: false, contextIsolation: true },
  });

  Menu.setApplicationMenu(null);
  mainWindow.loadURL(APP_URL);
  mainWindow.once('ready-to-show', () => { mainWindow.show(); mainWindow.maximize(); });

  mainWindow.webContents.setWindowOpenHandler(({ url }) => {
    if (!url.startsWith(APP_URL)) { shell.openExternal(url); return { action: 'deny' }; }
    return { action: 'allow' };
  });

  mainWindow.on('closed', () => { mainWindow = null; });
}

// ── Lifecycle ──────────────────────────────────────────────────────────────

app.whenReady().then(async () => {
  const splash = createSplash();
  try {
    await startDjango();
    await waitForDjango();
    createMainWindow();
    splash.destroy();
  } catch (err) {
    splash.destroy();
    dialog.showErrorBox('AutoHub: Startup Failed', `${err.message}\n\nCheck Python and dependencies.`);
    app.quit();
  }
});

app.on('window-all-closed', () => {
  isQuitting = true;
  if (djangoProcess) djangoProcess.kill('SIGTERM');
  if (process.platform !== 'darwin') app.quit();
});

app.on('before-quit', () => {
  isQuitting = true;
  if (djangoProcess) djangoProcess.kill('SIGTERM');
});

app.on('activate', () => {
  if (!mainWindow && !isQuitting) createMainWindow();
});
