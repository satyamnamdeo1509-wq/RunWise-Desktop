# RunWise Desktop — Short Project Explanation

**Problem:** Recreational runners may not recognize large increases in training workload.

**Solution:** A local desktop app that captures running distance, duration and RPE; calculates pace and load; summarizes weekly changes; and provides a transparent recovery suggestion based on user-entered wellness data.

**Technology:** Python (core logic), Tkinter/ttk (desktop UI), SQLite (offline database), Tk Canvas (weekly charts), PyInstaller (local macOS `.app` packaging).

**Inputs:** Date, distance, duration, perceived exertion (1–10), optional sleep/soreness/energy, and runner goals.

**Outputs:** Activity history, pace, session-RPE load, weekly load warnings, readiness index, progress charts, goals, CSV/HTML exports.

**Originality:** Turns running logs into interpretable training and recovery guidance. Does *not* claim clinical injury predictions or a trained ML model.
