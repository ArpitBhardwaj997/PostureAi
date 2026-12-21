from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QFont, QPainter, QPen
from PySide6.QtWidgets import QApplication, QWidget

from desktop.themes import palette


class BarChart(QWidget):
    """A small dependency-free bar chart (grouped or stacked)."""

    def __init__(self, title: str, y_label: str = "", parent=None):
        super().__init__(parent)
        self.title, self.y_label = title, y_label
        self.labels, self.series, self.stacked, self.y_max = [], [], False, None
        self.setMinimumHeight(240)

    def set_data(self, labels, series, stacked=False, y_max=None):
        """series: list of (name, '#rrggbb', [values...]); a value may be None."""
        self.labels, self.series, self.stacked, self.y_max = list(labels), list(series), stacked, y_max
        self.update()

    def _colors(self):
        return QApplication.instance().property("themeColors") or palette(False)

    def paintEvent(self, _event):
        c = self._colors()
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        muted, grid = QColor(c["muted"]), QColor(c["border"])
        bold = QFont(self.font()); bold.setBold(True)
        p.setFont(bold); p.setPen(QColor(c["text"]))
        p.drawText(0, 16, self.title)
        p.setFont(self.font())

        left, right, top, bottom = 46, 10, 40, 30
        plot = QRectF(left, top, max(10, self.width() - left - right), max(10, self.height() - top - bottom))
        if not self.labels or not self.series:
            p.setPen(muted)
            p.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, "No data yet")
            return

        x = 0
        for name, color, _values in self.series:  # legend
            p.setBrush(QColor(color)); p.setPen(Qt.PenStyle.NoPen)
            p.drawRoundedRect(QRectF(x, 24, 10, 10), 2, 2)
            p.setPen(muted)
            width = p.fontMetrics().horizontalAdvance(name)
            p.drawText(int(x + 14), 33, name)
            x += 14 + width + 14

        n = len(self.labels)
        if self.stacked:
            totals = [sum((s[2][i] or 0) for s in self.series) for i in range(n)]
        else:
            totals = [max((s[2][i] or 0) for s in self.series) for i in range(n)]
        y_max = self.y_max or max(max(totals), 1)
        y_max *= 1.08 if not self.y_max else 1

        for k in range(5):  # grid and y labels
            frac = k / 4
            y = plot.bottom() - frac * plot.height()
            p.setPen(QPen(grid, 1)); p.drawLine(int(plot.left()), int(y), int(plot.right()), int(y))
            p.setPen(muted)
            p.drawText(QRectF(0, y - 8, left - 6, 16), Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter, f"{y_max * frac:.0f}")

        slot = plot.width() / n
        group = slot * 0.7
        p.setPen(Qt.PenStyle.NoPen)
        for i in range(n):
            x0 = plot.left() + slot * i + (slot - group) / 2
            if self.stacked:
                base = 0.0
                for _name, color, values in self.series:
                    v = values[i] or 0
                    h = v / y_max * plot.height()
                    p.setBrush(QColor(color))
                    p.drawRect(QRectF(x0, plot.bottom() - (base + v) / y_max * plot.height(), group, h))
                    base += v
            else:
                bw = group / len(self.series)
                for j, (_name, color, values) in enumerate(self.series):
                    v = values[i]
                    if v is None:
                        continue
                    p.setBrush(QColor(color))
                    p.drawRect(QRectF(x0 + j * bw, plot.bottom() - v / y_max * plot.height(), bw - 1, v / y_max * plot.height()))
        step = max(1, n // 8 + (1 if n % 8 else 0))
        p.setPen(muted)
        for i in range(0, n, step):
            p.drawText(QRectF(plot.left() + slot * i - 10, plot.bottom() + 4, slot + 20, 18), Qt.AlignmentFlag.AlignCenter, self.labels[i])
        if self.y_label:
            p.drawText(self.width() - 90, 16, self.y_label)
