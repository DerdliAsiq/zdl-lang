"""ZDL v0.2.0 standart kütüphanesi: dosya I/O, os, sys, json."""

import json
import os
import sys as _sys

from .errors import ZdlRuntimeError, python_error
from .evaluator import BuiltinFunction, Module


class ZdlFile:
    """ZDL `open()` tarafından döndürülen dosya nesnesi."""

    def __init__(self, handle):
        self.handle = handle
        self.zdl_methods = {
            "read": self._read,
            "readline": self._readline,
            "readlines": self._readlines,
            "write": self._write,
            "close": self._close,
            "__enter__": lambda args, line=None, col=None: self,
            "__exit__": lambda args, line=None, col=None: self.handle.close(),
        }

    def _check_open(self, name):
        if self.handle.closed:
            raise ZdlRuntimeError(f"cannot call '{name}()' on closed file", type_name="ValueError")

    def _read(self, args, line=None, col=None):
        self._check_open("read")
        if args:
            raise ZdlRuntimeError("read() takes no arguments", line, col)
        try:
            return self.handle.read()
        except OSError as e:
            raise ZdlRuntimeError(f"OSError: {e}", line, col)

    def _readline(self, args, line=None, col=None):
        self._check_open("readline")
        if args:
            raise ZdlRuntimeError("readline() takes no arguments", line, col)
        try:
            return self.handle.readline()
        except OSError as e:
            raise ZdlRuntimeError(f"OSError: {e}", line, col)

    def _readlines(self, args, line=None, col=None):
        self._check_open("readlines")
        if args:
            raise ZdlRuntimeError("readlines() takes no arguments", line, col)
        try:
            return self.handle.readlines()
        except OSError as e:
            raise ZdlRuntimeError(f"OSError: {e}", line, col)

    def _write(self, args, line=None, col=None):
        self._check_open("write")
        if len(args) != 1:
            raise ZdlRuntimeError("write() takes 1 argument", line, col)
        try:
            return self.handle.write(str(args[0]))
        except OSError as e:
            raise ZdlRuntimeError(f"OSError: {e}", line, col)

    def _close(self, args, line=None, col=None):
        if args:
            raise ZdlRuntimeError("close() takes no arguments", line, col)
        if not self.handle.closed:
            self.handle.close()
        return None

    def __iter__(self):
        """`for satir in dosya:`"""
        self._check_open("iterate")
        return iter(self.handle)

    def __repr__(self):
        return "<file>"


def _wrap(fn, name):
    """Python istisnalarını ZdlRuntimeError'a çeviren builtin sarmalayıcı."""
    def call(args):
        try:
            return fn(*args)
        except ZdlRuntimeError:
            raise
        except (OSError, ValueError, TypeError, KeyError, IndexError) as e:
            raise python_error(e, prefix=f"{name}(): ")
    return BuiltinFunction(name, call)


def _builtin_open(ev, args, line=None, col=None):
    if not 1 <= len(args) <= 2:
        raise ZdlRuntimeError("open() takes 1 or 2 arguments", line, col)
    path = ev._to_string(args[0])
    mode = ev._to_string(args[1]) if len(args) == 2 else "r"
    valid = {"r", "w", "a", "r+", "w+", "a+", "rb", "wb", "ab"}
    if mode not in valid:
        raise ZdlRuntimeError(f"invalid file mode '{mode}'", line, col)
    try:
        if "b" in mode:
            handle = open(path, mode.replace("b", ""), encoding="utf-8", errors="replace")
        else:
            handle = open(path, mode, encoding="utf-8")
    except OSError as e:
        raise python_error(e, line, col, prefix="open(): ")
    return ZdlFile(handle)


def install(ev):
    """v0.2.0 builtin'lerini ve modüllerini evaluator'a kurar."""
    b = ev.builtin_env

    def builtin(name, fn):
        b.define(name, BuiltinFunction(name, lambda a, _fn=fn: _fn(a)), False)

    builtin("open", lambda a: _builtin_open(ev, a))

    os_mod = Module("os")
    os_attrs = {
        "getcwd": _wrap(os.getcwd, "os.getcwd"),
        "listdir": _wrap(os.listdir, "os.listdir"),
        "mkdir": _wrap(os.mkdir, "os.mkdir"),
        "rmdir": _wrap(os.rmdir, "os.rmdir"),
        "remove": _wrap(os.remove, "os.remove"),
        "rename": _wrap(os.rename, "os.rename"),
    }
    path_mod = Module("path")
    path_mod.attrs = {
        "exists": _wrap(os.path.exists, "os.path.exists"),
        "isfile": _wrap(os.path.isfile, "os.path.isfile"),
        "isdir": _wrap(os.path.isdir, "os.path.isdir"),
        "join": _wrap(os.path.join, "os.path.join"),
        "basename": _wrap(os.path.basename, "os.path.basename"),
        "dirname": _wrap(os.path.dirname, "os.path.dirname"),
    }
    os_attrs["path"] = path_mod
    os_attrs["environ"] = dict(os.environ)
    os_mod.attrs = os_attrs
    b.define("os", os_mod, False)

    sys_mod = Module("sys")
    sys_mod.attrs = {
        "argv": list(ev.argv),
        "platform": _sys.platform,
        "version": _sys.version.split()[0],
        "exit": BuiltinFunction("exit", lambda a: (_ for _ in ()).throw(
            SystemExit(a[0] if a else 0)
        )),
    }
    b.define("sys", sys_mod, False)

    json_mod = Module("json")
    json_mod.attrs = {
        "parse": BuiltinFunction("parse", lambda a: _json_parse(a)),
        "stringify": BuiltinFunction("stringify", lambda a: _json_stringify(a, ev)),
    }
    b.define("json", json_mod, False)


def _json_parse(args):
    if len(args) != 1:
        raise ZdlRuntimeError("json.parse() takes 1 argument")
    try:
        return json.loads(args[0])
    except (ValueError, TypeError) as e:
        raise python_error(e, prefix="json.parse(): ")


def _json_stringify(args, ev):
    if len(args) != 1:
        raise ZdlRuntimeError("json.stringify() takes 1 argument")

    def convert(v):
        if v is None or isinstance(v, (bool, int, float, str)):
            return v
        if isinstance(v, (list, tuple, set)):
            return [convert(x) for x in v]
        if isinstance(v, dict):
            return {ev._to_string(k): convert(val) for k, val in v.items()}
        return ev._to_string(v)

    try:
        return json.dumps(convert(args[0]), ensure_ascii=False)
    except (TypeError, ValueError) as e:
        raise python_error(e, prefix="json.stringify(): ")
