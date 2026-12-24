# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

ZDL (ZeroDay Language) is an educational, Python-inspired language with a tree-walking interpreter written in Python 3.8+. Source files use the `.zd` extension. The interpreter has zero runtime dependencies; keep it that way (`toml_lite.py` exists because `tomllib` is not in 3.8).

## Commands

```bash
python main.py                      # REPL (same as `python -m zdl`)
python main.py examples/demo.zd     # run a program
python main.py check <file.zd>      # syntax + undefined names, without running

python -m unittest discover -s tests                                         # all tests
python -m unittest tests.test_tooling.CheckerTests.test_valid_program        # single test

pip install -e ".[build]" && python scripts/build.py   # PyInstaller binary in dist/, with smoke tests
```

Tests are plain `unittest`; no linter is configured.

## Architecture

Pipeline: `Lexer(source).tokenize()` -> `Parser(tokens).parse_program()` -> `Evaluator(...).run(program)`. The CLI, REPL, module loader, checker and tests each build this pipeline themselves.

- **Lexer** emits INDENT/DEDENT, rejects tabs, and joins lines around `|>`.
- **String interpolation** is handled in the parser: `parse_string_token` runs a nested Lexer and Parser on each `{...}`.
- **Evaluator** dispatches with `isinstance` chains in `exec_stmt` / `eval_expr`. `Environment` stores `(value, mutable)` per name; blocks open child scopes, and redefining a name in the same scope is an error.
- **Control flow** uses Python exceptions: `ReturnSignal`, `BreakSignal`, `ContinueSignal`.
- **Built-ins** live in two places: core functions plus `math`/`random`/`time` in `evaluator.py`; `open`, `os`, `sys`, `json` in `stdlib.py`, installed through `stdlib.install(ev)`. Built-in modules are predefined globals and need no import.
- **Imports**: `ModuleLoader` runs each `.zd` module in a new Evaluator that shares the loader, so the cache and cycle detection apply across modules. `cli._search_paths` sets the order: script directory, cwd, `.zdl/lib/*/src`, then `sys._MEIPASS` in frozen builds.
- **Checker** collects every declared name in the file into one flat set, ignoring scope, and reports `Ident` nodes outside it. It reads built-in names from a fresh `Evaluator`, so new built-ins are picked up automatically; new AST nodes that bind names must be added to `_DeclarationCollector`.
- **Packages** (`packages.py`): `.zdlib` ZIP archives, `zdl.toml` manifest, `zdl.lock` with SHA256. Installing must never execute library code, and archive members must pass `_safe_member`.

### Errors

- `ZdlThrowable` comes from `throw` and `assert`, and is the only kind that ZDL `catch` handles.
- `ZdlRuntimeError` is for language and type errors. A bare `catch:` does not catch it, so `1 / 0` ends the program. This is intended.
- Raw Python exceptions must not reach the user; wrap them in `ZdlRuntimeError` with `line` and `col`.

## Adding a language feature

Tokens/lexer if needed, then `ast_nodes.py`, `parser.py`, `evaluator.py`, and `checker.py` if it binds names. Then add an example under `examples/` and update `README.md`, `SPEC.md` and `CHANGELOG.md`.

Tests enforce some of this:
- Every `examples/*.zd` file must have an entry in `ExampleFileTests.EXPECTED` in `tests/test_examples.py`.
- Every `zdl` code block in `README.md` must parse.
- The version is hardcoded in `zdl/__init__.py`, `pyproject.toml` and `test_version_and_changelog`.

## Docs and conventions

`SPEC.md` is the language specification. `DESIGN.md` holds early design notes and `PLAN.md` is the v0.2.0 plan; both are historical.

Docs, code comments and docstrings are in Turkish. Identifiers and error messages are in English. `async`/`await` are reserved but not implemented, and `pub` parses with no effect.
