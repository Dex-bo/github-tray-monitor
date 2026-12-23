# GitHub Tray Monitor

## Run (Python 3.9+)
    pip install -r requirements.txt
    python main.py

It detaches from the terminal, so you can close VS Code. Errors go to
`~/.github_tray_monitor/app.log`. Use `python main.py --foreground` to debug.

## Use
1. Add `owner/repo` (or paste the GitHub URL).
2. Tick **Start at login**.
3. Closing the window keeps it in the tray; use **Quit** in the tray menu to exit.

The first check records the latest commit; later commits notify you, including ones
made while the computer was off. Only the default branch is watched.

## Token
Without one, GitHub allows 60 requests per hour: at the 120 s interval that is
enough for only about 2 busy repos. Add a fine-grained token (read-only
"Contents" permission) for private repos and a 5,000 per hour limit.

## Build an executable
    pip install pyinstaller
    pyinstaller --noconsole --onefile --name GitHubTrayMonitor main.py
Run the executable from its final location, then tick **Start at login**.

## Notes
- GNOME needs the AppIndicator extension to show tray icons.
- macOS may not show notifications from an unbundled script.
