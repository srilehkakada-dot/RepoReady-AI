import ast

MAX_FUNCTION_LINES = 50


def analyze_python(sources):
    """Statically analyze Python source text. Never executes the code."""
    result = {
        "files_checked": 0,
        "syntax_errors": [],
        "unused_imports": [],
        "long_functions": [],
        "public_functions": 0,
        "documented_functions": 0,
    }

    for path, text in sources.items():
        try:
            tree = ast.parse(text)
        except (SyntaxError, ValueError):
            result["syntax_errors"].append(path)
            continue

        result["files_checked"] += 1

        # Unused imports (skip __init__.py, where imports are often re-exports)
        if not path.endswith("__init__.py"):
            imported = {}
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        imported[(alias.asname or alias.name).split(".")[0]] = node.lineno
                elif isinstance(node, ast.ImportFrom):
                    if node.module == "__future__":
                        continue
                    for alias in node.names:
                        if alias.name != "*":
                            imported[alias.asname or alias.name] = node.lineno
            used = {n.id for n in ast.walk(tree) if isinstance(n, ast.Name)}
            for name, line in imported.items():
                if name not in used:
                    result["unused_imports"].append(f"{path}:{line} ({name})")

        # Function length and docstrings
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                length = (node.end_lineno or node.lineno) - node.lineno + 1
                if length > MAX_FUNCTION_LINES:
                    result["long_functions"].append(f"{path}:{node.lineno} {node.name}() has {length} lines")
                if not node.name.startswith("_") and "test" not in path.lower():
                    result["public_functions"] += 1
                    if ast.get_docstring(node):
                        result["documented_functions"] += 1

    return result