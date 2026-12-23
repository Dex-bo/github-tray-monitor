"""Light and dark colours, and the stylesheet built from them."""
LIGHT = dict(bg="#F5F7FA", card="#FFFFFF", text="#17202E", muted="#5C687A",
             line="#DCE2EA", accent="#2557D6", on="#FFFFFF", bad="#B42318")
DARK = dict(bg="#141B26", card="#1D2634", text="#E8EDF5", muted="#9AA7BA",
            line="#313D50", accent="#7AA2FF", on="#0F1724", bad="#FF9B90")

QSS = """
QWidget {{ color: {text}; font-size: 13px; }}
QWidget#root, QWidget#body {{ background: {bg}; }}
QScrollArea {{ background: transparent; border: none; }}
QLabel#title {{ font-size: 22px; font-weight: 600; }}
QLabel#muted {{ color: {muted}; }}
QLabel#error {{ color: {bad}; }}
QFrame#card {{ background: {card}; border: 1px solid {line}; border-radius: 8px; }}
QFrame#card[unread="true"] {{ border-left: 4px solid {accent}; }}
QLabel#repo {{ font-size: 15px; font-weight: 600; }}
QLineEdit, QSpinBox {{ background: {card}; border: 1px solid {line};
                       border-radius: 6px; padding: 7px 9px; }}
QPushButton {{ background: {card}; border: 1px solid {line};
               border-radius: 6px; padding: 7px 14px; }}
QPushButton:hover, QPushButton:focus, QLineEdit:focus, QSpinBox:focus {{ border-color: {accent}; }}
QPushButton#primary {{ background: {accent}; color: {on}; border-color: {accent}; }}
"""
