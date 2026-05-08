# Project Agents

This repository contains a small Windows desktop app that reads CSV or Excel data and draws quick graphs.

## Default Agent Guidance

- Keep the app usable without a heavy runtime.
- Prefer Python standard library modules unless a dependency clearly improves packaging.
- Preserve the documentation structure under `docs/`.
- Keep build steps simple for Windows users.

## Common Commands

```powershell
& "$env:LOCALAPPDATA\Programs\Python\Python314\python.exe" src\graph_maker\app.py
.\scripts\build_exe.ps1
```

