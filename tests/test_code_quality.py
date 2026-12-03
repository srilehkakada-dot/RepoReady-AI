import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from code_quality import analyze_python


def test_detects_unused_import():
    result = analyze_python({"a.py": "import os\n\nprint('hi')\n"})
    assert len(result["unused_imports"]) == 1


def test_used_import_is_not_flagged():
    result = analyze_python({"a.py": "import os\n\nprint(os.getcwd())\n"})
    assert result["unused_imports"] == []


def test_detects_syntax_error():
    result = analyze_python({"a.py": "def broken(:\n"})
    assert result["syntax_errors"] == ["a.py"]


def test_detects_long_function():
    body = "\n".join(f"    x{i} = {i}" for i in range(60))
    result = analyze_python({"a.py": "def big():\n" + body + "\n"})
    assert len(result["long_functions"]) == 1


def test_docstring_counting():
    code = 'def a():\n    """Doc."""\n\ndef b():\n    pass\n'
    result = analyze_python({"a.py": code})
    assert result["public_functions"] == 2
    assert result["documented_functions"] == 1