import sys

from . import __version__
from .lexer import Lexer
from .parser import Parser
from .evaluator import Evaluator
from .errors import ZdlError
from .repl import Repl


def run_source(source, filename="<input>"):
    try:
        tokens = Lexer(source).tokenize()
        program = Parser(tokens).parse_program()
        Evaluator().run(program)
    except ZdlError as e:
        print(f"{filename}: {e}", file=sys.stderr)
        sys.exit(1)


def main():
    args = sys.argv[1:]

    if not args:
        Repl().run()
        return

    if args[0] in ("-h", "--help"):
        print("Usage: zdl [file.zd]")
        print("  zdl              Start REPL")
        print("  zdl file.zd      Execute a file")
        print("  zdl --version    Show version")
        print("  zdl --help       Show this help")
        return

    if args[0] in ("-v", "--version"):
        print(f"ZDL {__version__}")
        return

    path = args[0]
    try:
        with open(path, "r", encoding="utf-8") as f:
            source = f.read()
    except FileNotFoundError:
        print(f"File not found: {path}", file=sys.stderr)
        sys.exit(1)
    run_source(source, path)
