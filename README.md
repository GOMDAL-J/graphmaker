# CSV / Excel Graph Maker

A small Windows desktop app that opens CSV or Excel files and creates line or bar graphs.

## Features

- Choose one X column.
- Choose one or more Y columns.
- Draw line or bar charts.
- Choose which selected Y column uses the right-side Y axis.
- Control X and Y axis bounds after drawing in an Excel-style Format Axis dialog.
- Export the graph as JPG.

## Run The App

```powershell
& "$env:LOCALAPPDATA\Programs\Python\Python314\python.exe" src\graph_maker\app.py
```

## Build An EXE

```powershell
.\scripts\build_exe.ps1
```

The default executable will be created at:

```text
dist\GraphMaker.exe
```

## Supported Files

- `.csv`
- `.xlsx` files with ordinary cell values

The built-in Excel reader is intentionally lightweight. For complex Excel files with formulas, merged cells, or unusual formatting, save the sheet as CSV first.
