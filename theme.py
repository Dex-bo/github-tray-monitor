"""Flat blue and pink dark theme."""
QSS = """
QWidget { color: #EEF0FF; font-family: "Segoe UI", "Helvetica Neue", sans-serif; font-size: 13px; }
QWidget#root, QMenu, QMessageBox { background: #0F1226; }
QWidget#body, QScrollArea, QScrollArea > QWidget { background: transparent; border: none; }
QMenu { border: 1px solid #2E345C; padding: 4px; }
QMenu::item { padding: 6px 24px; border-radius: 4px; }
QMenu::item:selected { background: #2E345C; }
QLabel#title { font-size: 24px; font-weight: 700; }
QLabel#muted { color: #A3A9CE; }
QLabel#error { color: #FF9B9B; }
QLabel#repo { font-size: 15px; font-weight: 600; color: #8FB0FF; }
QLabel#badge { background: #FF5FA8; color: #0F1226; border-radius: 9px;
               padding: 1px 9px; font-weight: 700; font-size: 11px; }
QFrame#card { background: #181C37; border: 1px solid #262B4F; border-radius: 12px; }
QFrame#card:hover { border-color: #4C7DFF; }
QFrame#card[unread="true"] { border-color: #FF5FA8; }
QLineEdit, QSpinBox { background: #181C37; border: 1px solid #2E345C; border-radius: 8px;
                      padding: 9px 12px; selection-background-color: #4C7DFF; }
QLineEdit:focus, QSpinBox:focus { border-color: #4C7DFF; }
QPushButton { background: #222747; border: 1px solid #222747; border-radius: 8px;
              padding: 8px 14px; font-weight: 600; }
QPushButton:hover { background: #2E345C; }
QPushButton:focus { border-color: #8FB0FF; }
QPushButton:pressed { background: #394071; }
QPushButton#quiet { background: transparent; border-color: transparent; color: #A3A9CE; }
QPushButton#quiet:hover { background: #222747; color: #FF8FC2; }
QPushButton#quiet:focus { border-color: #8FB0FF; }
QPushButton#primary { color: #0F1226; border-color: transparent;
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #6A94FF, stop:1 #FF6FB1); }
QPushButton#primary:hover, QPushButton#primary:focus { border-color: white; }
QScrollBar:vertical { background: transparent; width: 8px; }
QScrollBar::handle:vertical { background: #2E345C; border-radius: 4px; min-height: 30px; }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
"""
