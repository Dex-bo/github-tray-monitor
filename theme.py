"""Blue and pink 3D look. Raised items have a thick bottom edge that sinks when pressed."""
COMMON = dict(blue="#2F63E8", pink="#C93280", blue_edge="#1C3F9E", pink_edge="#86195A")
LIGHT = dict(COMMON, bg1="#E6EEFF", bg2="#FFE6F3", card1="#FFFFFF", card2="#F1F4FD",
             text="#1B2140", muted="#545D80", line="#D3DAF0", edge="#AAB6DE",
             bad="#B42318")
DARK = dict(COMMON, bg1="#121735", bg2="#2A1230", card1="#2A3158", card2="#1F2547",
            text="#F0F2FF", muted="#B1B9DC", line="#414A7A", edge="#080B1C",
            bad="#FF9B90")


def stylesheet(c):
    return QSS.format(**c)


QSS = """
QWidget {{ color: {text}; font-size: 13px; }}
QWidget#root {{ background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 {bg1}, stop:1 {bg2}); }}
QWidget#body, QScrollArea, QScrollArea > QWidget {{ background: transparent; border: none; }}
QMenu, QMessageBox, QComboBox QAbstractItemView {{ background: {card1}; color: {text}; }}
QMenu::item:selected {{ background: {blue}; color: white; }}
QLabel#title {{ font-size: 24px; font-weight: 800; }}
QLabel#muted {{ color: {muted}; }}
QLabel#error {{ color: {bad}; }}
QLabel#repo {{ font-size: 16px; font-weight: 700; }}
QFrame#card {{ background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 {card1}, stop:1 {card2});
  border: 1px solid {line}; border-bottom: 5px solid {edge}; border-radius: 14px; }}
QFrame#card[unread="true"] {{ border-color: {pink}; border-bottom-color: {pink_edge}; }}
QLineEdit, QSpinBox, QComboBox {{ background: {card2}; border: 1px solid {line};
  border-top: 3px solid {edge}; border-radius: 10px; padding: 7px 10px; }}
QLineEdit:focus, QSpinBox:focus, QComboBox:focus {{ border-color: {blue}; }}
QPushButton {{ background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 {card1}, stop:1 {card2});
  border: 1px solid {line}; border-bottom: 4px solid {edge}; border-radius: 10px;
  padding: 6px 14px; font-weight: 600; }}
QPushButton:hover, QPushButton:focus {{ border-color: {blue}; }}
QPushButton#primary {{ color: white; border-color: {blue_edge};
  background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 {blue}, stop:1 {pink}); }}
QPushButton#primary:hover, QPushButton#primary:focus {{ border-color: white; border-bottom-color: {pink_edge}; }}
QPushButton:pressed {{ border-bottom-width: 1px; margin-top: 3px; }}
"""
