class ZdlError(Exception):
    pass


class ZdlSyntaxError(ZdlError):
    def __init__(self, msg, line=None, col=None):
        self.line = line
        self.col = col
        loc = f" (line {line}, col {col})" if line else ""
        super().__init__(f"SyntaxError: {msg}{loc}")


class ZdlRuntimeError(ZdlError):
    def __init__(self, msg, line=None, col=None):
        self.line = line
        self.col = col
        loc = f" (line {line}, col {col})" if line else ""
        super().__init__(f"RuntimeError: {msg}{loc}")


class ReturnSignal(Exception):
    def __init__(self, value):
        self.value = value


class BreakSignal(Exception):
    pass


class ContinueSignal(Exception):
    pass

class ZdlThrowable(ZdlError):
    def __init__(self, type_name, message=""):
        self.type_name = type_name
        self.message = message
        super().__init__(f"{type_name}: {message}" if message else type_name)
