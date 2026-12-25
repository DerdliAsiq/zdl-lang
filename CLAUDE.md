# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

ZDL (ZeroDay Language) is an educational, Python-inspired language with a tree-walking interpreter written in Python 3.10+. Source files use the `.zd` extension. The interpreter has zero runtime dependencies; keep it that way (`toml_lite.py` exists because `tomllib` is not in 3.10).

## Commands

```bash
python main.py                      # REPL (same as `python -m zdl`)
python main.py examples/demo.zd     # run a program
python main.py check <file.zd>      # syntax + undefined names, without running
python main.py lsp                  # language server over stdio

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
- **Built-ins** live in three places: core functions plus `random`/`time` in `evaluator.py`; `math` in `mathlib.py`; `open`, `os`, `sys`, `json` in `stdlib.py`; the last two are installed through `install(ev)`. Built-in modules live in `Evaluator.builtin_env`, the parent of `global_env`, so programs can reuse the names; built-in modules need no import, but `import math` also works (`BUILTIN_MODULES`); a user's `.zd` file with the same name wins.
- **Imports**: `ModuleLoader` runs each `.zd` module in a new Evaluator that shares the loader, so the cache and cycle detection apply across modules. `cli._search_paths` sets the order: script directory, cwd, `.zdl/lib/*/src`, then `sys._MEIPASS` in frozen builds.
- **Checker** (`checker.py`) is scope-aware: `Analysis` opens one `Scope` per block and resolves every name; names in a scope are visible regardless of order. Built-in names come from a fresh `Evaluator`. New AST nodes that bind names or open blocks need a branch in `Analysis._hoist` / `Analysis._visit`. `lsp.py` answers editor requests from the same `Analysis`, keeping the last valid one while the code does not parse.
- **Functions** keep the `Evaluator` of the file that defined them, so errors point at the right file. `super()` finds its class through the hidden `<class>` binding in the call environment.
- **VS Code extension** (`vscode-extension/`): its grammar must list every keyword and built-in; `tests/test_vscode_extension.py` checks this.
- **Packages** (`packages.py`): `.zdlib` ZIP archives, `zdl.toml` manifest, `zdl.lock` with SHA256. Installing must never execute library code, and archive members must pass `_safe_member`.

### Errors

- `ZdlThrowable` comes from `throw` and `assert`; `value` is the thrown instance.
- `ZdlRuntimeError` with a `type_name` is a data error (`int("x")`, `1 / 0`) that `catch` handles. Without one it is a programming error (undefined name, wrong argument count) and `catch` must not hide it.
- Raw Python exceptions must not reach the user; convert them with `python_error(e, line, col)`.

## Adding a language feature

Tokens/lexer if needed, then `ast_nodes.py`, `parser.py`, `evaluator.py`, and `checker.py` if it binds names. Then add an example under `examples/` and update `README.md`, `SPEC.md` and `CHANGELOG.md`.

Tests enforce some of this:
- Every `examples/*.zd` file must have an entry in `ExampleFileTests.EXPECTED` in `tests/test_examples.py`.
- Every `zdl` code block in `README.md` must parse.
- The version is hardcoded in `zdl/__init__.py`, `pyproject.toml` and `test_version_and_changelog`.

## Docs and conventions

`SPEC.md` is the language specification. `DESIGN.md` holds early design notes and `PLAN.md` is the v0.2.0 plan; both are historical.

Docs, code comments and docstrings are in Turkish. Identifiers and error messages are in English. `async`/`await` are reserved but not implemented, and `pub` parses with no effect.
