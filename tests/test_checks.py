import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pytest

from checks import analyze, detect_project_type
from scanner import ScanError, parse_url


def make_repo(files, readme=""):
    readme_path = next((f for f in files if f.lower().startswith("readme")), None)
    return {"files": files, "readme_path": readme_path, "readme_text": readme}


def test_detect_python_project():
    assert detect_project_type(["app.py", "utils.py"]) == "Python"


def test_detect_static_website():
    assert detect_project_type(["index.html", "style.css", "script.js"]) == "Static website"


def test_missing_readme_is_reported():
    result = analyze(make_repo(["app.py"]))
    names = [issue["name"] for issue in result["issues"]]
    assert "README file exists" in names


def test_tests_folder_is_detected():
    result = analyze(make_repo(["app.py", "tests/test_app.py"]))
    names = [issue["name"] for issue in result["issues"]]
    assert "Automated tests exist" not in names


def test_static_website_skips_python_checks():
    result = analyze(make_repo(["index.html", "style.css", "README.md"], "# Site"))
    skipped = [c["name"] for c in result["skipped"]]
    assert "Automated tests exist" in skipped


def test_score_is_deterministic():
    repo = make_repo(["app.py", "README.md"], "# Title")
    assert analyze(repo)["score"] == analyze(repo)["score"]


def test_parse_url_valid():
    assert parse_url("https://github.com/pallets/flask") == ("pallets", "flask")


def test_parse_url_strips_git_suffix():
    assert parse_url("https://github.com/user/repo.git") == ("user", "repo")


def test_parse_url_rejects_github_pages_link():
    with pytest.raises(ScanError):
        parse_url("https://user.github.io/site/")


def test_parse_url_rejects_invalid_text():
    with pytest.raises(ScanError):
        parse_url("not a url")