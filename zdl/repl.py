import sys

from . import __version__
from .lexer import Lexer
from .parser import Parser
from .evaluator import Evaluator
from .runtime import Module, to_string
from .errors import ZdlError, ZdlThrowable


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
        self.ev = Evaluator(interactive=True)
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
            self.ev = Evaluator(interactive=True)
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
        values = {name: value for name, value in self.ev.exports().items()
                  if not isinstance(value, Module)}
        if not values:
            print("(tanımlı değişken yok)")
            return
        for name in sorted(values):
            kind = "var" if self.ev.scope.vars[name].mutable else "let"
            print(f"  {kind} {name} = {to_string(values[name])}")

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

        self.ev.source = source
        try:
            value = self.ev.run(program)
            if value is not None:
                print(to_string(value))
        except KeyboardInterrupt:
            print("\nKeyboardInterrupt", file=sys.stderr)
        except ZdlThrowable as e:
            print(f"Uncaught {e.type_name}: {e.message}", file=sys.stderr)
        except ZdlError as e:
            print(f"{e}", file=sys.stderr)
