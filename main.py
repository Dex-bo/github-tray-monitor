import re
import sys
import threading
from datetime import datetime, timezone
import webbrowser

import requests
from PySide6.QtCore import QLockFile, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QFont, QIcon, QLinearGradient, QPainter, QPixmap
from PySide6.QtWidgets import (QApplication, QCheckBox, QComboBox, QFormLayout,
                               QGraphicsDropShadowEffect, QFrame, QHBoxLayout,
                               QLabel, QLineEdit, QMenu, QMessageBox, QPushButton,
                               QScrollArea, QSizePolicy, QSpinBox, QStackedWidget,
                               QSystemTrayIcon, QVBoxLayout, QWidget)

import autostart
import github_api
import storage
import theme


def make_icon(unread=False):
    pix = QPixmap(64, 64)
    pix.fill(Qt.transparent)
    p = QPainter(pix)
    p.setRenderHint(QPainter.Antialiasing)
    fill = QLinearGradient(0, 0, 64, 64)
    fill.setColorAt(0, QColor("#2F63E8"))
    fill.setColorAt(1, QColor("#C93280"))
    p.setBrush(fill)
    p.setPen(Qt.NoPen)
    p.drawEllipse(2, 2, 60, 60)
    p.setPen(QColor("white"))
    p.setFont(QFont("Arial", 24, QFont.Bold))
    p.drawText(pix.rect(), Qt.AlignCenter, "GH")
    if unread:
        p.setPen(Qt.NoPen)
        p.setBrush(QColor("#F5A524"))
        p.drawEllipse(40, 0, 24, 24)
    p.end()
    return QIcon(pix)


def ago(iso):
    then = datetime.fromisoformat(iso.replace("Z", "+00:00"))
    s = max(int((datetime.now(timezone.utc) - then).total_seconds()), 0)
    for size, unit in ((86400, "day"), (3600, "hour"), (60, "minute")):
        if s >= size:
            n = s // size
            return f"{n} {unit}{'s' if n > 1 else ''} ago"
    return "just now"


def label(text, name="", wrap=False):
    w = QLabel(text)
    w.setTextFormat(Qt.PlainText)  # commit text must never render as HTML
    w.setObjectName(name)
    if wrap:
        w.setWordWrap(True)
        w.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
    return w


def shadow(widget, blur=22, y=6):
    effect = QGraphicsDropShadowEffect(widget)
    effect.setBlurRadius(blur)
    effect.setOffset(0, y)
    effect.setColor(QColor(20, 20, 70, 80))
    widget.setGraphicsEffect(effect)


def button(text, slot, name=""):
    b = QPushButton(text)
    b.setObjectName(name)
    b.setCursor(Qt.PointingHandCursor)
    b.clicked.connect(lambda: slot())
    if name == "primary":
        shadow(b, 18, 4)
    return b


def row(layout, *items):
    box = QHBoxLayout()
    for item in items:
        if item is None:
            box.addStretch()
        else:
            box.addWidget(item)
    layout.addLayout(box)


