"""Check indentation and flag unsafe Flask production settings."""
import ast
import io
import tabnanny
import tokenize
from pathlib import Path

paths = [Path("app.py"), Path("init_db.py"), Path("test_calculator.py")]
for directory in ("models", "routes", "tests"):
    paths.extend(sorted(Path(directory).glob("*.py")))

errors = []
findings = []
for path in paths:
    with tokenize.open(path) as source:
        code = source.read()
    try:
        tabnanny.process_tokens(tokenize.generate_tokens(io.StringIO(code).readline))
        tree = ast.parse(code, filename=str(path))
    except (SyntaxError, tabnanny.NannyNag, tokenize.TokenError) as exc:
        errors.append(f"{path}: {exc}")
        continue
    for node in ast.walk(tree):
        if isinstance(node, ast.Assign) and isinstance(node.value, ast.Constant):
            if any(isinstance(target, ast.Attribute) and target.attr == "secret_key" for target in node.targets):
                findings.append(f"{path}:{node.lineno} hard-coded Flask secret key")
        if isinstance(node, ast.keyword) and node.arg == "debug":
            if isinstance(node.value, ast.Constant) and node.value.value is True:
                findings.append(f"{path}:{node.lineno} debug mode explicitly enabled")

report = "\n".join([f"{len(paths)} files, {len(errors)} errors, {len(findings)} findings", *errors, *findings])
Path("artifacts").mkdir(exist_ok=True)
Path("artifacts/static-analysis.txt").write_text(report + "\n", encoding="utf-8")
print(report)
raise SystemExit(bool(errors))
