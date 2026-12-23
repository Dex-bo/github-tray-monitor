"""Start at login: Windows registry, macOS LaunchAgent, Linux XDG autostart."""
import plistlib
import sys
from pathlib import Path

NAME = "GitHubTrayMonitor"
RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
PLIST = Path.home() / "Library/LaunchAgents/com.github-tray-monitor.plist"
DESKTOP = Path.home() / ".config/autostart/github-tray-monitor.desktop"


def _command():
    if getattr(sys, "frozen", False):  # packaged with PyInstaller
        return [sys.executable]
    exe = Path(sys.executable)
    pythonw = exe.with_name("pythonw.exe")  # no console window on Windows
    if sys.platform == "win32" and pythonw.exists():
        exe = pythonw
    return [str(exe), str(Path(__file__).resolve().with_name("main.py")), "--child"]


def is_enabled():
    if sys.platform == "win32":
        import winreg
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY) as key:
                winreg.QueryValueEx(key, NAME)
            return True
        except OSError:
            return False
    return (PLIST if sys.platform == "darwin" else DESKTOP).exists()


def set_enabled(on):
    if sys.platform == "win32":
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY, 0, winreg.KEY_SET_VALUE) as key:
            if on:
                cmd = " ".join(f'"{p}"' for p in _command())
                winreg.SetValueEx(key, NAME, 0, winreg.REG_SZ, cmd)
            elif is_enabled():
                winreg.DeleteValue(key, NAME)
        return
    path = PLIST if sys.platform == "darwin" else DESKTOP
    if not on:
        path.unlink(missing_ok=True)
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    if sys.platform == "darwin":
        path.write_bytes(plistlib.dumps(
            {"Label": "com.github-tray-monitor", "ProgramArguments": _command(),
             "RunAtLoad": True}))
    else:
        cmd = " ".join(f'"{p}"' for p in _command())
        path.write_text(f"[Desktop Entry]\nType=Application\nName=GitHub Tray Monitor\nExec={cmd}\n",
                        encoding="utf-8")