class Window(QWidget):
    checked = Signal(str, object, object, bool, str)  # repo, state, commits, more, error
    finished = Signal()

    def __init__(self):
        super().__init__()
        self.cfg = storage.load()
        self.busy = self.again = self.paused = False
        self.last_url = self.removed = self.checked_at = None
        self.status, self.unread = {}, set()
        self.setObjectName("root")
        self.setAttribute(Qt.WA_StyledBackground)
        self.setWindowTitle("GitHub Tray Monitor")
        self.resize(560, 620)
        self.setMinimumSize(440, 420)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(20, 18, 20, 18)
        self.pages = QStackedWidget()
        outer.addWidget(self.pages)
        self.build_home()
        self.build_settings()
        self.build_tray()
        self.apply_theme()
        hints = QApplication.styleHints()
        if hasattr(hints, "colorSchemeChanged"):
            hints.colorSchemeChanged.connect(lambda _: self.apply_theme())
        self.checked.connect(self.on_checked)
        self.finished.connect(self.on_finished)
        self.timer = QTimer(self, interval=self.cfg["interval"] * 1000)
        self.timer.timeout.connect(self.check_now)
        self.timer.start()
        self.refresh()
        QTimer.singleShot(5000, self.check_now)  # give the network time after login

    def page(self):
        w = QWidget(objectName="body")
        layout = QVBoxLayout(w)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(10)
        self.pages.addWidget(w)
        return layout

    def build_home(self):
        layout = self.page()
        row(layout, label("Repositories", "title"), None,
            button("Check now", self.check_now),
            button("Settings", lambda: self.pages.setCurrentIndex(1)))
        self.summary = label("", "muted")
        layout.addWidget(self.summary)
        self.entry = QLineEdit(placeholderText="Paste a GitHub URL or type owner/repo")
        self.entry.returnPressed.connect(self.add_repo)
        self.entry.textChanged.connect(lambda _: self.error.hide())
        row(layout, self.entry, button("Add repository", self.add_repo, "primary"))
        self.error = label("", "error")
        self.error.hide()
        layout.addWidget(self.error)
        scroll = QScrollArea(widgetResizable=True)
        body = QWidget(objectName="body")
        self.cards = QVBoxLayout(body)
        self.cards.setContentsMargins(10, 6, 10, 16)
        self.cards.setSpacing(14)
        scroll.setWidget(body)
        layout.addWidget(scroll, 1)
        self.toast = QWidget()
        box = QVBoxLayout(self.toast)
        box.setContentsMargins(0, 0, 0, 0)
        self.toast_text = label("", "muted")
        row(box, self.toast_text, None, button("Undo", self.undo))
        self.toast.hide()
        self.toast_timer = QTimer(self, singleShot=True, interval=6000)
        self.toast_timer.timeout.connect(self.toast.hide)
        layout.addWidget(self.toast)

    def build_settings(self):
        layout = self.page()
        row(layout, label("Settings", "title"), None,
            button("Back", lambda: self.pages.setCurrentIndex(0)))
        form = QFormLayout()
        form.setSpacing(12)
        self.interval = QSpinBox(minimum=60, maximum=3600, suffix=" seconds")
        self.interval.setValue(self.cfg["interval"])
        self.interval.valueChanged.connect(self.set_interval)
        form.addRow("Check every", self.interval)
        self.mode = QComboBox()
        for text, key in (("Match system", "system"), ("Light", "light"), ("Dark", "dark")):
            self.mode.addItem(text, key)
        self.mode.setCurrentIndex(max(self.mode.findData(self.cfg.get("theme", "system")), 0))
        self.mode.currentIndexChanged.connect(self.set_theme)
        form.addRow("Theme", self.mode)
        self.token = QLineEdit(storage.get_token(), echoMode=QLineEdit.Password)
        form.addRow("GitHub token", self.token)
        layout.addLayout(form)
        layout.addWidget(label("Optional. Needed for private repositories and "
                               "for a higher request limit.", "muted", True))
        self.saved = label("", "muted")
        row(layout, button("Save token", self.save_token, "primary"), self.saved, None)
        boot = QCheckBox("Start at login")
        boot.setChecked(autostart.is_enabled())
        boot.toggled.connect(autostart.set_enabled)
        layout.addWidget(boot)
        layout.addStretch()

    def build_tray(self):
        self.tray = QSystemTrayIcon(make_icon(), self)
        menu = QMenu(self)
        menu.addAction("Open", self.open_window)
        menu.addAction("Check now", self.check_now)
        pause = menu.addAction("Pause checking")
        pause.setCheckable(True)
        pause.toggled.connect(self.set_paused)
        menu.addSeparator()
        menu.addAction("Quit", QApplication.quit)
        self.tray.setContextMenu(menu)
        self.tray.setToolTip("GitHub Tray Monitor")
        self.tray.activated.connect(
            lambda reason: reason == QSystemTrayIcon.Trigger and self.open_window())
        self.tray.messageClicked.connect(
            lambda: self.last_url and webbrowser.open(self.last_url))
        self.tray.show()

    def apply_theme(self):
        mode = self.cfg.get("theme", "system")
        if mode == "system":
            hints = QApplication.styleHints()
            dark = hasattr(hints, "colorScheme") and hints.colorScheme() == Qt.ColorScheme.Dark
        else:
            dark = mode == "dark"
        QApplication.instance().setStyleSheet(
            theme.stylesheet(theme.DARK if dark else theme.LIGHT))

    def set_theme(self):
        self.cfg["theme"] = self.mode.currentData()
        storage.save(self.cfg)
        self.apply_theme()

    def set_paused(self, on):
        self.paused = on
        if on:
            self.timer.stop()
        else:
            self.timer.start()
            self.check_now()
        self.refresh()

    def card(self, repo, state):
        frame = QFrame(objectName="card")
        frame.setProperty("unread", repo in self.unread)
        shadow(frame)
        box = QVBoxLayout(frame)
        box.setContentsMargins(14, 12, 14, 12)
        new = "  (new commits)" if repo in self.unread else ""
        box.addWidget(label(repo + new, "repo", True))
        last = state.get("last")
        if last:
            box.addWidget(label(last["title"], wrap=True))
            box.addWidget(label(f"{last['author']}, {ago(last['date'])}", "muted", True))
        else:
            box.addWidget(label("No commits yet" if "last" in state
                                else "Waiting for first check", "muted"))
        if self.status.get(repo):
            box.addWidget(label(self.status[repo], "error", True))
        row(box, None, button("Remove", lambda: self.remove_repo(repo)),
            button("View commits", lambda: self.view(repo)))
        return frame

    def refresh(self):
        while self.cards.count():
            widget = self.cards.takeAt(0).widget()
            if widget:
                widget.deleteLater()
        for repo, state in self.cfg["repos"].items():
            self.cards.addWidget(self.card(repo, state))
        if not self.cfg["repos"]:
            empty = label("Add your first repository above.\nYou’ll get a notification "
                          "when someone commits to it.", "muted", True)
            empty.setAlignment(Qt.AlignCenter)
            self.cards.addWidget(empty)
        self.cards.addStretch()
        n = len(self.cfg["repos"])
        text = f"Watching {n} repositor{'y' if n == 1 else 'ies'}."
        if self.paused:
            text += " Checking is paused."
        elif self.busy:
            text += " Checking now…"
        elif self.checked_at:
            text += f" Last checked at {self.checked_at}."
        self.summary.setText(text)
        self.tray.setIcon(make_icon(bool(self.unread)))

    def view(self, repo):
        webbrowser.open(f"https://github.com/{repo}/commits")
        self.unread.discard(repo)
        self.refresh()

    def on_finished(self):
        self.busy = False
        self.checked_at = datetime.now().strftime("%H:%M")
        self.refresh()
        if self.again:
            self.again = False
            self.check_now()

    def undo(self):
        if self.removed:
            repo, state = self.removed
            self.cfg["repos"].setdefault(repo, state)
            self.removed = None
            storage.save(self.cfg)
            self.toast.hide()
            self.refresh()

    def add_repo(self):
        text = self.entry.text().strip()
        text = re.sub(r"^(https?://github\.com/|git@github\.com:)", "", text)
        text = text.rstrip("/").removesuffix(".git")
        if not re.fullmatch(r"[A-Za-z0-9-]+/[A-Za-z0-9._-]+", text):
            self.error.setText("That doesn’t look like a repository. Use owner/repo.")
            self.error.show()
            return
        if text.lower() not in (r.lower() for r in self.cfg["repos"]):
            self.cfg["repos"][text] = {}
            storage.save(self.cfg)
            self.refresh()
            self.check_now()
        else:
            self.error.setText("You’re already watching that repository.")
            self.error.show()
            return
        self.entry.clear()

    def remove_repo(self, repo):
        self.removed = (repo, self.cfg["repos"].pop(repo))
        self.unread.discard(repo)
        storage.save(self.cfg)
        self.toast_text.setText(f"Removed {repo}")
        self.toast.show()
        self.toast_timer.start()
        self.refresh()

    def save_token(self):
        try:
            storage.set_token(self.token.text().strip())
        except Exception as e:
            QMessageBox.warning(self, "Keychain error", str(e))
            return
        self.saved.setText("Token saved")
        self.check_now()

    def set_interval(self, seconds):
        self.cfg["interval"] = seconds
        self.timer.setInterval(seconds * 1000)
        storage.save(self.cfg)

    def check_now(self):
        if self.busy:
            self.again = True
            return
        self.busy = True
        repos = {k: dict(v) for k, v in self.cfg["repos"].items()}
        threading.Thread(target=self.worker, args=(repos, storage.get_token()),
                         daemon=True).start()

    def worker(self, repos, token):
        try:
            for repo, state in repos.items():
                try:
                    self.checked.emit(repo, *github_api.check(repo, state, token), "")
                except github_api.RateLimited as e:
                    self.checked.emit(repo, None, [], False, str(e))
                    break
                except requests.RequestException:
                    self.checked.emit(repo, None, [], False, "Network error")
                except Exception as e:
                    self.checked.emit(repo, None, [], False, str(e))
        finally:
            self.finished.emit()

    def on_checked(self, repo, state, commits, more, error):
        if repo not in self.cfg["repos"]:
            return  # removed while checking
        self.status[repo] = error
        if state is not None and state != self.cfg["repos"][repo]:
            self.cfg["repos"][repo] = state
            storage.save(self.cfg)
        if commits:
            latest = commits[0]
            author = latest["commit"]["author"]["name"]
            message = (latest["commit"]["message"].splitlines() or [""])[0]
            count = f"{len(commits)}{'+' if more else ''} new commit(s)"
            self.unread.add(repo)
            self.last_url = latest["html_url"]
            self.tray.showMessage(f"{repo}: {count}", f"{author}: {message}",
                                  QSystemTrayIcon.Information, 10000)
        self.refresh()

    def open_window(self):
        self.showNormal()
        self.raise_()
        self.activateWindow()

    def closeEvent(self, event):
        if self.tray.isVisible():  # closing only hides to the tray
            event.ignore()
            self.hide()
        else:
            QApplication.quit()


def main():
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    app.setQuitOnLastWindowClosed(False)
    app.setWindowIcon(make_icon())
    storage.APP_DIR.mkdir(exist_ok=True)
    lock = QLockFile(str(storage.APP_DIR / "app.lock"))
    lock.setStaleLockTime(0)
    if not lock.tryLock(100):
        QMessageBox.information(None, "GitHub Tray Monitor", "It is already running.")
        return 0
    window = Window()
    if not window.cfg["repos"] or not QSystemTrayIcon.isSystemTrayAvailable():
        window.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
