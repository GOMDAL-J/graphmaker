from __future__ import annotations

import sys
from pathlib import Path
from tkinter import BOTH, END, EXTENDED, LEFT, RIGHT, TOP, Button, Canvas, Entry, Frame, IntVar, Label, Listbox, Radiobutton, StringVar, Tk, Toplevel, filedialog, messagebox, ttk

if __package__ in {None, ""}:
    sys.path.append(str(Path(__file__).resolve().parents[1]))

from graph_maker.chart_canvas import ChartCanvas, ChartScale, ChartSeries
from graph_maker.data_loader import DataLoadError, TableData, load_table, numeric_values


class GraphMakerApp:
    def __init__(self) -> None:
        self.root = Tk()
        self.root.title("CSV / Excel Graph Maker")
        self.root.geometry("980x680")
        self.root.minsize(820, 560)

        self.table: TableData | None = None
        self.current_file = StringVar(value="No file selected")
        self.x_column = StringVar()
        self.chart_type = StringVar(value="line")
        self.right_axis_column = StringVar(value="None")
        self.x_start = StringVar()
        self.x_end = StringVar()
        self.left_min = StringVar()
        self.left_max = StringVar()
        self.right_min = StringVar()
        self.right_max = StringVar()
        self.x_min_auto = IntVar(value=1)
        self.x_max_auto = IntVar(value=1)
        self.left_min_auto = IntVar(value=1)
        self.left_max_auto = IntVar(value=1)
        self.right_min_auto = IntVar(value=1)
        self.right_max_auto = IntVar(value=1)
        self.status = StringVar(value="Open a CSV or Excel file to begin.")

        self._build_ui()

    def run(self) -> None:
        self.root.mainloop()

    def _build_ui(self) -> None:
        self.root.configure(bg="#ece7dc")

        header = Frame(self.root, bg="#1f2933", padx=18, pady=14)
        header.pack(side=TOP, fill="x")
        Label(header, text="CSV / Excel Graph Maker", fg="#fffdf8", bg="#1f2933", font=("Segoe UI", 18, "bold")).pack(side=LEFT)
        Button(header, text="Open File", command=self.open_file, padx=14, pady=7).pack(side=RIGHT)

        controls = Frame(self.root, bg="#ece7dc", padx=18, pady=12)
        controls.pack(side=TOP, fill="x")

        Label(controls, textvariable=self.current_file, bg="#ece7dc", fg="#374151", font=("Segoe UI", 10)).pack(side=TOP, anchor="w", pady=(0, 10))

        row = Frame(controls, bg="#ece7dc")
        row.pack(side=TOP, fill="x")

        self.x_select = self._combo_group(row, "X column", self.x_column)
        self.chart_select = self._combo_group(row, "Chart type", self.chart_type, values=["line", "bar"])
        self.right_axis_select = self._combo_group(row, "Right Y axis", self.right_axis_column, values=["None"])
        Button(row, text="Draw Graph", command=self.draw_chart, padx=12, pady=6).pack(side=LEFT, padx=(0, 8))
        Button(row, text="Axis Settings...", command=self.open_axis_settings, padx=12, pady=6).pack(side=LEFT, padx=(0, 8))
        Button(row, text="Export JPG", command=self.export_jpg, padx=12, pady=6).pack(side=LEFT)

        selector_row = Frame(controls, bg="#ece7dc")
        selector_row.pack(side=TOP, fill="x", pady=(12, 0))
        y_group = Frame(selector_row, bg="#ece7dc")
        y_group.pack(side=LEFT, padx=(0, 18))
        Label(y_group, text="Y columns", bg="#ece7dc", fg="#1f2933", font=("Segoe UI", 9, "bold")).pack(anchor="w")
        self.y_list = Listbox(y_group, selectmode=EXTENDED, height=5, width=26, exportselection=False)
        self.y_list.pack(anchor="w")
        self.y_list.bind("<<ListboxSelect>>", lambda _event: self._sync_right_axis_options())

        scale_summary = Frame(selector_row, bg="#ece7dc")
        scale_summary.pack(side=LEFT, fill="x", expand=True)
        Label(scale_summary, text="Axis settings", bg="#ece7dc", fg="#1f2933", font=("Segoe UI", 9, "bold")).pack(anchor="w")
        Label(
            scale_summary,
            text="Open Axis Settings to use Excel-style Auto or Fixed bounds.",
            bg="#ece7dc",
            fg="#4b5563",
            font=("Segoe UI", 10),
        ).pack(anchor="w", pady=(4, 0))

        canvas_frame = Frame(self.root, bg="#ece7dc", padx=18, pady=8)
        canvas_frame.pack(fill=BOTH, expand=True)
        self.canvas = Canvas(canvas_frame, bg="#f7f5ef", highlightthickness=1, highlightbackground="#c9c0b3")
        self.canvas.pack(fill=BOTH, expand=True)
        self.chart = ChartCanvas(self.canvas)
        self.canvas.bind("<Configure>", lambda _event: self._redraw_existing())

        footer = Frame(self.root, bg="#ece7dc", padx=18, pady=10)
        footer.pack(side=TOP, fill="x")
        Label(footer, textvariable=self.status, bg="#ece7dc", fg="#4b5563", font=("Segoe UI", 10)).pack(anchor="w")

    def _combo_group(self, parent: Frame, label: str, variable: StringVar, values: list[str] | None = None) -> ttk.Combobox:
        group = Frame(parent, bg="#ece7dc")
        group.pack(side=LEFT, padx=(0, 14))
        Label(group, text=label, bg="#ece7dc", fg="#1f2933", font=("Segoe UI", 9, "bold")).pack(anchor="w")
        combo = ttk.Combobox(group, textvariable=variable, values=values or [], state="readonly", width=22)
        combo.pack(anchor="w")
        return combo

    def open_file(self) -> None:
        path = filedialog.askopenfilename(
            title="Choose data file",
            filetypes=[
                ("Data files", "*.csv *.xlsx"),
                ("CSV files", "*.csv"),
                ("Excel files", "*.xlsx"),
                ("All files", "*.*"),
            ],
        )
        if not path:
            return

        try:
            self.table = load_table(path)
        except DataLoadError as exc:
            messagebox.showerror("Could not open file", str(exc))
            return

        file_name = Path(path).name
        self.current_file.set(file_name)
        self.x_select.configure(values=self.table.headers)
        self.y_list.delete(0, END)
        for header in self.table.headers:
            self.y_list.insert(END, header)
        self.x_column.set(self.table.headers[0])
        self.y_list.selection_set(1)
        if len(self.table.headers) > 2:
            self.y_list.selection_set(2)
        self._sync_right_axis_options()
        self.x_start.set("1")
        self.x_end.set(str(len(self.table.rows)))
        self.left_min.set("")
        self.left_max.set("")
        self.right_min.set("")
        self.right_max.set("")
        self.x_min_auto.set(1)
        self.x_max_auto.set(1)
        self.left_min_auto.set(1)
        self.left_max_auto.set(1)
        self.right_min_auto.set(1)
        self.right_max_auto.set(1)
        self.status.set(f"Loaded {len(self.table.rows)} rows from {file_name}.")
        self.draw_chart()

    def open_axis_settings(self) -> None:
        if self.table is None:
            messagebox.showinfo("No file selected", "Open a CSV or Excel file first.")
            return

        window = Toplevel(self.root)
        window.title("Format Axis")
        window.geometry("430x360")
        window.resizable(False, False)
        window.configure(bg="#f3f0e8")
        window.transient(self.root)
        window.grab_set()

        title = Label(window, text="Format Axis", bg="#f3f0e8", fg="#1f2933", font=("Segoe UI", 15, "bold"))
        title.pack(anchor="w", padx=16, pady=(14, 8))

        notebook = ttk.Notebook(window)
        notebook.pack(fill=BOTH, expand=True, padx=14, pady=(0, 12))

        x_tab = Frame(notebook, bg="#f3f0e8", padx=16, pady=14)
        left_tab = Frame(notebook, bg="#f3f0e8", padx=16, pady=14)
        right_tab = Frame(notebook, bg="#f3f0e8", padx=16, pady=14)
        notebook.add(x_tab, text="X Axis")
        notebook.add(left_tab, text="Left Y Axis")
        notebook.add(right_tab, text="Right Y Axis")

        self._axis_bounds_group(
            x_tab,
            "Bounds",
            "Minimum row",
            self.x_min_auto,
            self.x_start,
            "Maximum row",
            self.x_max_auto,
            self.x_end,
        )
        self._axis_bounds_group(
            left_tab,
            "Bounds",
            "Minimum",
            self.left_min_auto,
            self.left_min,
            "Maximum",
            self.left_max_auto,
            self.left_max,
        )
        self._axis_bounds_group(
            right_tab,
            "Bounds",
            "Minimum",
            self.right_min_auto,
            self.right_min,
            "Maximum",
            self.right_max_auto,
            self.right_max,
        )

        actions = Frame(window, bg="#f3f0e8", padx=14, pady=12)
        actions.pack(fill="x")
        Button(actions, text="Reset to Auto", command=lambda: self._reset_axis_settings(window), padx=12, pady=6).pack(side=LEFT)
        Button(actions, text="Cancel", command=window.destroy, padx=12, pady=6).pack(side=RIGHT, padx=(8, 0))
        Button(actions, text="Apply", command=lambda: self._apply_axis_settings(window), padx=16, pady=6).pack(side=RIGHT)

    def _axis_bounds_group(
        self,
        parent: Frame,
        heading: str,
        min_label: str,
        min_auto: IntVar,
        min_value: StringVar,
        max_label: str,
        max_auto: IntVar,
        max_value: StringVar,
    ) -> None:
        Label(parent, text=heading, bg="#f3f0e8", fg="#1f2933", font=("Segoe UI", 11, "bold")).pack(anchor="w", pady=(0, 10))
        self._axis_bound_row(parent, min_label, min_auto, min_value)
        self._axis_bound_row(parent, max_label, max_auto, max_value)

    def _axis_bound_row(self, parent: Frame, label: str, auto_var: IntVar, value_var: StringVar) -> None:
        row = Frame(parent, bg="#f3f0e8")
        row.pack(fill="x", pady=6)
        Label(row, text=label, bg="#f3f0e8", fg="#374151", width=13, anchor="w").pack(side=LEFT)
        Radiobutton(row, text="Auto", variable=auto_var, value=1, bg="#f3f0e8").pack(side=LEFT, padx=(0, 8))
        Radiobutton(row, text="Fixed", variable=auto_var, value=0, bg="#f3f0e8").pack(side=LEFT)
        Entry(row, textvariable=value_var, width=13).pack(side=RIGHT)

    def _reset_axis_settings(self, window: Toplevel) -> None:
        self.x_min_auto.set(1)
        self.x_max_auto.set(1)
        self.left_min_auto.set(1)
        self.left_max_auto.set(1)
        self.right_min_auto.set(1)
        self.right_max_auto.set(1)
        self.left_min.set("")
        self.left_max.set("")
        self.right_min.set("")
        self.right_max.set("")
        if self.table is not None:
            self.x_start.set("1")
            self.x_end.set(str(len(self.table.rows)))
        self.draw_chart()
        window.destroy()

    def _apply_axis_settings(self, window: Toplevel) -> None:
        if self.table is not None and self._read_scale(len(self.table.rows)) is None:
            return
        self.draw_chart()
        window.destroy()

    def draw_chart(self) -> None:
        if self.table is None:
            messagebox.showinfo("No file selected", "Open a CSV or Excel file first.")
            return

        x_column = self.x_column.get()
        y_columns = self._selected_y_columns()
        if not x_column or not y_columns:
            messagebox.showinfo("Choose columns", "Choose one X column and at least one Y column.")
            return

        labels = [row.get(x_column, "") for row in self.table.rows]
        scale = self._read_scale(len(labels))
        if scale is None:
            return

        try:
            series = self._build_series(y_columns)
        except DataLoadError as exc:
            messagebox.showerror("Could not draw graph", str(exc))
            return

        title = f"{', '.join(y_columns)} by {x_column}"
        self.chart.draw(labels, series, self.chart_type.get(), title, scale)
        axis_note = " with left/right axes" if any(item.axis == "right" for item in series) else ""
        self.status.set(f"Showing {self.chart_type.get()} chart for {len(series)} Y column(s){axis_note}.")

    def export_jpg(self) -> None:
        if not self.chart.values:
            messagebox.showinfo("No graph", "Draw a graph before exporting.")
            return

        path = filedialog.asksaveasfilename(
            title="Export graph",
            defaultextension=".jpg",
            filetypes=[("JPEG files", "*.jpg"), ("JPEG files", "*.jpeg")],
        )
        if not path:
            return

        self.chart.export_jpg(path)
        self.status.set(f"Exported graph to {Path(path).name}.")

    def _redraw_existing(self) -> None:
        if self.chart.labels and self.chart.series:
            self.chart.draw(self.chart.labels, self.chart.series, self.chart.chart_type, self.chart.title, self.chart.scale)

    def _selected_y_columns(self) -> list[str]:
        return [self.y_list.get(index) for index in self.y_list.curselection()]

    def _sync_right_axis_options(self) -> None:
        selected = self._selected_y_columns()
        values = ["None", *selected]
        self.right_axis_select.configure(values=values)
        if self.right_axis_column.get() not in values:
            self.right_axis_column.set("None")

    def _build_series(self, y_columns: list[str]) -> list[ChartSeries]:
        right_axis_column = self.right_axis_column.get()
        series: list[ChartSeries] = []
        for column in y_columns:
            axis = "right" if column == right_axis_column else "left"
            series.append(ChartSeries(column, numeric_values(self.table.rows, column), axis))
        return series

    def _read_scale(self, row_count: int) -> ChartScale | None:
        try:
            x_start = None if self.x_min_auto.get() else self._optional_int(self.x_start.get(), "X minimum row")
            x_end = None if self.x_max_auto.get() else self._optional_int(self.x_end.get(), "X maximum row")
            left_min = None if self.left_min_auto.get() else self._optional_float(self.left_min.get(), "Left Y minimum")
            left_max = None if self.left_max_auto.get() else self._optional_float(self.left_max.get(), "Left Y maximum")
            right_min = None if self.right_min_auto.get() else self._optional_float(self.right_min.get(), "Right Y minimum")
            right_max = None if self.right_max_auto.get() else self._optional_float(self.right_max.get(), "Right Y maximum")
        except ValueError as exc:
            messagebox.showerror("Invalid scale", str(exc))
            return None

        if x_start is not None and not 1 <= x_start <= row_count:
            messagebox.showerror("Invalid scale", f"X start row must be between 1 and {row_count}.")
            return None
        if x_end is not None and not 1 <= x_end <= row_count:
            messagebox.showerror("Invalid scale", f"X end row must be between 1 and {row_count}.")
            return None
        if x_start is not None and x_end is not None and x_start > x_end:
            messagebox.showerror("Invalid scale", "X start row must be before X end row.")
            return None
        if left_min is not None and left_max is not None and left_min >= left_max:
            messagebox.showerror("Invalid scale", "Left Y min must be less than Left Y max.")
            return None
        if right_min is not None and right_max is not None and right_min >= right_max:
            messagebox.showerror("Invalid scale", "Right Y min must be less than Right Y max.")
            return None

        return ChartScale(x_start, x_end, left_min, left_max, right_min, right_max)

    @staticmethod
    def _optional_int(value: str, label: str) -> int | None:
        value = value.strip()
        if not value:
            return None
        try:
            return int(value)
        except ValueError as exc:
            raise ValueError(f"{label} must be a whole number.") from exc

    @staticmethod
    def _optional_float(value: str, label: str) -> float | None:
        value = value.strip()
        if not value:
            return None
        try:
            return float(value)
        except ValueError as exc:
            raise ValueError(f"{label} must be a number.") from exc


def main() -> None:
    GraphMakerApp().run()


if __name__ == "__main__":
    main()
