# Architecture

The app is a compact Tkinter desktop application.

## Flow

1. User selects a `.csv` or `.xlsx` file.
2. The file reader loads tabular rows.
3. The UI lets the user choose X and multiple Y columns plus a chart type.
4. The user can optionally choose one selected Y column for the right-side axis.
5. The user can set X row range and Y-axis min/max values.
6. The canvas renderer draws a clipped line or bar chart inside the plot area.
7. The user can export the chart as a JPG file.

## Modules

- `src/graph_maker/app.py`: Tkinter application shell and UI wiring.
- `src/graph_maker/data_loader.py`: CSV and simple Excel workbook loading.
- `src/graph_maker/chart_canvas.py`: Multi-series canvas chart rendering, dual-axis support, scale handling, clipping, and JPG export.

## Packaging

`scripts/build_exe.ps1` installs PyInstaller if needed and creates a single-file executable in `dist/`.
