"""Estilo, tipografía e iconos vectoriales de la interfaz."""
from pathlib import Path
from PySide6.QtCore import QSize, Qt
from PySide6.QtGui import QIcon, QPainter, QPixmap
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import QLabel, QPushButton

STYLESHEET = '''
QMainWindow, QWidget#root { background: #f2f5fa; }
QWidget { color: #20364d; font-family: "Segoe UI"; font-size: 13px; }
QFrame#card, QFrame#sidebar { background: white; border: 1px solid #e1e7f0; border-radius: 12px; }
QLabel { background: transparent; border: none; }
QLabel#title { font-size: 25px; font-weight: 650; color: #173957; }
QLabel#subtitle { color: #748497; font-size: 12px; }
QLabel#section { font-weight: 650; color: #203b56; font-size: 14px; }
QLabel#eyebrow { font-size: 10px; color: #77869a; font-weight: 650; letter-spacing: 1px; }
QLabel#muted { color: #6c7e92; font-size: 12px; }
QLabel#badge { color: #2b629f; background: #e8f1fc; padding: 7px 12px; border-radius: 7px; font-size: 12px; }
QLabel#result { color: #087c68; font-size: 23px; font-weight: 650; }
QPushButton { background: #ffffff; color: #405771; border: 1px solid #dbe3ed; border-radius: 7px; padding: 8px 13px; min-height: 18px; }
QPushButton:hover { background: #edf4fd; border-color: #acc8ec; color: #215a9b; }
QPushButton:pressed { background: #dceafa; }
QPushButton:disabled { color: #a6b2c0; background: #f5f7fa; border-color: #e8edf3; }
QPushButton:focus { border: 2px solid #83b2ee; }
QPushButton#primary { color: white; background: #286dc0; border: 1px solid #286dc0; font-weight: 600; }
QPushButton#primary:hover { background: #1f5daa; }
QPushButton#primary:pressed { background: #174c92; }
QPushButton#nav { border: 0; background: transparent; padding: 8px 18px; }
QPushButton#nav:checked { color: #245faa; background: #e7f0fc; font-weight: 650; }
QComboBox { border: 1px solid #dbe3ed; border-radius: 7px; background: #f9fbfe; padding: 8px 12px; min-height: 18px; }
QComboBox:hover { border-color: #99bde7; }
QComboBox:focus { border: 2px solid #83b2ee; }
QComboBox::drop-down { border: none; width: 23px; }
QComboBox::down-arrow { image: url("CHEVRON_PATH"); width: 14px; height: 14px; }
QComboBox QAbstractItemView { background: white; selection-background-color: #e7f0fc; selection-color: #204975; padding: 6px; border: 1px solid #dbe3ed; outline: 0; }
QCheckBox { spacing: 8px; color: #4d627a; padding: 3px 0; }
QCheckBox::indicator { width: 16px; height: 16px; border-radius: 4px; border: 1px solid #bbc9da; background: white; }
QCheckBox::indicator:checked { background: #286dc0; border: 1px solid #286dc0; image: url("CHECK_PATH"); }
QSlider::groove:horizontal { height: 5px; border-radius: 2px; background: #e4ebf4; }
QSlider::sub-page:horizontal { background: #4584cf; border-radius: 2px; }
QSlider::handle:horizontal { background: white; width: 14px; height: 14px; margin: -5px 0; border: 2px solid #4584cf; border-radius: 8px; }
QTableView { background: white; alternate-background-color: #f7f9fc; color: #314962; border: 1px solid #e4eaf2; border-radius: 6px; gridline-color: #edf1f6; selection-background-color: #dceafa; selection-color: #214f83; }
QHeaderView::section { background: #eef3f9; border: 0; border-right: 1px solid #e1e8f1; border-bottom: 1px solid #e1e8f1; color: #506780; padding: 6px; font-weight: 600; }
QTableCornerButton::section { background: #eef3f9; border: none; }
QScrollBar:vertical { width: 10px; background: transparent; margin: 2px; }
QScrollBar:horizontal { height: 10px; background: transparent; margin: 2px; }
QScrollBar::handle { background: #c9d5e3; border-radius: 3px; min-height: 28px; min-width: 28px; }
QScrollBar::handle:hover { background: #a0b6d1; }
QScrollBar::add-line, QScrollBar::sub-line { width: 0; height: 0; }
QScrollBar::add-page, QScrollBar::sub-page { background: transparent; }
QScrollArea { background: transparent; border: 0; }
QSplitter::handle { background: #f2f5fa; height: 9px; }
QToolTip { background: #203b56; color: white; border: none; padding: 7px; }
'''
STYLESHEET = STYLESHEET.replace('CHEVRON_PATH', (Path(__file__).parent/'assets/chevron.svg').as_posix()).replace(
    'CHECK_PATH', (Path(__file__).parent/'assets/check.svg').as_posix())


def icon(name, color='#4b6682'):
    paths = {
        'play': '<path d="M8 5l11 7-11 7z" fill="COLOR" stroke="none"/>',
        'pause': '<path d="M8 5v14M16 5v14" stroke-width="4"/>',
        'back': '<path d="M15 5l-7 7 7 7"/>',
        'next': '<path d="M9 5l7 7-7 7"/>',
        'restart': '<path d="M6 7a8 8 0 1 1-1 9M6 3v5h5"/>',
        'end': '<path d="M5 5l9 7-9 7z"/><path d="M19 5v14"/>',
        'plus': '<path d="M5 12h14M12 5v14"/>',
        'minus': '<path d="M5 12h14"/>',
        'fit': '<path d="M9 4H4v5M15 4h5v5M4 15v5h5M20 15v5h-5"/>',
        'swap': '<path d="M4 8h15l-4-4M20 16H5l4 4"/>',
    }
    svg = ('<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24">'
           f'<g fill="none" stroke="{color}" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">'
           + paths[name].replace('COLOR', color) + '</g></svg>')
    pixmap = QPixmap(48, 48)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    QSvgRenderer(svg.encode()).render(painter)
    painter.end()
    pixmap.setDevicePixelRatio(2)
    return QIcon(pixmap)


def label(text='', kind=None, wrap=False):
    result = QLabel(text)
    if kind:
        result.setObjectName(kind)
    result.setWordWrap(wrap)
    return result


def button(text, callback, kind=None, symbol=None, tooltip=None):
    result = QPushButton(text)
    if kind:
        result.setObjectName(kind)
    if symbol:
        result.setIcon(icon(symbol, '#ffffff' if kind == 'primary' else '#4b6682'))
        result.setIconSize(QSize(18, 18))
    if tooltip:
        result.setToolTip(tooltip)
        result.setAccessibleName(tooltip)
    result.clicked.connect(callback)
    result.setCursor(Qt.CursorShape.PointingHandCursor)
    return result
