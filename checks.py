import re

from code_quality import analyze_python

TEST_RE = re.compile(
    r"(^|/)(tests?|__tests__)(/|$)|(^|/)test_[^/]+\.py$|_test\.py$|\.(test|spec)\.(js|jsx|ts|tsx)$",
    re.I,
)
CATEGORIES = ["Documentation", "Testing", "Configuration", "Structure", "Code quality"]


def detect_project_type(files):
    lower = [f.lower() for f in files]
    py = sum(f.endswith(".py") for f in lower)
    web = sum(f.endswith((".html", ".css", ".js", ".jsx", ".ts", ".tsx")) for f in lower)
    if py > 0 and py >= web:
        return "Python"
    if "package.json" in lower:
        return "Node.js"
    if web > 0:
        return "Static website"
    return "General"


def _item(category, name, points, passed, evidence, fix, applicable=True):
    return {
        "category": category,
        "name": name,
        "points": points,
        "passed": passed,
        "evidence": evidence,
        "fix": fix,
        "applicable": applicable,
    }


def _severity(points):
    return "high" if points >= 15 else "medium" if points >= 8 else "low"


def _examples(items, limit=3):
    shown = ", ".join(items[:limit])
    extra = len(items) - limit
    return shown + (f" and {extra} more" if extra > 0 else "")


