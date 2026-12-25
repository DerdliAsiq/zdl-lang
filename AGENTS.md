# ZDL (ZeroDay Language)

Python-inspired educational `.zd` language compiled to Python bytecode. Zero runtime dependencies; supports CPython 3.10+ and PyPy. Docs, comments and docstrings are in Turkish; identifiers and error messages are in English. See `CLAUDE.md` for fuller architecture notes and `SPEC.md` for the language spec.

## Commands

- `python main.py [file.zd]` (REPL / run; shortcut for `run`), `python main.py check <files...>` (syntax + undefined names, no execution), `python main.py fmt <files...> [--check]`, `python main.py test [path]` (unittest + `tests/**/*.zd` assert files), `python main.py lsp`. `pip install -e .` adds the `zdl` console script.
- Full suite: `python -m unittest discover -s tests`; one test: `python -m unittest tests.test_tooling.CheckerTests.test_valid_program`.
- CI test job (Linux/Windows × Python 3.10, 3.14, pypy3.11; `PYTHONUTF8=1`): unittest + `python main.py check examples/*.zd` + `python main.py fmt --check examples/*.zd`.

## Invariants enforced by tests (easy to break silently)

- Every `examples/*.zd` needs an entry in `ExampleFileTests.EXPECTED` in `tests/test_examples.py` (plus `immutable_err.zd` special case); >80 `zdl` code blocks in `README.md` must parse.
- Current version (`0.6.0`) is hardcoded in `zdl/__init__.py`, `pyproject.toml`, `tests/test_examples.py::DocumentationTests.test_version_and_changelog`, `tests/test_tooling.py`, `README.md`, `SPEC.md`, `vscode-extension/package.json` (+ `package-lock.json`) and `## [0.6.0]` in `CHANGELOG.md`.
- New keywords/builtins must be added to `vscode-extension/syntaxes/zdl.tmLanguage.json` (`tests/test_vscode_extension.py` diffs against `KEYWORDS` + builtins).
- Every member of a `zdl/libs/*` library must appear in its README table row under `### İçe Aktarılan Kütüphaneler` (`tests/test_libs.py`; headings are part of the test).
- A new AST node that binds names or opens a block needs branches in `checker.py` `Analysis._hoist` / `_visit`; `lsp.py` reuses that `Analysis` and keeps the last valid one while source does not parse.

## Architecture gotchas

- Pipeline: `Lexer` -> `Parser` -> `Compiler` (ZDL AST -> Python AST) -> `Evaluator` (`exec` in a real module dict, needed for PyPy optimization). String interpolation uses a nested Lexer/Parser in `parser.parse_string_token`; `|>` joins lines in the lexer.
- Each ZDL variable compiles to a unique `name#id` Python variable; block scope, shadowing and immutability are resolved at compile time. `$`-prefixed helpers live in `runtime.HELPERS`. Python line numbers index `Unit.positions`: reserve the position of a function/lambda/comprehension before compiling its body, or PyPy loses lines smaller than the function's own.
- `runtime.convert` prevents raw Python tracebacks from reaching users. `ZdlRuntimeError` with `type_name` is a data error (`catch` handles it); without one it is a programming error (`catch` must not hide it). Python-only methods must go through `PYTHON_NAMES`, `call_method`, `get_attr`.
- Built-ins are split across `runtime.DIRECT`, `mathlib.py`, and `stdlib.modules()`. `BUILTIN_MODULES` (`math`, `random`, `time`, `os`, `sys`, `json`) are predefined and also importable; a user `.zd` file of the same name wins. `zdl/libs/` (`LIBRARIES`) loads lazily on `import` and wraps Python objects in `Native`; `gui` needs `tkinter` (CPython/one-file only, not PyPy fast package; `zdl.spec` hiddenimports).
- `.zdlib` integrity (`zdl/packages.py`): `zdl pack` embeds `SHA256SUMS` in the ZIP and writes `<archive>.sha256` beside it; install checks member sums, download checks the `.sha256` release asset when present.
- Import search order (`cli._search_paths`): script dir, cwd, `.zdl/lib/<pkg>/src` under project root (found upward by `zdl.toml` or `.zdl/lib`), `sys._MEIPASS` when frozen.
- `zdl/toml_lite.py` exists because Python 3.10 has no `tomllib`. `async`/`await` are reserved but unimplemented; `pub` parses with no effect.

## Builds, benchmarks, releases

- `pip install -e ".[build]" && python scripts/build.py` -> `dist/zdl` via `zdl.spec` (PyInstaller one-file + smoke tests).
- `pypy3 scripts/build_fast.py` **must run under PyPy** -> `dist/fast/` (launcher + PyPy + precompiled ZDL; `-B`; Windows needs gcc and `scripts/zdl.iss` + `scripts/test_setup.ps1`).
- `python benchmarks/run.py --zdl dist/fast/zdl --min 1.0`: CI fails if the fast package is slower than Python on any benchmark; run after compiler changes. The runner strips `PYTHONDONTWRITEBYTECODE` so startup caching isn't skewed.
- VS Code extension: CI runs `npm ci && npx --yes @vscode/vsce package` in `vscode-extension/`; real VS Code smoke command with `ZDL_EXE` is in `INSTALL.md`.
- Release: push `vX.Y.Z` tag after build/fast/extension pass; release job requires exact `__version__ = "X.Y.Z"` in `zdl/__init__.py` and a non-empty `## [X.Y.Z]` section in `CHANGELOG.md`.
