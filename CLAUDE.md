# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

ZDL (ZeroDay Language) is an educational, Python-inspired language that compiles to Python bytecode; the implementation is Python 3.10+ and also runs on PyPy. Source files use the `.zd` extension. The interpreter has zero runtime dependencies; keep it that way (`toml_lite.py` exists because `tomllib` is not in 3.10).

## Commands

```bash
python main.py                      # REPL (same as `python -m zdl`)
python main.py examples/demo.zd     # run a program
python main.py check <file.zd>      # syntax + undefined names, without running
python main.py fmt <file.zd>        # normalize indentation (--check: only report)
python main.py test [path]          # unittest + .zd test files
python main.py lsp                  # language server over stdio

python -m unittest discover -s tests                                         # all tests
python -m unittest tests.test_tooling.CheckerTests.test_valid_program        # single test

pip install -e ".[build]" && python scripts/build.py   # PyInstaller binary in dist/, with smoke tests
pypy3 scripts/build_fast.py         # fast package (launcher + PyPy + ZDL) in dist/fast/; must run under PyPy
```

Tests are plain `unittest`; no linter is configured. CI runs them on Linux and Windows with Python 3.10, 3.14 and PyPy 3.11, and also requires `check` and `fmt --check` to pass on `examples/*.zd`.

## Architecture

Pipeline: `Lexer(source).tokenize()` -> `Parser(tokens).parse_program()` -> `Evaluator(...).run(program)` (which calls `Compiler`). The CLI, REPL, module loader, checker and tests each build this pipeline themselves.

- **Lexer** emits INDENT/DEDENT, rejects tabs, and joins lines around `|>`.
- **String interpolation** is handled in the parser: `parse_string_token` runs a nested Lexer and Parser on each `{...}`.
- **Compiler** (`compiler.py`) turns the ZDL AST into a Python AST. Each ZDL variable becomes one uniquely named Python variable (`name#id`); block scope, shadowing, immutability and redefinition are resolved at compile time. Loop variables captured by closures go through factories or `Box`. Helper names start with `$` and live in `runtime.HELPERS`.
- **Positions**: the Python line number of a node is an index into `Unit.positions`, which holds the ZDL line, column and kind. Reserve the position of a function, lambda or comprehension before compiling its body; PyPy loses lines smaller than the function's own.
- **Runtime** (`runtime.py`): ZDL functions are Python functions and ZDL classes are Python classes under `ZdlObject`. `convert()` translates Python exceptions into ZDL errors from their text and traceback. Python-only methods must not leak: names in `PYTHON_NAMES` go through `call_method` / `get_attr`.
- **Evaluator** runs compiled code in a real module dict (PyPy only optimizes those) and loads modules.
- Behaviour must be the same on CPython and PyPy; `tests/test_engine.py` pins the subtle cases. Run `python benchmarks/run.py` after touching the compiler; CI fails if the fast package is slower than Python on any benchmark (`--min 1.0`, Linux and macOS).
- **Built-ins** live in three places: core functions in `runtime.DIRECT`; `math` in `mathlib.py`; the rest in `stdlib.modules()`. Built-in modules are resolved last, so programs can reuse the names; built-in modules need no import, but `import math` also works (`BUILTIN_MODULES`); a user's `.zd` file with the same name wins.
- **Importable libraries** (`zdl/libs/`): `LIBRARIES` maps each name to its group file, where a function of the same name returns `{name: value}`; loaded on first `import`, never predefined. Python objects are wrapped in `Native` subclasses. Every member must appear in that library's README table row (`tests/test_libs.py` checks). `gui` imports `tkinter` lazily: CPython/PyInstaller only (`zdl.spec` hiddenimports), not available in the PyPy fast package; GUI tests skip when tkinter/display is unavailable.
- **Imports**: `ModuleLoader` runs each `.zd` module in a new Evaluator that shares the loader, so the cache and cycle detection apply across modules. `cli._search_paths` sets the order: script directory, cwd, `.zdl/lib/*/src`, then `sys._MEIPASS` in frozen builds.
- **Checker** (`checker.py`) is scope-aware: `Analysis` opens one `Scope` per block and resolves every name; names in a scope are visible regardless of order. Built-in names come from a fresh `Evaluator`. New AST nodes that bind names or open blocks need a branch in `Analysis._hoist` / `Analysis._visit`. `lsp.py` answers editor requests from the same `Analysis`, keeping the last valid one while the code does not parse.
- **VS Code extension** (`vscode-extension/`): its grammar must list every keyword and built-in; `tests/test_vscode_extension.py` checks this.
- **Packages** (`packages.py`): `.zdlib` ZIP archives, `zdl.toml` manifest, `zdl.lock` with SHA256. Installing must never execute library code, and archive members must pass `_safe_member`.

### Errors

- `ZdlThrowable` comes from `throw` and `assert`; `value` is the thrown instance.
- `ZdlRuntimeError` with a `type_name` is a data error (`int("x")`, `1 / 0`) that `catch` handles. Without one it is a programming error (undefined name, wrong argument count) and `catch` must not hide it.
- Raw Python exceptions must not reach the user; `runtime.convert` handles those raised under compiled code; library code can use `python_error(e)`.

## Adding a language feature

Tokens/lexer if needed, then `ast_nodes.py`, `parser.py`, `compiler.py`, and `checker.py` if it binds names. Then add an example under `examples/` and update `README.md`, `SPEC.md` and `CHANGELOG.md`.

Tests enforce some of this:
- Every `examples/*.zd` file must have an entry in `ExampleFileTests.EXPECTED` in `tests/test_examples.py`.
- Every `zdl` code block in `README.md` must parse.
- The version is hardcoded in `zdl/__init__.py`, `pyproject.toml` and `test_version_and_changelog`. `vscode-extension/package.json` has its own version, which no test checks.

## Releasing

Pushing a `vX.Y.Z` tag makes `.github/workflows/test.yml` publish a GitHub release once all jobs pass. The tag must match `zdl/__init__.py`, and the release notes are the `## [X.Y.Z]` section of `CHANGELOG.md`, which must not be empty.

## Docs and conventions

`SPEC.md` is the language specification. `DESIGN.md` holds early design notes and `PLAN.md` is the v0.2.0 plan; both are historical.

Docs, code comments and docstrings are in Turkish. Identifiers and error messages are in English. `async`/`await` are reserved but not implemented, and `pub` parses with no effect.
