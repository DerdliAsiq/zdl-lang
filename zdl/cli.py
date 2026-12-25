import os
import sys

from . import __version__
from .lexer import Lexer
from .parser import Parser
from .evaluator import Evaluator
from .errors import ZdlError, ZdlSyntaxError
from .project import LIB_DIR, project_root


_PACKAGE_COMMANDS = ("pack", "add", "install", "remove", "list", "publish")

HELP = """Usage: zdl <command> [args...]

Commands:
  zdl                       Start REPL
  zdl run <file.zd> [args]  Execute a program (also: zdl <file.zd> [args])
  zdl check <file.zd>...    Check syntax and undefined names without running
  zdl test [path]           Run project tests (unittest + .zd test files)
  zdl fmt <file.zd>...      Format source (--check to verify without writing)
  zdl lsp                   Start the language server (stdio, for editors)
  zdl pack <dir>            Create a .zdlib package
  zdl add github:u/r@1.2.0  Install a fixed library version
  zdl install / remove / list / publish   Manage .zdlib dependencies
  zdl --version             Show version
  zdl --help                Show this help
"""


def _report(error, filename, source):
    error.attach(filename, source)
    print(f"{error.filename}: {error}", file=sys.stderr)


def _search_paths(filename):
    base = os.path.dirname(os.path.abspath(filename)) or "."
    paths = [base]
    cwd = os.getcwd()
    if cwd not in paths:
        paths.append(cwd)
    # .zdl/lib/<paket>/src klasörleri (v0.2.0 kitabxana sistemi)
    lib_root = os.path.join(project_root(), LIB_DIR)
    if os.path.isdir(lib_root):
        for name in sorted(os.listdir(lib_root)):
            src_dir = os.path.join(lib_root, name, "src")
            if os.path.isdir(src_dir):
                paths.append(src_dir)
    if getattr(sys, "frozen", False):
        meipass = getattr(sys, "_MEIPASS", None)
        if meipass and meipass not in paths:
            paths.append(meipass)
    return paths


def run_source(source, filename="<input>", argv=None, search_paths=None):
    try:
        tokens = Lexer(source).tokenize()
        program = Parser(tokens).parse_program()
    except ZdlError as e:
        _report(e, filename, source)
        sys.exit(1)
    paths = search_paths or _search_paths(filename)
    try:
        Evaluator(source=source, filename=filename, argv=argv,
                  search_paths=paths).run(program)
    except ZdlError as e:
        _report(e, filename, source)
        sys.exit(1)
    except KeyboardInterrupt:
        print(file=sys.stderr)
        sys.exit(130)


def _read_file(path):
    try:
        with open(path, "r", encoding="utf-8") as f:
            return f.read()
    except FileNotFoundError:
        print(f"File not found: {path}", file=sys.stderr)
        sys.exit(1)
    except (OSError, UnicodeDecodeError) as e:
        print(f"{path}: {e}", file=sys.stderr)
        sys.exit(1)


def _cmd_run(args):
    if not args:
        print("Usage: zdl run <file.zd> [args...]", file=sys.stderr)
        sys.exit(1)
    path = args[0]
    source = _read_file(path)
    run_source(source, path, argv=args)


def _cmd_check(args):
    if not args or args[0].startswith("-"):
        print("Usage: zdl check <file.zd>...", file=sys.stderr)
        sys.exit(1)
    from .checker import check_source
    failed = False
    for path in args:
        errors = check_source(_read_file(path), path)
        for err in errors:
            print(f"{path}: {err}", file=sys.stderr)
        if errors:
            failed = True
        else:
            print(f"{path}: OK")
    if failed:
        sys.exit(1)


def _cmd_fmt(args):
    if not args:
        print("Usage: zdl fmt <file.zd> [--check]", file=sys.stderr)
        sys.exit(1)
    from .formatter import format_source
    check_only = "--check" in args
    paths = [a for a in args if not a.startswith("-")]
    if not paths:
        print("Usage: zdl fmt <file.zd> [--check]", file=sys.stderr)
        sys.exit(1)
    changed_any = False
    for path in paths:
        source = _read_file(path)
        try:
            formatted, changed = format_source(source)
        except ZdlSyntaxError as e:
            print(f"{path}: {e}", file=sys.stderr)
            sys.exit(1)
        if changed and not check_only:
            with open(path, "w", encoding="utf-8") as f:
                f.write(formatted)
        if changed:
            changed_any = True
            print(f"{path}: {'needs formatting' if check_only else 'formatted'}")
        else:
            print(f"{path}: already formatted")
    if check_only and changed_any:
        sys.exit(1)


def _cmd_test(args):
    root = args[0] if args else os.getcwd()
    failed = 0
    total = 0

    # 1) Python unittest paketi (frozen olmayan derlemede)
    tests_dir = os.path.join(root, "tests")
    if not getattr(sys, "frozen", False) and os.path.isdir(tests_dir):
        py_files = [f for f in os.listdir(tests_dir) if f.startswith("test_") and f.endswith(".py")]
        if py_files:
            import unittest
            old_cwd = os.getcwd()
            try:
                os.chdir(root)
                suite = unittest.defaultTestLoader.discover("tests")
                result = unittest.TextTestRunner(verbosity=1).run(suite)
            finally:
                os.chdir(old_cwd)
            failed += len(result.failures) + len(result.errors)
            total += result.testsRun

    # 2) .zd test dosyaları (assert tabanlı)
    zd_files = []
    if os.path.isdir(tests_dir):
        for dirpath, _, filenames in os.walk(tests_dir):
            for fn in sorted(filenames):
                if fn.endswith(".zd"):
                    zd_files.append(os.path.join(dirpath, fn))
    for path in zd_files:
        total += 1
        source = _read_file(path)
        try:
            run_source(source, path, argv=[path])
        except SystemExit as e:
            if e.code not in (None, 0):  # sys.exit(0) başarıdır
                failed += 1
                print(f"FAIL {path}")
                continue
        print(f"ok   {path}")
    print(f"\nRan {total} test(s), {failed} failure(s)")
    if failed:
        sys.exit(1)


def main():
    if os.name == "nt":
        # Yönlendirilmiş girdi/çıktı yerel kod sayfasını kullanır ve ş, ğ gibi harflerde çöker
        for stream in (sys.stdin, sys.stdout, sys.stderr):
            if not stream.isatty():
                stream.reconfigure(encoding="utf-8")
    args = sys.argv[1:]

    if not args:
        from .repl import Repl
        Repl().run()
        return

    cmd = args[0]
    if cmd in ("-h", "--help", "help"):
        print(HELP, end="")
        return
    if cmd in ("-v", "--version"):
        print(f"ZDL {__version__}")
        return
    if cmd == "run":
        _cmd_run(args[1:])
        return
    if cmd == "check":
        _cmd_check(args[1:])
        return
    if cmd == "test":
        _cmd_test(args[1:])
        return
    if cmd == "fmt":
        _cmd_fmt(args[1:])
        return

    if cmd == "lsp":
        from . import lsp
        sys.exit(lsp.main())

    # Kitabxana komutları (zdl/packages.py)
    if cmd in _PACKAGE_COMMANDS:
        from . import packages  # ağ modülleri yavaş yüklenir; yalnızca gerekince
        packages.dispatch(cmd, args[1:])
        return

    if cmd.startswith("-"):
        print(f"Unknown option: {cmd}", file=sys.stderr)
        sys.exit(1)

    # Kısa yol: zdl file.zd [args...]
    _cmd_run(args)
