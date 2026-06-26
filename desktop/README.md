# Ultimate AI Agent - Desktop App

## Build a Desktop App (Inspired by OpenJarvis)

### Option 1: Tauri (Recommended - Small, Fast)

Tauri creates a native desktop app that's much smaller than Electron.

#### Prerequisites
```bash
# Install Rust
curl --proto '=https' --tlsv1.2 -sSf https://sh.rustup.rs | sh

# Install Tauri CLI
cargo install tauri-cli
```

#### Create Tauri Project
```bash
# Initialize Tauri in your project
cargo tauri init
```

#### Configure `tauri.conf.json`
```json
{
  "build": {
    "distDir": "../ui",
    "devPath": "http://localhost:8000"
  },
  "package": {
    "productName": "Ultimate AI Agent",
    "version": "1.0.0"
  },
  "tauri": {
    "bundle": {
      "active": true,
      "identifier": "com.ultimate-agent",
      "icon": ["icons/icon.png"]
    },
    "windows": [
      {
        "title": "Ultimate AI Agent",
        "width": 1200,
        "height": 800,
        "resizable": true,
        "fullscreen": false
      }
    ]
  }
}
```

#### Build
```bash
cargo tauri build
```

This creates:
- Windows: `.msi` installer
- macOS: `.dmg` installer
- Linux: `.deb` or `.AppImage`

---

### Option 2: Electron (Larger, More Features)

```bash
# Install Electron
npm install electron --save-dev

# Create main.js
cat > main.js << 'EOF'
const { app, BrowserWindow } = require('electron')

function createWindow() {
    const win = new BrowserWindow({
        width: 1200,
        height: 800,
        webPreferences: {
            nodeIntegration: true
        }
    })
    
    win.loadURL('http://localhost:8000')
}

app.whenReady().then(createWindow)
EOF

# Add to package.json
{
  "main": "main.js",
  "scripts": {
    "start": "electron ."
  }
}

# Run
npm start
```

---

### Option 3: Neutralinojs (Lightweight Alternative)

```bash
# Install
npm install -g @nicepkg/neutralino

# Create project
neu create ultimate-agent-desktop

# Run
neu run
```

---

## Quick Start (Simplest)

If you just want a desktop shortcut:

### Windows
1. Create shortcut to `http://localhost:8000`
2. Right-click → Properties → Change Icon

### macOS
```bash
# Create .app
cat > ~/Desktop/UltimateAgent.command << 'EOF'
#!/bin/bash
open http://localhost:8000
EOF
chmod +x ~/Desktop/UltimateAgent.command
```

### Linux
```bash
# Create .desktop file
cat > ~/.local/share/applications/ultimate-agent.desktop << 'EOF'
[Desktop Entry]
Name=Ultimate AI Agent
Exec=xdg-open http://localhost:8000
Icon=utilities-terminal
Type=Application
EOF
```

---

## Future: Full Desktop App

For a full native desktop app with:
- System tray icon
- Offline support
- Native notifications
- Auto-updates

Use **Tauri** (recommended) or **Electron**.