def analyze(repo):
    files = repo["files"]
    readme = repo["readme_text"]
    has_readme = bool(repo["readme_path"])
    ptype = detect_project_type(files)
    is_code = ptype in ("Python", "Node.js")
    root_files = [f for f in files if "/" not in f]
    root_lower = [f.lower() for f in root_files]
    headings = " ".join(re.findall(r"^\s{0,3}#{1,6}\s*(.+)$", readme, re.M)).lower()
    words = len(readme.split())
    checks = []

    # ---------- Documentation (30) ----------
    checks.append(_item(
        "Documentation", "README file exists", 10, has_readme,
        "A README file was found in the repository root." if has_readme
        else "No file named README was found in the repository root.",
        "Create a README.md that explains what the project does and how to run it.",
    ))
    checks.append(_item(
        "Documentation", "README is detailed enough", 5, has_readme and words >= 80,
        f"The README contains {words} words (minimum recommended: 80)." if has_readme
        else "There is no README to evaluate.",
        "Expand the README with a project overview, features, and setup instructions.",
    ))
    has_install = bool(re.search(r"install|setup|set up|getting started|requirements", headings))
    checks.append(_item(
        "Documentation", "README has installation instructions", 5, has_readme and has_install,
        "An installation or setup heading was found." if has_install
        else "No heading such as Installation, Setup, or Getting Started was found in the README.",
        "Add an 'Installation' section with the exact commands needed to set up the project.",
        applicable=is_code,
    ))
    has_usage = bool(re.search(r"usage|how to use|run|demo|example|features|overview", headings))
    checks.append(_item(
        "Documentation", "README explains usage or features", 5, has_readme and has_usage,
        "A usage, features, or demo heading was found." if has_usage
        else "No heading such as Usage, Features, or Demo was found in the README.",
        "Add a 'Usage' or 'Features' section with examples or screenshots.",
    ))
    has_license = any(f.startswith("license") or f.startswith("licence") for f in root_lower)
    checks.append(_item(
        "Documentation", "LICENSE file exists", 5, has_license,
        "A LICENSE file was found." if has_license else "No LICENSE file was found in the repository root.",
        "Add a license (for example MIT) so others know how they may use your code.",
    ))

    # ---------- Testing (25) ----------
    test_files = [f for f in files if TEST_RE.search(f)]
    checks.append(_item(
        "Testing", "Automated tests exist", 20, bool(test_files),
        f"Found {len(test_files)} test file(s), for example: {test_files[0]}" if test_files
        else f"Scanned {len(files)} files and found none matching test patterns (tests/ folder, test_*.py, *.test.js).",
        "Add a tests/ folder with unit tests for your core functions (pytest for Python, Jest for JavaScript).",
        applicable=is_code,
    ))
    has_ci = any(f.startswith(".github/workflows/") for f in files)
    checks.append(_item(
        "Testing", "Continuous integration is configured", 5, has_ci,
        "A GitHub Actions workflow was found." if has_ci else "No workflow files found in .github/workflows/.",
        "Add a GitHub Actions workflow that runs your tests on every push.",
        applicable=is_code,
    ))

    # ---------- Configuration (25) ----------
    dep_names = {
        "Python": {"requirements.txt", "pyproject.toml", "setup.py", "pipfile", "environment.yml"},
        "Node.js": {"package.json"},
    }.get(ptype, set())
    found_deps = [f for f in root_files if f.lower() in dep_names]
    checks.append(_item(
        "Configuration", "Dependencies are declared", 15, bool(found_deps),
        f"Found: {', '.join(found_deps)}" if found_deps
        else f"None of these files were found in the root: {', '.join(sorted(dep_names)) or 'n/a'}.",
        "Add a requirements.txt (Python) or package.json (Node.js) listing every dependency.",
        applicable=is_code,
    ))
    has_gitignore = ".gitignore" in root_lower
    checks.append(_item(
        "Configuration", ".gitignore file exists", 10, has_gitignore,
        "A .gitignore file was found." if has_gitignore else "No .gitignore file was found in the repository root.",
        "Add a .gitignore so temporary files, virtual environments, and secrets are not committed.",
    ))

    # ---------- Structure (20) ----------
    organized = len(files) <= 6 or any("/" in f for f in files)
    checks.append(_item(
        "Structure", "Files are organized into folders", 5, organized,
        "The repository uses folders to organize its files." if organized
        else f"All {len(files)} files are in the root folder.",
        "Group related files into folders such as src/, tests/, docs/, or assets/.",
    ))
    checks.append(_item(
        "Structure", "Root folder is not cluttered", 5, len(root_files) <= 15,
        f"The root folder contains {len(root_files)} files (recommended: 15 or fewer).",
        "Move source files and assets into subfolders to keep the root clean.",
    ))
    env_files = [
        f for f in files
        if (f.split("/")[-1].lower() == ".env" or f.split("/")[-1].lower().startswith(".env."))
        and not f.lower().endswith((".example", ".sample", ".template"))
    ]
    checks.append(_item(
        "Structure", "No environment files committed", 10, not env_files,
        "No .env files were found in the repository." if not env_files
        else f"Environment file(s) found: {', '.join(env_files)}. Contents are intentionally not displayed.",
        "Remove the file from the repository, add it to .gitignore, and rotate any secrets it contained.",
    ))

    # ---------- Code quality (25) ----------
    quality = analyze_python(repo.get("py_sources", {}))
    q_ok = ptype == "Python" and (quality["files_checked"] + len(quality["syntax_errors"])) > 0

    checks.append(_item(
        "Code quality", "Python files have valid syntax", 5, not quality["syntax_errors"],
        f"All {quality['files_checked']} Python files parsed successfully." if not quality["syntax_errors"]
        else f"Syntax errors found in: {_examples(quality['syntax_errors'])}",
        "Fix the syntax errors so the files can be parsed and run.",
        applicable=q_ok,
    ))
    checks.append(_item(
        "Code quality", "No unused imports", 8, not quality["unused_imports"],
        "No unused imports were detected." if not quality["unused_imports"]
        else f"{len(quality['unused_imports'])} unused import(s): {_examples(quality['unused_imports'])}",
        "Remove imports that are never used to keep the code clean.",
        applicable=q_ok,
    ))
    checks.append(_item(
        "Code quality", "Functions are a reasonable length", 7, not quality["long_functions"],
        "No function is longer than 50 lines." if not quality["long_functions"]
        else f"{len(quality['long_functions'])} long function(s): {_examples(quality['long_functions'])}",
        "Split long functions into smaller helper functions that each do one thing.",
        applicable=q_ok,
    ))
    total_pub = quality["public_functions"]
    documented = quality["documented_functions"]
    docs_ok = total_pub == 0 or documented / total_pub >= 0.6
    checks.append(_item(
        "Code quality", "Public functions have docstrings", 5, docs_ok,
        f"{documented} of {total_pub} public functions have docstrings (minimum recommended: 60%).",
        "Add a one-line docstring to each public function explaining what it does.",
        applicable=q_ok,
    ))

    # ---------- Scoring ----------
    applicable = [c for c in checks if c["applicable"]]
    total = sum(c["points"] for c in applicable)
    earned = sum(c["points"] for c in applicable if c["passed"])
    score = round(100 * earned / total) if total else 0
    label = ("Excellent" if score >= 85 else "Good" if score >= 70
             else "Needs improvement" if score >= 50 else "Critical")

    categories = {}
    for cat in CATEGORIES:
        items = [c for c in applicable if c["category"] == cat]
        cat_total = sum(c["points"] for c in items)
        cat_earned = sum(c["points"] for c in items if c["passed"])
        if cat_total:
            categories[cat] = {
                "earned": cat_earned,
                "total": cat_total,
                "pct": round(100 * cat_earned / cat_total),
            }

    issues = sorted((c for c in applicable if not c["passed"]), key=lambda c: -c["points"])
    for c in issues:
        c["severity"] = _severity(c["points"])

    return {
        "score": score,
        "label": label,
        "project_type": ptype,
        "categories": categories,
        "issues": issues,
        "passed": [c for c in applicable if c["passed"]],
        "skipped": [c for c in checks if not c["applicable"]],
    }