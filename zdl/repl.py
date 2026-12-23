import sys

from . import __version__
from .lexer import Lexer
from .parser import Parser
from .evaluator import Evaluator, BuiltinFunction, ErrorClass, Module
from .errors import (
    ZdlError, ZdlRuntimeError,
    ReturnSignal, BreakSignal, ContinueSignal, ZdlThrowable,
)


HELP_TEXT = """
ZDL REPL — komutlar:
  .help      Bu yardımı göster
  .vars      Tanımlı global değişkenleri listele
  .reset     Değerlendiriciyi sıfırla (tüm değişkenler silinir)
  .clear     Bekleyen çok satırlı bloğu temizle
  .quit      Çıkış (Ctrl+D de olur)
"""


class Repl:
    def __init__(self):
        self.ev = Evaluator()
        self.buffer = []

    def run(self):
        print(f"ZDL {__version__} — ZeroDay Language")
        print("Etkileşimli kabuk. Çıkış için .quit veya Ctrl+D\n")
        while True:
            prompt = ">>> " if not self.buffer else "... "
            try:
                line = input(prompt)
            except EOFError:
                print()
                break
            except KeyboardInterrupt:
                print()
                self.buffer = []
                continue

            # Auto-indent: previous line ends with ":" → indent by 4
            if (self.buffer
                    and self.buffer[-1].rstrip().endswith(":")
                    and line.strip()
                    and not line.startswith(" ")):
                line = "    " + line

            if not self.buffer and line.strip() == "":
                continue

            if not self.buffer and line.strip().startswith("."):
                if self._handle_dot(line.strip()):
                    break
                continue

            self.buffer.append(line)

            if len(self.buffer) == 1:
                last = line.rstrip()
                if not (last.endswith(":") or last.endswith("|>")):
                    if self._is_complete():
                        self._execute()
                        self.buffer = []
            elif line.strip() == "":
                self._execute(force=True)
                self.buffer = []

    def _handle_dot(self, line):
        cmd = line.split()[0]
        if cmd in (".quit", ".exit", ".q"):
            return True
        if cmd == ".help":
            print(HELP_TEXT)
            return False
        if cmd == ".vars":
            self._show_vars()
            return False
        if cmd == ".reset":
            self.ev = Evaluator()
            self.buffer = []
            print("değerlendirici sıfırlandı")
            return False
        if cmd == ".clear":
            self.buffer = []
            print("blok temizlendi")
            return False
        print(f"bilinmeyen komut: {cmd} (.help dene)")
        return False

    def _show_vars(self):
        env = self.ev.global_env
        user_vars = []
        for name in sorted(env.values):
            value, mutable = env.values[name]
            if isinstance(value, (BuiltinFunction, ErrorClass, Module)):
                continue
            user_vars.append((name, value, mutable))
        if not user_vars:
            print("(tanımlı değişken yok)")
            return
        for name, value, mutable in user_vars:
            kind = "var" if mutable else "let"
            print(f"  {kind} {name} = {self.ev._to_string(value)}")

    def _is_complete(self):
        source = "\n".join(self.buffer)
        if not source.strip():
            return False
        try:
            tokens = Lexer(source).tokenize()
            Parser(tokens).parse_program()
            return True
        except ZdlError:
            return False

    def _execute(self, force=False):
        source = "\n".join(self.buffer)
        try:
            tokens = Lexer(source).tokenize()
            program = Parser(tokens).parse_program()
        except ZdlError as e:
            if force:
                print(f"{e}", file=sys.stderr)
            return

        if not program.stmts:
            return

        try:
            for i, stmt in enumerate(program.stmts):
                is_last = (i == len(program.stmts) - 1)
                if is_last and stmt.__class__.__name__ == "ExprStmt":
                    value = self.ev.eval_expr(stmt.expr, self.ev.global_env)
                    if value is not None:
                        print(self.ev._to_string(value))
                else:
                    self.ev.exec_stmt(stmt, self.ev.global_env)
        except ZdlThrowable as e:
            print(f"Uncaught {e.type_name}: {e.message}", file=sys.stderr)
        except ReturnSignal:
            print("Error: 'return' outside function", file=sys.stderr)
        except BreakSignal:
            print("Error: 'break' outside loop", file=sys.stderr)
        except ContinueSignal:
            print("Error: 'continue' outside loop", file=sys.stderr)
        except ZdlRuntimeError as e:
            print(f"{e}", file=sys.stderr)
        except ZdlError as e:
            print(f"{e}", file=sys.stderr)
