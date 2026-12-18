# RunWise Desktop — macOS Application (Apple Silicon M5)

**RunWise – Personal Running Load and Injury Risk Tracker** is a **real desktop application** that opens in its own window. It uses **Python, Tkinter/ttk, SQLite, and custom Canvas charts**, instead of Streamlit or a browser. It contains an optional Mac-local build script that packages the source as a clickable **`RunWiseDesktop.app`** using PyInstaller.

**Developer:** Satyam Namdeo · B.Tech Computer Science Engineering · 7th Semester  
**College:** Bhilai Institute of Technology, Raipur  
**LinkedIn:** https://www.linkedin.com/in/satyam-namdeo-499175308

> **Scope:** Educational rule-based running-load and recovery guidance. This is **not** a validated injury prediction model, medical diagnostic tool, or trained ML application.

## What works

| Page | Functionality |
|---|---|
| Dashboard | Latest recorded week's distance, sessions, load, RPE and readiness; lifetime totals, active-week streak, training explanations, two charts |
| Training Insights | Weekly distance and session-RPE load graphs; weekly summary table; aggregate records and pace |
| Add Run | Date, distance, duration, RPE and notes; live pace/load preview; save/edit |
| Recovery | Sleep, soreness and energy; transparent 0–100 readiness formula, with component breakdown; 7-day freshness rule |
| Goals & Profile | Runner name, experience level, weekly distance target, 5K target and progress |
| History | View, edit and delete sessions with automatic SQLite backups before changes |
| Reports | Export runs/wellness CSV and an HTML summary; safe validated CSV import with duplicate avoidance and automatic backup; backups |
| Workspaces | Separate **My running data** and **Demo workspace**; safe reset of demo only |
| V3 migration | Import an existing V3 `runwise.db` into an **empty** personal desktop database, without modifying the V3 source |

[Watch the 27-second RunWise Desktop demo](docs/runwise-desktop-demo.mp4) · A walkthrough of the demo dashboard, run logging, history, and recovery check-in. No personal running data is shown.

![RunWise Desktop interface preview](docs/desktop_preview.png)

## Install and run on your MacBook Air M5

The source targets macOS on Apple Silicon and needs Python 3.10+ with Tkinter. Open Terminal in the extracted source folder or in your local checkout:

```zsh
chmod +x setup_mac.sh run_desktop.sh build_mac_app.sh START_RUNWISE_DESKTOP.command
./setup_mac.sh
```

**Preview the desktop application** (it will open as a window, not in Chrome):

```zsh
./run_desktop.sh
```

**Build a standalone macOS app** (run after closing the preview window):

```zsh
./build_mac_app.sh
```

This step installs **PyInstaller** in the project virtual environment and builds `dist/RunWiseDesktop.app` **on your Mac**. The script then opens it. In Finder you can drag that `.app` to **Applications** and launch it in the future by double-clicking the icon. You will not need to open Terminal to run the built app. Building requires internet access once for PyInstaller; normal daily usage works offline.

**Note:** This repository contains the source code and the build script, **not a precompiled signed macOS `.app`**. A macOS binary must be built on macOS, and this build is not Apple Developer notarized. Your Mac may show a first-launch security prompt for a locally built app; use macOS's documented **System Settings → Privacy & Security → Open Anyway** only if you trust this source and built it yourself. Never blindly disable Gatekeeper.

### If setup says Tkinter is missing

For Homebrew Python 3.11:

```zsh
brew install python@3.11 python-tk@3.11
```

Then rerun `./setup_mac.sh`. Python from [python.org](https://www.python.org/downloads/macos/) is an alternative that usually bundles a compatible Tcl/Tk. This version requires **Python 3.10+**.

### Demo

1. Choose **Demo workspace** in the sidebar.
2. Click **Load/reset demo runs**.
3. Dashboard should show last recorded week's **26 km** versus **18 km** the week before: **+44.4% distance**.
4. Training load will show a separate weekly percentage change using **duration × RPE** (not the same percentage as distance).
5. Review the training warning, the **Readiness** page, goal progress and weekly charts.
6. Switch back to **My running data** to record personal sessions; demo never modifies personal data.

### Import your existing V3 data (optional)

1. Keep your existing project at `~/PROJECT/RunWiseV3` unchanged.
2. Open the desktop app and choose **My running data**.
3. If you have no personal Desktop runs yet, open **Reports → Import existing V3 database**.
4. Select `~/PROJECT/RunWiseV3/runwise.db`.
5. Read the confirmation and import. If your Desktop database already contains sessions, the app **refuses to replace it**; instead you can export/import selected runs with CSV.

The desktop app's data is **not** stored inside the `.app` or in your project source folder. It lives here:

```text
~/Library/Application Support/RunWiseDesktop/runwise.db
~/Library/Application Support/RunWiseDesktop/runwise_demo.db
~/Library/Application Support/RunWiseDesktop/backups/
```

This design keeps data intact when you upgrade or rebuild the desktop app. For privacy, don't commit these databases to GitHub.

## Formulas

- Pace (min/km) = duration (minutes) / distance (km)
- Session-RPE training load (AU) = duration (minutes) × RPE (1–10)
- Weekly load (AU) = sum of recorded session-RPE loads in a Monday–Sunday calendar week
- Percentage change = (current week − previous calendar week) / previous calendar week × 100, if previous > 0
- Readiness index: transparent heuristic from baseline, sleep, energy, soreness, recent RPE and recent load change. Not a validated injury risk probability.
- Empty weeks are retained for comparisons; 0-baseline percentages show as unavailable instead of infinity.

## Source structure

```text
RunWiseDesktop/
├── launch.py                      # Desktop entrypoint
├── runwise_desktop/
│   ├── core.py                    # Pace, workload, readiness, trends
│   ├── storage.py                 # SQLite + backups + CSV + V3 migration
│   └── ui.py                      # Native desktop pages and charts
├── tests/                         # Automated checks
├── setup_mac.sh                   # Python/Tk setup & verification
├── run_desktop.sh                 # Preview desktop window
├── START_RUNWISE_DESKTOP.command  # Double-click preview after setup
├── build_mac_app.sh               # Create .app locally with PyInstaller
└── requirements.txt               # Runtime needs no pip dependencies
```

### Automated tests

```zsh
.venv/bin/python -m unittest discover -s tests -v
```

The tests cover calculation accuracy, 18 → 26 km demo data, readiness, edit/delete, SQLite backups, CSV validation, database separation and V3 migration. The **macOS `.app` build must be tested on your own Mac**, because it cannot be compiled or notarized on the Linux build machine used to prepare this source package.

## Current limitations

No GPS, live wearable connection, cloud sync, user authentication, predictive ML, or iPhone app. This is **macOS desktop first**. The Mac UI is Tk/ttk, not SwiftUI; however, the PyInstaller output is a normal double-clickable `.app` bundle. It is intended for a local college/project demonstration.

© 2026 RunWise • Satyam Namdeo · BIT Raipur
