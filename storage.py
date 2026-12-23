"""Settings in ~/.github_tray_monitor/config.json; the token in the OS keychain."""
import json
import os
from pathlib import Path

import keyring

APP_DIR = Path.home() / ".github_tray_monitor"
CONFIG = APP_DIR / "config.json"


def load():
    data = {"interval": 120, "repos": {}}  # repos: {"owner/name": {sha, etag}}
    try:
        data.update(json.loads(CONFIG.read_text(encoding="utf-8")))
    except FileNotFoundError:
        pass
    except (OSError, ValueError):
        if CONFIG.exists():  # keep the damaged file for recovery
            os.replace(CONFIG, CONFIG.with_suffix(".bad"))
    return data


def save(data):
    APP_DIR.mkdir(exist_ok=True)
    tmp = CONFIG.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, indent=2), encoding="utf-8")
    os.replace(tmp, CONFIG)


def get_token():
    try:
        return keyring.get_password("github-tray-monitor", "token") or ""
    except Exception:
        return ""


def set_token(token):
    keyring.set_password("github-tray-monitor", "token", token)
