import time

import requests


class GitHubError(Exception):
    pass


class RateLimited(GitHubError):
    pass


def summary(c):
    info = c["commit"]
    return {"title": (info["message"].splitlines() or [""])[0],
            "author": info["author"]["name"], "date": info["committer"]["date"],
            "url": c["html_url"]}


def check(repo, state, token):
    """Return (new_state, new_commits, more). The first check only records a baseline."""
    headers = {"Accept": "application/vnd.github+json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    if state.get("etag") and "last" in state:
        headers["If-None-Match"] = state["etag"]
    r = requests.get(f"https://api.github.com/repos/{repo}/commits",
                     headers=headers, params={"per_page": 30}, timeout=15)

    if r.status_code == 304:
        return state, [], False
    if r.status_code == 409:  # empty repository
        return {"sha": "", "etag": "", "last": None}, [], False
    if r.status_code == 429 or (r.status_code == 403 and (
            r.headers.get("x-ratelimit-remaining") == "0" or "retry-after" in r.headers)):
        wait = int(r.headers.get("retry-after", 0)) or max(
            int(r.headers.get("x-ratelimit-reset", 0)) - int(time.time()), 60)
        raise RateLimited(f"Rate limited, retry in {wait // 60 + 1} min")
    if r.status_code != 200:
        reason = {401: "Invalid token", 404: "Not found (private repo needs a token)"}
        raise GitHubError(reason.get(r.status_code, f"HTTP {r.status_code}"))

    commits = r.json()
    new_state = {"sha": commits[0]["sha"] if commits else "",
                 "etag": r.headers.get("etag", ""),
                 "last": summary(commits[0]) if commits else None}
    old = state.get("sha")
    if old is None:
        return new_state, [], False
    shas = [c["sha"] for c in commits]
    if old in shas:
        return new_state, commits[:shas.index(old)], False
    # More than 30 new commits, a force push, or a previously empty repo
    return new_state, commits, bool(old)
