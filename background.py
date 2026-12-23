"""Relaunch detached, so closing VS Code or the terminal does not stop the app."""
import os
import subprocess
import sys
from pathlib import Path

import storage


def detach():
    """Start a detached copy and return True; the caller should then exit."""
    if getattr(sys, "frozen", False) or "--child" in sys.argv or "--foreground" in sys.argv:
        return False
    exe = Path(sys.executable)
    pythonw = exe.with_name("pythonw.exe")
    if sys.platform == "win32" and pythonw.exists():
        exe = pythonw
    command = [str(exe), str(Path(__file__).resolve().with_name("main.py")), "--child"]
    storage.APP_DIR.mkdir(exist_ok=True)
    with open(storage.APP_DIR / "app.log", "a", encoding="utf-8") as log:
        options = dict(stdin=subprocess.DEVNULL, stdout=log, stderr=log,
                       cwd=os.path.expanduser("~"))
        if sys.platform != "win32":
            subprocess.Popen(command, start_new_session=True, **options)
            return True
        flags = subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP
        try:  # also leave the editor's job object, if it allows that
            subprocess.Popen(command, creationflags=flags | subprocess.CREATE_BREAKAWAY_FROM_JOB,
                             **options)
        except OSError:
            subprocess.Popen(command, creationflags=flags, **options)
    return True
