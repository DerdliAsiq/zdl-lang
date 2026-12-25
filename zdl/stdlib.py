"""Yerleşik modüller: random, time, os, sys, json; dosya nesnesi ve `open`."""

import os
import sys as _sys
import time

from .errors import ZdlRuntimeError, python_error
from .runtime import BuiltinFunction, Module, to_string


class ZdlFile:
    """ZDL `open()` tarafından döndürülen dosya nesnesi."""

    def __init__(self, handle):
        self._handle = handle

    def _open(self, name):
        if self._handle.closed:
            raise ZdlRuntimeError(f"cannot call '{name}()' on closed file",
                                  type_name="ValueError")
        return self._handle

    def read(self):
        return self._open("read").read()

    def readline(self):
        return self._open("readline").readline()

    def readlines(self):
        return self._open("readlines").readlines()

    def write(self, text):
        return self._open("write").write(to_string(text))

    def close(self):
        self._handle.close()

    def __iter__(self):
        """`for satir in dosya:`"""
        return iter(self._open("iterate"))

    def __enter__(self):
        return self

    def __exit__(self, error, message):
        self._handle.close()

    def __repr__(self):
        return "<file>"


def _wrap(fn, name):
    """Python istisnalarını ZdlRuntimeError'a çeviren builtin sarmalayıcı."""
    def call(*args):
        try:
            return fn(*args)
        except ZdlRuntimeError:
            raise
        except (OSError, ValueError, TypeError, KeyError, IndexError) as e:
            raise python_error(e, prefix=f"{name}(): ")
    return BuiltinFunction(name, call)


def _open(path, mode="r"):
    path, mode = to_string(path), to_string(mode)
    if mode not in {"r", "w", "a", "r+", "w+", "a+", "rb", "wb", "ab"}:
        raise ZdlRuntimeError(f"invalid file mode '{mode}'", type_name="ValueError")
    try:
        if "b" in mode:
            handle = open(path, mode.replace("b", ""), encoding="utf-8", errors="replace")
        else:
            handle = open(path, mode, encoding="utf-8")
    except OSError as e:
        raise python_error(e, prefix="open(): ")
    return ZdlFile(handle)


def _exit(code=0):
    raise SystemExit(code)


def _json_parse(text):
    import json  # json ve random yalnızca kullanılınca yüklenir
    try:
        return json.loads(text)
    except (ValueError, TypeError) as e:
        raise python_error(e, prefix="json.parse(): ")


def _json_value(v):
    if v is None or isinstance(v, (bool, int, float, str)):
        return v
    if isinstance(v, (list, tuple, set)):
        return [_json_value(x) for x in v]
    if isinstance(v, dict):
        return {to_string(k): _json_value(x) for k, x in v.items()}
    return to_string(v)


def _json_stringify(value):
    import json
    return json.dumps(_json_value(value), ensure_ascii=False)


def _random(name):
    def call(*args):
        import random
        return getattr(random, name)(*args)
    return call


def _module(name, functions):
    return Module(name, {key: BuiltinFunction(key, fn) for key, fn in functions.items()})


def _os_module():
    module = Module("os", {name: _wrap(getattr(os, name), f"os.{name}") for name in
                           ("getcwd", "listdir", "mkdir", "makedirs", "rmdir", "remove", "rename", "chdir",
                            "getenv", "cpu_count", "getpid")})
    module.__dict__["walk"] = _wrap(lambda top: [list(entry) for entry in os.walk(top)], "os.walk")
    module.__dict__.update(name=os.name, sep=os.sep)
    module.__dict__["path"] = Module("path", {
        name: _wrap(getattr(os.path, name), f"os.path.{name}") for name in
        ("exists", "isfile", "isdir", "join", "basename", "dirname", "abspath", "splitext",
         "getsize", "getmtime", "expanduser")})
    module.__dict__["environ"] = dict(os.environ)
    return module


_SHARED = {
    "open": BuiltinFunction("open", _open),
    "random": _module("random", {name: _random(name) for name in (
        "random", "randint", "randrange", "choice", "uniform", "shuffle", "sample", "seed")}),
    "time": _module("time", {"now": time.time, "time": time.time, "sleep": time.sleep,
                             "perf": time.perf_counter}),
    "os": _os_module(),
    "json": _module("json", {"parse": _json_parse, "stringify": _json_stringify}),
}


def modules(argv):
    """`open` ve math dışındaki yerleşik modüller; `sys.argv` programa özeldir."""
    return {**_SHARED, "sys": Module("sys", {
        "argv": list(argv), "platform": _sys.platform, "version": _sys.version.split()[0],
        "exit": BuiltinFunction("exit", _exit),
        "read_input": BuiltinFunction("read_input", lambda: _sys.stdin.read()),
        "print_error": BuiltinFunction("print_error", lambda *args: print(
            *map(to_string, args), file=_sys.stderr))})}
