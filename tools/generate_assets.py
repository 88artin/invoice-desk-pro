"""Generate deterministic InvoiceDesk Pro application branding assets."""

import os
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import (
    QColor,
    QImage,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPen,
)
from PySide6.QtWidgets import QApplication

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"


def create_mark(size: int) -> QImage:
    image = QImage(size, size, QImage.Format.Format_ARGB32)
    image.fill(Qt.GlobalColor.transparent)
    painter = QPainter(image)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    gradient = QLinearGradient(QPointF(0, 0), QPointF(size, size))
    gradient.setColorAt(0, QColor("#2A82FF"))
    gradient.setColorAt(1, QColor("#0D4DB5"))
    painter.setBrush(gradient)
    painter.setPen(Qt.PenStyle.NoPen)
    margin = size * 0.06
    painter.drawRoundedRect(
        QRectF(margin, margin, size - margin * 2, size - margin * 2),
        size * 0.19,
        size * 0.19,
    )

    paper = QPainterPath()
    left, top = size * 0.27, size * 0.18
    width, height = size * 0.46, size * 0.64
    paper.moveTo(left, top)
    paper.lineTo(left + width, top)
    paper.lineTo(left + width, top + height)
    tooth = width / 6
    for index in range(6, 0, -1):
        x = left + tooth * index
        paper.lineTo(x - tooth / 2, top + height - size * 0.045)
        paper.lineTo(x - tooth, top + height)
    paper.closeSubpath()
    painter.setBrush(QColor("#FFFFFF"))
    painter.drawPath(paper)

    painter.setPen(QPen(QColor("#7DAEFF"), size * 0.028, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
    for offset, fraction in enumerate((0.32, 0.43, 0.54)):
        painter.drawLine(
            QPointF(size * 0.36, size * fraction),
            QPointF(size * (0.65 if offset < 2 else 0.55), size * fraction),
        )
    painter.setBrush(Qt.BrushStyle.NoBrush)
    painter.setPen(
        QPen(
            QColor("#1769E0"),
            size * 0.026,
            Qt.PenStyle.SolidLine,
            Qt.PenCapStyle.RoundCap,
            Qt.PenJoinStyle.RoundJoin,
        )
    )
    dollar = QPainterPath()
    dollar.moveTo(size * 0.60, size * 0.59)
    dollar.cubicTo(
        size * 0.56,
        size * 0.55,
        size * 0.42,
        size * 0.56,
        size * 0.42,
        size * 0.61,
    )
    dollar.cubicTo(
        size * 0.42,
        size * 0.66,
        size * 0.58,
        size * 0.63,
        size * 0.58,
        size * 0.69,
    )
    dollar.cubicTo(
        size * 0.58,
        size * 0.75,
        size * 0.43,
        size * 0.75,
        size * 0.39,
        size * 0.71,
    )
    painter.drawPath(dollar)
    painter.drawLine(
        QPointF(size * 0.50, size * 0.54),
        QPointF(size * 0.50, size * 0.77),
    )
    painter.end()
    return image


def main() -> None:
    application = QApplication.instance() or QApplication([])
    ASSETS.mkdir(parents=True, exist_ok=True)
    mark = create_mark(512)
    if not mark.save(str(ASSETS / "logo.png"), "PNG"):
        raise RuntimeError("Unable to write logo.png")
    icon = mark.scaled(
        256,
        256,
        Qt.AspectRatioMode.KeepAspectRatio,
        Qt.TransformationMode.SmoothTransformation,
    )
    if not icon.save(str(ASSETS / "icon.ico"), "ICO"):
        raise RuntimeError("Unable to write icon.ico")
    print(f"Generated {ASSETS / 'logo.png'}")
    print(f"Generated {ASSETS / 'icon.ico'}")
    application.quit()


if __name__ == "__main__":
    main()
