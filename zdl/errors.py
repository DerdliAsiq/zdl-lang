class ZdlError(Exception):
    def __init__(self, msg, line=None, col=None, source_line=None, hint=None):
        self.msg = msg
        self.line = line
        self.col = col
        self.source_line = source_line
        self.hint = hint
        self.filename = None
        super().__init__(self._format())

    def _format(self):
        parts = [self.msg]
        if self.line and self.source_line is not None:
            parts.append(f"  {self.line} | {self.source_line}")
            if self.col:
                parts.append(f"    | {' ' * max(0, self.col - 1)}^")
        if self.hint:
            parts.append(f"  Hint: {self.hint}")
        return "\n".join(parts)

    def refresh(self):
        self.args = (self._format(),)

    def locate(self, line, col):
        """Konumsuz üretilmiş hataya satır ve sütun verir."""
        self.line = line
        self.col = col
        self.msg += f" (line {line}, col {col})"

    def attach(self, filename, source):
        """Hatanın çıktığı dosyayı ve kaynak satırını bağlar; ilk bağlayan kazanır."""
        if self.filename is not None:
            return
        self.filename = filename
        lines = (source or "").split("\n")
        if self.source_line is None and self.line and self.line <= len(lines):
            self.source_line = lines[self.line - 1]
        self.refresh()


class ZdlSyntaxError(ZdlError):
    def __init__(self, msg, line=None, col=None, source_line=None, hint=None):
        self.line = line
        self.col = col
        self.source_line = source_line
        self.hint = hint
        loc = f" (line {line}, col {col})" if line else ""
        super().__init__(f"SyntaxError: {msg}{loc}", line, col,
                         source_line, hint)


class ZdlRuntimeError(ZdlError):
    """`type_name` doluysa veri hatasıdır ve `catch` yakalar; boşsa programlama hatasıdır."""

    def __init__(self, msg, line=None, col=None, source_line=None, hint=None,
                 type_name=None, message=None):
        self.type_name = type_name
        self.message = msg if message is None else message
        self.line = line
        self.col = col
        self.source_line = source_line
        self.hint = hint
        loc = f" (line {line}, col {col})" if line else ""
        super().__init__(f"RuntimeError: {msg}{loc}", line, col,
                         source_line, hint)


# `catch` ile yakalanabilen Python hataları (alt türler en yakın üst türe eşlenir)
_CATCHABLE = {"ValueError", "TypeError", "KeyError", "IndexError", "ZeroDivisionError",
              "OverflowError", "FileNotFoundError", "OSError", "EOFError", "RuntimeError"}


def python_error(e, line=None, col=None, hint=None, prefix=""):
    """Python istisnasını ZdlRuntimeError'a çevirir."""
    name = None
    if not isinstance(e, RecursionError):
        name = next((c.__name__ for c in type(e).__mro__ if c.__name__ in _CATCHABLE), None)
    label = type(e).__name__
    if name is None and type(e).__module__ != "builtins":
        name = label = "ValueError"  # kütüphanelerin kendi hataları: re.error, zlib.error ...
    return ZdlRuntimeError(f"{prefix}{label}: {e}", line, col, hint=hint,
                           type_name=name, message=str(e))


class ReturnSignal(Exception):
    def __init__(self, value):
        self.value = value


class BreakSignal(Exception):
    pass


class ContinueSignal(Exception):
    pass


class ZdlThrowable(ZdlError):
    def __init__(self, type_name, message="", line=None, col=None,
                 source_line=None, hint=None, value=None):
        self.type_name = type_name
        self.value = value  # fırlatılan ZDL nesnesi
        self.message = message
        self.line = line
        self.col = col
        self.source_line = source_line
        self.hint = hint
        super().__init__(f"{type_name}: {message}" if message else type_name,
                         line, col, source_line, hint)
