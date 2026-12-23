import re
import sys
import threading
import webbrowser

import requests
from PySide6.QtCore import QLockFile, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QFont, QIcon, QPainter, QPixmap
from PySide6.QtWidgets import (QApplication, QCheckBox, QHBoxLayout, QLabel, QLineEdit,
                               QListWidget, QListWidgetItem, QMenu, QMessageBox,
                               QPushButton, QSpinBox, QSystemTrayIcon, QVBoxLayout, QWidget)

import autostart
import github_api
import storage


def make_icon():
    pix = QPixmap(64, 64)
    pix.fill(Qt.transparent)
    p = QPainter(pix)
    p.setRenderHint(QPainter.Antialiasing)
    p.setBrush(QColor("#238636"))
    p.setPen(Qt.NoPen)
    p.drawEllipse(2, 2, 60, 60)
    p.setPen(QColor("white"))
    p.setFont(QFont("Arial", 24, QFont.Bold))
    p.drawText(pix.rect(), Qt.AlignCenter, "GH")
    p.end()
    return QIcon(pix)


class Window(QWidget):
    checked = Signal(str, object, object, bool, str)  # repo, state, commits, more, error
    finished = Signal()

    def __init__(self):
        super().__init__()
        self.cfg = storage.load()
        self.busy = False
        self.last_url = None
        self.status = {}
        self.setWindowTitle("GitHub Tray Monitor")
        self.resize(520, 400)

        layout = QVBoxLayout(self)
        self.entry = QLineEdit(placeholderText="owner/repo or GitHub URL")
        self.entry.returnPressed.connect(self.add_repo)
        self._row(layout, self.entry, self._button("Add", self.add_repo))
        self.list = QListWidget()
        self.list.itemDoubleClicked.connect(lambda i: webbrowser.open(
            f"https://github.com/{i.data(Qt.UserRole)}/commits"))
        layout.addWidget(self.list)
        self._row(layout, self._button("Remove selected", self.remove_repo),
                  self._button("Check now", self.check_now))
        self.token = QLineEdit(storage.get_token(), echoMode=QLineEdit.Password)
        self._row(layout, QLabel("Token (optional)"), self.token,
                  self._button("Save", self.save_token))
        self.interval = QSpinBox(minimum=60, maximum=3600, suffix=" s")
        self.interval.setValue(self.cfg["interval"])
        self.interval.valueChanged.connect(self.set_interval)
        boot = QCheckBox("Start at login")
        boot.setChecked(autostart.is_enabled())
        boot.toggled.connect(autostart.set_enabled)
        self._row(layout, QLabel("Check every"), self.interval, boot)

        self.tray = QSystemTrayIcon(make_icon(), self)
        menu = QMenu(self)
        menu.addAction("Open", self.open_window)
        menu.addAction("Check now", self.check_now)
        menu.addSeparator()
        menu.addAction("Quit", QApplication.quit)
        self.tray.setContextMenu(menu)
        self.tray.setToolTip("GitHub Tray Monitor")
        self.tray.activated.connect(
            lambda reason: reason == QSystemTrayIcon.Trigger and self.open_window())
        self.tray.messageClicked.connect(
            lambda: self.last_url and webbrowser.open(self.last_url))
        self.tray.show()

        self.checked.connect(self.on_checked)
        self.finished.connect(lambda: setattr(self, "busy", False))
        self.timer = QTimer(self, interval=self.cfg["interval"] * 1000)
        self.timer.timeout.connect(self.check_now)
        self.timer.start()
        self.refresh()
        QTimer.singleShot(5000, self.check_now)  # give the network time after login

    def _row(self, layout, *widgets):
        row = QHBoxLayout()
        for w in widgets:
            row.addWidget(w)
        layout.addLayout(row)

    def _button(self, text, slot):
        b = QPushButton(text)
        b.clicked.connect(lambda: slot())
        return b

    def refresh(self):
        selected = self.list.currentItem()
        selected = selected and selected.data(Qt.UserRole)
        self.list.clear()
        for repo in self.cfg["repos"]:
            item = QListWidgetItem(f"{repo}   —   {self.status.get(repo, 'waiting')}")
            item.setData(Qt.UserRole, repo)
            self.list.addItem(item)
            if repo == selected:
                self.list.setCurrentItem(item)

    def add_repo(self):
        text = self.entry.text().strip()
        text = re.sub(r"^(https?://github\.com/|git@github\.com:)", "", text)
        text = text.rstrip("/").removesuffix(".git")
        if not re.fullmatch(r"[A-Za-z0-9-]+/[A-Za-z0-9._-]+", text):
            QMessageBox.warning(self, "Invalid", "Enter it as owner/repo")
            return
        if text.lower() not in (r.lower() for r in self.cfg["repos"]):
            self.cfg["repos"][text] = {}
            storage.save(self.cfg)
            self.refresh()
            self.check_now()
        self.entry.clear()

    def remove_repo(self):
        item = self.list.currentItem()
        if item:
            self.cfg["repos"].pop(item.data(Qt.UserRole), None)
            storage.save(self.cfg)
            self.refresh()

    def save_token(self):
        try:
            storage.set_token(self.token.text().strip())
        except Exception as e:
            QMessageBox.warning(self, "Keychain error", str(e))
            return
        self.check_now()

    def set_interval(self, seconds):
        self.cfg["interval"] = seconds
        self.timer.setInterval(seconds * 1000)
        storage.save(self.cfg)

    def check_now(self):
        if self.busy:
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
        self.status[repo] = error or "OK"
        if state is not None and state != self.cfg["repos"][repo]:
            self.cfg["repos"][repo] = state
            storage.save(self.cfg)
        if commits:
            latest = commits[0]
            author = latest["commit"]["author"]["name"]
            message = (latest["commit"]["message"].splitlines() or [""])[0]
            count = f"{len(commits)}{'+' if more else ''} new commit(s)"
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
