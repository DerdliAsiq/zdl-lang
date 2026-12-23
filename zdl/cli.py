import os
import sys

from . import __version__
from .lexer import Lexer
from .parser import Parser
from .evaluator import Evaluator
from .errors import ZdlError
from .repl import Repl


def _attach_line(error, source):
    if error.line and error.source_line is None:
        lines = source.split("\n")
        if 0 < error.line <= len(lines):
            error.source_line = lines[error.line - 1]
            error.refresh()
    return error


def run_source(source, filename="<input>", argv=None, search_paths=None):
    try:
        tokens = Lexer(source).tokenize()
        program = Parser(tokens).parse_program()
    except ZdlError as e:
        print(f"{filename}: {_attach_line(e, source)}", file=sys.stderr)
        sys.exit(1)
    paths = search_paths or [os.path.dirname(os.path.abspath(filename)) or ".", "."]
    try:
        Evaluator(source=source, filename=filename, argv=argv,
                  search_paths=paths).run(program)
    except ZdlError as e:
        print(f"{filename}: {_attach_line(e, source)}", file=sys.stderr)
        sys.exit(1)


def main():
    args = sys.argv[1:]

    if not args:
        Repl().run()
        return

    if args[0] in ("-h", "--help"):
        print("Usage: zdl [file.zd] [args...]")
        print("  zdl                 Start REPL")
        print("  zdl file.zd         Execute a file")
        print("  zdl --version       Show version")
        print("  zdl --help          Show this help")
        return

    if args[0] in ("-v", "--version"):
        print(f"ZDL {__version__}")
        return

    if args[0].startswith("-"):
        print(f"Unknown option: {args[0]}", file=sys.stderr)
        sys.exit(1)

    path = args[0]
    try:
        with open(path, "r", encoding="utf-8") as f:
            source = f.read()
    except FileNotFoundError:
        print(f"File not found: {path}", file=sys.stderr)
        sys.exit(1)
    run_source(source, path, argv=args, search_paths=[os.path.dirname(os.path.abspath(path)) or ".", "."])
