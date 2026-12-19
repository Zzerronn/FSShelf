"""Тёмная тема оформления."""

from __future__ import annotations

QSS = """
QWidget {
    background-color: #14161a;
    color: #e6e8eb;
    font-family: "Segoe UI";
    font-size: 10pt;
}
QMainWindow { background-color: #101216; }
QLabel#Title { font-size: 20pt; font-weight: 700; color: #ffffff; }
QLabel#Muted { color: #8b94a3; }
QLabel#Danger { color: #ff7a7a; }
QLabel#Success { color: #6fd08c; }

QTabWidget::pane {
    border: 1px solid #262c35;
    border-radius: 8px;
    background: #171a20;
    top: -1px;
}
QTabBar::tab {
    background: transparent;
    padding: 8px 18px;
    margin-right: 4px;
    color: #9aa3b2;
    border-radius: 6px;
}
QTabBar::tab:selected { background: #232a34; color: #ffffff; }
QTabBar::tab:hover { color: #ffffff; }

QLineEdit, QSpinBox, QDoubleSpinBox, QComboBox {
    background: #1b1f26;
    border: 1px solid #2c333d;
    border-radius: 6px;
    padding: 6px 8px;
    selection-background-color: #2f6fe0;
}
QLineEdit:focus, QSpinBox:focus, QDoubleSpinBox:focus, QComboBox:focus {
    border-color: #4c8dff;
}
QSpinBox::up-button, QSpinBox::down-button,
QDoubleSpinBox::up-button, QDoubleSpinBox::down-button {
    width: 0;
    border: none;
}

QPushButton {
    background: #232a34;
    border: 1px solid #2f3743;
    border-radius: 6px;
    padding: 7px 14px;
}
QPushButton:hover { background: #2b3440; }
QPushButton:pressed { background: #1d242d; }
QPushButton:disabled { color: #5b6472; background: #1a1e24; border-color: #242a32; }
QPushButton[class="primary"] {
    background: #2f6fe0;
    border-color: #2f6fe0;
    color: #ffffff;
    font-weight: 600;
}
QPushButton[class="primary"]:hover { background: #3d7cf0; }
QPushButton[class="primary"]:disabled { background: #1f3354; border-color: #1f3354; color: #6b7a90; }
QPushButton[class="danger"] {
    background: #3a1f24;
    border-color: #7a2b33;
    color: #ff8a8a;
}
QPushButton[class="danger"]:hover { background: #4a252b; }
QPushButton[class="danger"]:disabled { background: #241a1d; border-color: #3a2429; color: #7a5a5e; }

QTableWidget {
    background: #171a20;
    alternate-background-color: #1b1f26;
    border: 1px solid #262c35;
    border-radius: 8px;
    gridline-color: #232a34;
    selection-background-color: #23375c;
    selection-color: #ffffff;
}
QTableWidget::item { padding: 4px 6px; }
QTableWidget::item:selected { background: #23375c; color: #ffffff; }
QHeaderView::section {
    background: #1e242c;
    color: #9aa3b2;
    padding: 6px;
    border: none;
    border-bottom: 1px solid #262c35;
    font-weight: 600;
}
QTableCornerButton::section { background: #1e242c; border: none; }

QGroupBox {
    border: 1px solid #262c35;
    border-radius: 8px;
    margin-top: 14px;
    padding: 12px 10px 10px 10px;
}
QGroupBox::title {
    subcontrol-origin: margin;
    left: 12px;
    padding: 0 4px;
    color: #9aa3b2;
}

QCheckBox { spacing: 8px; }
QCheckBox::indicator {
    width: 16px;
    height: 16px;
    border-radius: 4px;
    border: 1px solid #3a424e;
    background: #1b1f26;
}
QCheckBox::indicator:hover { border-color: #4c8dff; }
QCheckBox::indicator:checked { background: #2f6fe0; border-color: #2f6fe0; }
QRadioButton { spacing: 8px; }
QRadioButton::indicator {
    width: 16px;
    height: 16px;
    border-radius: 8px;
    border: 1px solid #3a424e;
    background: #1b1f26;
}
QRadioButton::indicator:checked { background: #2f6fe0; border-color: #2f6fe0; }

QProgressBar {
    border: 1px solid #262c35;
    border-radius: 6px;
    background: #171a20;
    text-align: center;
    min-height: 18px;
}
QProgressBar::chunk { background: #2f6fe0; border-radius: 5px; }

QPlainTextEdit {
    background: #171a20;
    border: 1px solid #262c35;
    border-radius: 8px;
    padding: 6px;
}

QStatusBar { color: #8b94a3; }
QStatusBar::item { border: none; }

QScrollBar:vertical { background: transparent; width: 10px; margin: 2px; }
QScrollBar::handle:vertical { background: #333b47; border-radius: 5px; min-height: 24px; }
QScrollBar::handle:vertical:hover { background: #414b5a; }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
QScrollBar:horizontal { background: transparent; height: 10px; margin: 2px; }
QScrollBar::handle:horizontal { background: #333b47; border-radius: 5px; min-width: 24px; }
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal { width: 0; }

QToolTip {
    background: #232a34;
    color: #e6e8eb;
    border: 1px solid #3a424e;
    padding: 4px 6px;
}
"""
