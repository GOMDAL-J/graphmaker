from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from tkinter import Canvas

from PIL import Image, ImageDraw, ImageFont


@dataclass(frozen=True)
class ChartSeries:
    name: str
    values: list[float]
    axis: str = "left"


@dataclass(frozen=True)
class ChartScale:
    x_start: int | None = None
    x_end: int | None = None
    left_min: float | None = None
    left_max: float | None = None
    right_min: float | None = None
    right_max: float | None = None


@dataclass(frozen=True)
class PlotArea:
    left: int
    top: int
    right: int
    bottom: int


class ChartCanvas:
    COLORS = ["#2f7d6d", "#b13f4a", "#3969a8", "#a66a00", "#6f4aa8", "#4d7c0f"]

    def __init__(self, canvas: Canvas) -> None:
        self.canvas = canvas
        self.labels: list[str] = []
        self.series: list[ChartSeries] = []
        self.chart_type = "line"
        self.title = ""
        self.scale = ChartScale()

    @property
    def values(self) -> list[float]:
        return [value for item in self.series for value in item.values]

    def draw(self, labels: list[str], series: list[ChartSeries], chart_type: str, title: str, scale: ChartScale | None = None) -> None:
        self.labels = labels
        self.series = series
        self.chart_type = chart_type
        self.title = title
        self.scale = scale or ChartScale()
        self.canvas.delete("all")
        self.canvas.update_idletasks()

        labels, series = self._trim_x_range(labels, series, self.scale)
        if not labels or not series:
            return

        width = max(self.canvas.winfo_width(), 760)
        height = max(self.canvas.winfo_height(), 430)
        plot = self._plot_area(width, height, series)
        left_min, left_max = self._axis_range(series, "left", self.scale.left_min, self.scale.left_max)
        right_min, right_max = self._axis_range(series, "right", self.scale.right_min, self.scale.right_max)

        self.canvas.create_rectangle(0, 0, width, height, fill="#f7f5ef", outline="")
        self.canvas.create_text(width / 2, 24, text=title, fill="#1f2933", font=("Segoe UI", 15, "bold"))
        self._draw_axes(plot, left_min, left_max, "left")
        if self._has_right_axis(series):
            self._draw_axes(plot, right_min, right_max, "right")

        for index, item in enumerate(series):
            axis_min, axis_max = (right_min, right_max) if item.axis == "right" else (left_min, left_max)
            points = self._series_points(labels, item.values, axis_min, axis_max, plot)
            color = self.COLORS[index % len(self.COLORS)]
            if chart_type == "bar":
                self._draw_bars(points, plot, len(series), index, len(labels), color)
            else:
                self._draw_line(points, plot, color)

        x_points = [(self._x_at(index, len(labels), plot.left, plot.right), plot.bottom) for index in range(len(labels))]
        self._draw_x_labels(labels, x_points, plot.bottom)
        self._draw_legend(series, plot.left, plot.top, width)

    def export_jpg(self, path: str | Path) -> None:
        if not self.labels or not self.series:
            raise ValueError("Draw a chart before exporting.")

        width = 1100
        height = 700
        labels, series = self._trim_x_range(self.labels, self.series, self.scale)
        plot = self._plot_area(width, height, series, export=True)
        left_min, left_max = self._axis_range(series, "left", self.scale.left_min, self.scale.left_max)
        right_min, right_max = self._axis_range(series, "right", self.scale.right_min, self.scale.right_max)

        image = Image.new("RGB", (width, height), "#f7f5ef")
        draw = ImageDraw.Draw(image)
        title_font = _font(24, bold=True)
        body_font = _font(14)
        small_font = _font(12)

        draw.text((width / 2, 28), self.title, fill="#1f2933", font=title_font, anchor="mm")
        self._image_axes(draw, plot, left_min, left_max, "left", body_font)
        if self._has_right_axis(series):
            self._image_axes(draw, plot, right_min, right_max, "right", body_font)

        for index, item in enumerate(series):
            axis_min, axis_max = (right_min, right_max) if item.axis == "right" else (left_min, left_max)
            points = self._series_points(labels, item.values, axis_min, axis_max, plot)
            color = self.COLORS[index % len(self.COLORS)]
            if self.chart_type == "bar":
                self._image_bars(draw, points, plot, len(series), index, len(labels), color)
            else:
                self._image_line(draw, points, plot, color)

        label_step = max(1, len(labels) // 8)
        for index, label in enumerate(labels):
            if index % label_step == 0 or index == len(labels) - 1:
                x = self._x_at(index, len(labels), plot.left, plot.right)
                draw.text((x, plot.bottom + 32), label[:18], fill="#374151", font=small_font, anchor="mm")

        legend_y = height - 44
        legend_x = plot.left
        for index, item in enumerate(series):
            x = legend_x + index * 160
            color = self.COLORS[index % len(self.COLORS)]
            draw.rounded_rectangle((x, legend_y, x + 16, legend_y + 16), radius=3, fill=color)
            draw.text((x + 24, legend_y + 9), f"{item.name} ({item.axis})"[:24], fill="#1f2933", font=small_font, anchor="lm")

        image.save(path, "JPEG", quality=94)

    def _draw_axes(self, plot: PlotArea, min_value: float, max_value: float, side: str) -> None:
        axis_x = plot.left if side == "left" else plot.right
        anchor = "e" if side == "left" else "w"
        text_x = plot.left - 12 if side == "left" else plot.right + 12
        tick_end = plot.left - 6 if side == "left" else plot.right + 6
        self.canvas.create_line(axis_x, plot.top, axis_x, plot.bottom, fill="#6b7280", width=1)
        self.canvas.create_line(plot.left, plot.bottom, plot.right, plot.bottom, fill="#6b7280", width=1)
        for tick in range(6):
            value = min_value + (max_value - min_value) * tick / 5
            y = self._y_at(value, min_value, max_value, plot.top, plot.bottom)
            if side == "left":
                self.canvas.create_line(tick_end, y, plot.right, y, fill="#d7d2c8")
            else:
                self.canvas.create_line(plot.right, y, tick_end, y, fill="#d7d2c8")
            self.canvas.create_text(text_x, y, text=f"{value:.2g}", anchor=anchor, fill="#4b5563", font=("Segoe UI", 9))

    def _draw_line(self, points: list[tuple[float, float]], plot: PlotArea, color: str) -> None:
        for start, end in zip(points, points[1:]):
            clipped = _clip_line(start, end, plot)
            if clipped is not None:
                self.canvas.create_line(*clipped[0], *clipped[1], fill=color, width=3)
        for x, y in points:
            if self._inside_plot(x, y, plot):
                self.canvas.create_oval(x - 4, y - 4, x + 4, y + 4, fill=color, outline="#ffffff", width=2)

    def _draw_bars(self, points: list[tuple[float, float]], plot: PlotArea, series_count: int, series_index: int, label_count: int, color: str) -> None:
        bar_width = self._bar_width(series_count, label_count, plot.left, plot.right)
        offset = (series_index - (series_count - 1) / 2) * bar_width
        for x, y in points:
            clipped_y = min(max(y, plot.top), plot.bottom)
            self.canvas.create_rectangle(x + offset - bar_width / 2, clipped_y, x + offset + bar_width / 2, plot.bottom, fill=color, outline="")

    def _draw_x_labels(self, labels: list[str], points: list[tuple[float, float]], bottom: int) -> None:
        label_step = max(1, len(labels) // 8)
        for index, ((x, _), label) in enumerate(zip(points, labels)):
            if index % label_step == 0 or index == len(labels) - 1:
                self.canvas.create_text(x, bottom + 24, text=label[:16], fill="#374151", font=("Segoe UI", 9))

    def _draw_legend(self, series: list[ChartSeries], left: int, top: int, width: int) -> None:
        x = left
        y = top - 20
        for index, item in enumerate(series):
            color = self.COLORS[index % len(self.COLORS)]
            label = f"{item.name} ({item.axis})"
            self.canvas.create_rectangle(x, y - 6, x + 12, y + 6, fill=color, outline="")
            self.canvas.create_text(x + 18, y, text=label[:24], anchor="w", fill="#1f2933", font=("Segoe UI", 9))
            x += 142
            if x > width - 160:
                break

    def _image_axes(self, draw: ImageDraw.ImageDraw, plot: PlotArea, min_value: float, max_value: float, side: str, font: ImageFont.ImageFont) -> None:
        axis_x = plot.left if side == "left" else plot.right
        draw.line((axis_x, plot.top, axis_x, plot.bottom), fill="#6b7280", width=2)
        draw.line((plot.left, plot.bottom, plot.right, plot.bottom), fill="#6b7280", width=2)
        for tick in range(6):
            value = min_value + (max_value - min_value) * tick / 5
            y = self._y_at(value, min_value, max_value, plot.top, plot.bottom)
            draw.line((plot.left, y, plot.right, y), fill="#d7d2c8", width=1)
            if side == "left":
                draw.text((plot.left - 12, y), f"{value:.2g}", fill="#4b5563", font=font, anchor="rm")
            else:
                draw.text((plot.right + 12, y), f"{value:.2g}", fill="#4b5563", font=font, anchor="lm")

    def _image_line(self, draw: ImageDraw.ImageDraw, points: list[tuple[float, float]], plot: PlotArea, color: str) -> None:
        for start, end in zip(points, points[1:]):
            clipped = _clip_line(start, end, plot)
            if clipped is not None:
                draw.line((*clipped[0], *clipped[1]), fill=color, width=4)
        for x, y in points:
            if self._inside_plot(x, y, plot):
                draw.ellipse((x - 5, y - 5, x + 5, y + 5), fill=color, outline="#ffffff", width=2)

    def _image_bars(self, draw: ImageDraw.ImageDraw, points: list[tuple[float, float]], plot: PlotArea, series_count: int, series_index: int, label_count: int, color: str) -> None:
        bar_width = self._bar_width(series_count, label_count, plot.left, plot.right)
        offset = (series_index - (series_count - 1) / 2) * bar_width
        for x, y in points:
            clipped_y = min(max(y, plot.top), plot.bottom)
            draw.rounded_rectangle((x + offset - bar_width / 2, clipped_y, x + offset + bar_width / 2, plot.bottom), radius=3, fill=color)

    def _series_points(self, labels: list[str], values: list[float], axis_min: float, axis_max: float, plot: PlotArea) -> list[tuple[float, float]]:
        return [
            (
                self._x_at(point_index, len(labels), plot.left, plot.right),
                self._y_at(value, axis_min, axis_max, plot.top, plot.bottom),
            )
            for point_index, value in enumerate(values)
        ]

    @staticmethod
    def _plot_area(width: int, height: int, series: list[ChartSeries], export: bool = False) -> PlotArea:
        left = 92 if export else 82
        right_margin = 94 if ChartCanvas._has_right_axis(series) else 42
        top = 80 if export else 58
        bottom = height - (120 if export else 92)
        return PlotArea(left, top, width - right_margin, bottom)

    @staticmethod
    def _trim_x_range(labels: list[str], series: list[ChartSeries], scale: ChartScale) -> tuple[list[str], list[ChartSeries]]:
        start = max((scale.x_start or 1) - 1, 0)
        end = scale.x_end if scale.x_end is not None else len(labels)
        end = min(max(end, start + 1), len(labels))
        return labels[start:end], [ChartSeries(item.name, item.values[start:end], item.axis) for item in series]

    @staticmethod
    def _axis_range(series: list[ChartSeries], side: str, requested_min: float | None, requested_max: float | None) -> tuple[float, float]:
        values = [value for item in series if item.axis == side for value in item.values]
        if not values:
            values = [0.0, 1.0]
        min_value = min(values) if requested_min is None else requested_min
        max_value = max(values) if requested_max is None else requested_max
        if min_value == max_value:
            min_value -= 1
            max_value += 1
        if requested_min is None and min_value > 0:
            min_value = 0
        return min_value, max_value

    @staticmethod
    def _has_right_axis(series: list[ChartSeries]) -> bool:
        return any(item.axis == "right" for item in series)

    @staticmethod
    def _inside_plot(x: float, y: float, plot: PlotArea) -> bool:
        return plot.left <= x <= plot.right and plot.top <= y <= plot.bottom

    @staticmethod
    def _x_at(index: int, count: int, left: int, right: int) -> float:
        if count <= 1:
            return (left + right) / 2
        return left + (right - left) * index / (count - 1)

    @staticmethod
    def _y_at(value: float, min_value: float, max_value: float, top: int, bottom: int) -> float:
        return bottom - (value - min_value) / (max_value - min_value) * (bottom - top)

    @staticmethod
    def _bar_width(series_count: int, label_count: int, left: int, right: int) -> float:
        group_width = (right - left) / max(label_count, 1)
        return max(8, group_width * 0.68 / max(series_count, 1))


def _clip_line(start: tuple[float, float], end: tuple[float, float], plot: PlotArea) -> tuple[tuple[float, float], tuple[float, float]] | None:
    x1, y1 = start
    x2, y2 = end
    code1 = _region_code(x1, y1, plot)
    code2 = _region_code(x2, y2, plot)

    while True:
        if not (code1 | code2):
            return (x1, y1), (x2, y2)
        if code1 & code2:
            return None

        code_out = code1 or code2
        if code_out & 8:
            x = x1 + (x2 - x1) * (plot.top - y1) / (y2 - y1)
            y = plot.top
        elif code_out & 4:
            x = x1 + (x2 - x1) * (plot.bottom - y1) / (y2 - y1)
            y = plot.bottom
        elif code_out & 2:
            y = y1 + (y2 - y1) * (plot.right - x1) / (x2 - x1)
            x = plot.right
        else:
            y = y1 + (y2 - y1) * (plot.left - x1) / (x2 - x1)
            x = plot.left

        if code_out == code1:
            x1, y1 = x, y
            code1 = _region_code(x1, y1, plot)
        else:
            x2, y2 = x, y
            code2 = _region_code(x2, y2, plot)


def _region_code(x: float, y: float, plot: PlotArea) -> int:
    code = 0
    if x < plot.left:
        code |= 1
    elif x > plot.right:
        code |= 2
    if y > plot.bottom:
        code |= 4
    elif y < plot.top:
        code |= 8
    return code


def _font(size: int, bold: bool = False) -> ImageFont.ImageFont:
    candidates = [
        "C:/Windows/Fonts/segoeuib.ttf" if bold else "C:/Windows/Fonts/segoeui.ttf",
        "C:/Windows/Fonts/arialbd.ttf" if bold else "C:/Windows/Fonts/arial.ttf",
    ]
    for candidate in candidates:
        try:
            return ImageFont.truetype(candidate, size)
        except OSError:
            continue
    return ImageFont.load_default()

