"""Derlenmiş ZDL programlarını çalıştırır ve modülleri yükler."""

import gc
import os
import sys
from types import ModuleType

from . import libs, mathlib, stdlib
from .compiler import Compiler, Scope
from .errors import ZdlError, ZdlRuntimeError
from .lexer import Lexer
from .parser import Parser
from .runtime import (  # noqa: F401  (Range ve diğerleri buradan da alınır)
    BUILTINS, HELPERS, BuiltinFunction, Module, Range, Unit, call_method, convert, undefined,
)

# Ön tanımlıdır; `import` ile de alınabilir
BUILTIN_MODULES = ("math", "random", "time", "os", "sys", "json")

# Özyineleme derinliği. Python 3.12'den eskide ve PyPy'de derin çağrı C yığınını da kullanır.
if sys.implementation.name == "cpython" and sys.version_info >= (3, 12):
    _DEPTH = 10000
else:
    _DEPTH = 2000 if sys.platform == "win32" else 3000


def make_builtins(argv=()):
    """{ad: değer}: bütün yerleşik isimler."""
    return {**BUILTINS, "math": mathlib.MATH, **stdlib.modules(argv)}


class ModuleLoader:
    """`.zd` dosyalarından modül yükler, önbelleğe alır ve döngüsel import'u engeller."""

    def __init__(self, search_paths=None):
        self.search_paths = list(search_paths or ["."])
        self.cache = {}
        self.namespaces = {}
        self.loading = []

    def find_file(self, name):
        parts = name.replace(".", os.sep)
        for base in self.search_paths:
            for candidate in (
                os.path.join(base, parts + ".zd"),
                os.path.join(base, parts, "__init__.zd"),
            ):
                if os.path.isfile(candidate):
                    return os.path.abspath(candidate)
        return None

    def load(self, name):
        path = self.find_file(name)
        if path is None:
            raise ZdlRuntimeError(f"module '{name}' not found")
        if path in self.cache:
            return self.cache[path]
        if path in self.loading:
            raise ZdlRuntimeError(f"circular import detected for '{name}'")
        self.loading.append(path)
        try:
            try:
                with open(path, "r", encoding="utf-8") as f:
                    source = f.read()
            except (OSError, UnicodeDecodeError) as e:
                raise ZdlRuntimeError(f"cannot read module '{name}': {e}")
            try:
                program = Parser(Lexer(source).tokenize()).parse_program()
            except ZdlError as e:
                e.attach(path, source)
                raise
            evaluator = Evaluator(source=source, filename=path, module_loader=self)
            evaluator.run(program)
            module = self.cache[path] = Module(name, evaluator.exports())
            return module
        finally:
            self.loading.pop()

    def load_package(self, name):
        """`import a.b` için `a`'yı döner; alt modülleri nitelik olarak bağlar."""
        parts = name.split(".")
        top = parent = None
        for i, part in enumerate(parts, 1):
            full = ".".join(parts[:i])
            path = self.find_file(full)
            if i < len(parts) and (path is None or path in self.loading):
                # `__init__.zd` yok ya da şu an yükleniyor: boş ad alanı kullan
                module = self.namespaces.setdefault(full, Module(full))
            else:
                module = self.load(full)
            if parent is None:
                top = module
            else:
                parent.__dict__[part] = module
            parent = module
        return top


def _member(module, name, path):
    if name not in module.__dict__:
        raise ZdlRuntimeError(f"cannot import name '{name}' from '{path}'")
    return module.__dict__[name]


def _rebind(name, current, value):
    if current is not value:
        raise ZdlRuntimeError(f"'{name}' is already defined")
    return value


def _bound_method(target, name):
    """Sınıftaki metot, aynı adlı nitelikten önce gelir."""
    for cls in type(target).__mro__[:-1]:
        if name in cls.__dict__:
            return cls.__dict__[name].__get__(target, type(target))
    return lambda *args, **kwargs: call_method(target, name, *args, **kwargs)


class Evaluator:
    def __init__(self, source=None, filename="<input>", module_loader=None,
                 search_paths=None, argv=None, interactive=False):
        self.source = source
        self.filename = filename
        default_paths = ["."]
        if getattr(sys, "frozen", False):
            meipass = getattr(sys, "_MEIPASS", None)
            if meipass and meipass not in default_paths:
                default_paths.append(meipass)
        self.module_loader = module_loader or ModuleLoader(search_paths or default_paths)
        self.interactive = interactive
        self.builtins = make_builtins(argv or ())
        self.scope = Scope(None, None)  # üst düzey değişkenler
        # Gerçek modül sözlüğü: PyPy üst düzey değişkenleri ancak bunda hızlandırır
        self.globals = ModuleType("zdl").__dict__
        self.globals.update({
            **HELPERS, **{f"$v_{name}": value for name, value in self.builtins.items()},
            "$import": self._import, "$member": _member, "$rebind": _rebind,
            "$bound_method": _bound_method, "$dynamic": self._dynamic,
        })

    def _import(self, path, package):
        return self.module_loader.load_package(path) if package else self.module_loader.load(path)

    def _find_builtin_module(self, path):
        """`math`, `math.stats` veya `regex`; kullanıcının aynı adlı dosyası varsa None."""
        root, *rest = path.split(".")
        if root not in BUILTIN_MODULES and path not in libs.LIBRARIES \
                or self.module_loader.find_file(path) is not None:
            return None
        if path in libs.LIBRARIES:
            return libs.load(path)
        module = self.builtins[root]
        for part in rest:
            module = module.__dict__.get(part) if isinstance(module, Module) else None
        return module if isinstance(module, Module) else None

    def exports(self):
        """Üst düzey isimler: {ad: değer}"""
        return {name: self.globals[var.pyname] for name, var in self.scope.vars.items()
                if var.pyname in self.globals}

    def _dynamic(self, name):
        """REPL'de derlerken bilinmeyen isim, çalışırken tanımlanmış olabilir."""
        values = self.exports()
        if name in values:
            return values[name]
        message, hint = undefined(name, [*values, *self.builtins])
        raise ZdlRuntimeError(message, hint=hint)

    def run(self, program):
        """Programı çalıştırır. `interactive` ise son ifadenin değerini döner."""
        if self.interactive:  # yarıda kalan bir tanım ismi tutmasın
            for name, var in list(self.scope.vars.items()):
                if var.pyname not in self.globals:
                    del self.scope.vars[name]
        unit = Unit(self.filename, self.source)
        unit.names = lambda: [*self.scope.vars, *self.builtins]
        compiler = Compiler(unit, self.scope, self.builtins, self._find_builtin_module,
                            self.interactive)
        depth = sys.getrecursionlimit()
        try:
            code, constants = compiler.compile(program)
            self.globals.update(constants)
            self.globals["$result"] = None
            sys.setrecursionlimit(max(depth, _DEPTH))
            if hasattr(gc, "freeze"):  # derleyicinin nesnelerini her toplamada yeniden gezme
                gc.freeze()
            exec(code, self.globals)
        except ZdlError as e:
            raise convert(e) from None
        except Exception as e:
            raise convert(e) from None
        finally:
            sys.setrecursionlimit(depth)
        return self.globals["$result"]
