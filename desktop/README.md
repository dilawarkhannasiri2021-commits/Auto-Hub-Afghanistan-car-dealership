# AutoHub Afghanistan — Desktop Packaging

This folder contains the Electron shell that wraps the Django web app
into a native desktop application (double-click to open, no browser needed).

## How it works

1. User double-clicks AutoHub Afghanistan.exe
2. A splash screen appears while the app starts
3. Electron spawns Python (Waitress WSGI server) running Django on localhost:8765
4. Once Django responds, the splash closes and the main window opens
5. Staff use the app normally — it looks and feels like a native desktop app
6. When the window closes, the Python server is killed cleanly

## Prerequisites (development / building)

- Node.js 18+ (https://nodejs.org)
- Python 3.10+ with all requirements installed:
  `pip install -r ../requirements.txt`
  `pip install waitress`
- Electron dependencies:
  `cd desktop && npm install`

## Run in development (without building an installer)

```bash
# Terminal 1 — this is optional, Electron will start Django automatically
# but you can test Django standalone first:
cd ..
python manage.py runserver

# Terminal 2 — start Electron pointing at the Django app
cd desktop
npm start
```

## Build Windows installer (.exe)

```bash
cd desktop
npm install
npm run build
```

Output: `desktop/dist/AutoHub Afghanistan Setup 1.0.0.exe`

Install it like any Windows program. It creates:
- Desktop shortcut
- Start Menu entry
- Add/Remove Programs entry

## Build portable (no install needed)

```bash
npm run build-portable
```

Output: `desktop/dist/AutoHub-Afghanistan-Portable.exe`
Single file — copy to USB, run anywhere with Python installed.

## Assets needed before building

Place these in `desktop/src/assets/`:
- `icon.ico` — 256x256 Windows icon (the AH brand mark)
- `header.bmp` — 150x57px installer header image (optional)

The app will build without them (Electron uses a default icon),
but it won't look professional without them.

## Python bundling note

For a fully self-contained install (no Python required on target PC),
use PyInstaller to bundle the Django app first, then point Electron
at the bundled executable instead of Python. The `getPythonPath()`
function in `src/main.js` already supports this — just place the
PyInstaller output at `venv/Scripts/python.exe` relative to the app.

The simpler approach (recommended for internal dealership use) is to
install Python + pip + requirements once on the target PC, then just
copy the project folder — takes 5 minutes and gives you full Python
for future updates without rebuilding the installer.
