import os
import re
import requests

API = "https://api.github.com"


class ScanError(Exception):
    """Raised for problems the user can understand and fix."""


def _headers():
    headers = {"Accept": "application/vnd.github+json"}
    token = os.getenv("GITHUB_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"
    return headers


def _get(url):
    try:
        r = requests.get(url, headers=_headers(), timeout=20)
    except requests.RequestException:
        raise ScanError("Could not reach GitHub. Please check your internet connection and try again.")
    if r.status_code == 404:
        raise ScanError("Repository not found. Please make sure it exists and is public.")
    if r.status_code == 409:
        raise ScanError("This repository is empty. Add some files and try again.")
    if r.status_code in (403, 429):
        raise ScanError("GitHub rate limit reached. Please wait a few minutes and try again.")
    if not r.ok:
        raise ScanError(f"GitHub returned an unexpected error ({r.status_code}). Please try again.")
    return r.json()


def parse_url(url):
    url = url.strip()
    if "github.io" in url:
        raise ScanError(
            "This looks like a GitHub Pages website link. Please paste the repository link instead, "
            "for example: https://github.com/username/repository"
        )
    m = re.match(r"^(?:https?://)?(?:www\.)?github\.com/([^/\s]+)/([^/\s#?]+)", url)
    if not m:
        raise ScanError(
            "Please enter a valid GitHub repository URL, "
            "for example: https://github.com/username/repository"
        )
    owner, repo = m.group(1), m.group(2)
    if repo.endswith(".git"):
        repo = repo[:-4]
    return owner, repo


def _fetch_raw(owner, repo, branch, path):
    try:
        raw = requests.get(
            f"https://raw.githubusercontent.com/{owner}/{repo}/{branch}/{path}",
            timeout=15,
        )
        if raw.ok and len(raw.content) <= 100_000:
            return raw.text
    except requests.RequestException:
        pass
    return None


def scan_repository(url):
    owner, repo = parse_url(url)
    info = _get(f"{API}/repos/{owner}/{repo}")
    branch = info["default_branch"]
    tree = _get(f"{API}/repos/{owner}/{repo}/git/trees/{branch}?recursive=1")
    files = [x["path"] for x in tree.get("tree", []) if x["type"] == "blob"]

    readme_path = next(
        (f for f in files if "/" not in f and f.lower().startswith("readme")), None
    )
    readme_text = _fetch_raw(owner, repo, branch, readme_path) or "" if readme_path else ""

    py_paths = [
        f for f in files
        if f.endswith(".py")
        and not any(skip in f for skip in (".venv/", "site-packages/", "node_modules/"))
    ][:40]
    py_sources = {}
    for path in py_paths:
        text = _fetch_raw(owner, repo, branch, path)
        if text is not None:
            py_sources[path] = text

    return {
        "owner": owner,
        "repo": repo,
        "branch": branch,
        "files": files,
        "readme_path": readme_path,
        "readme_text": readme_text,
        "py_sources": py_sources,
        "description": info.get("description") or "No description provided.",
        "language": info.get("language") or "Not detected",
        "stars": info.get("stargazers_count", 0),
        "url": info.get("html_url", f"https://github.com/{owner}/{repo}"),
    }