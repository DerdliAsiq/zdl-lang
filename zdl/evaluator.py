import copy
import os
import sys

from . import ast_nodes as ast
from .errors import (
    ZdlError, ZdlRuntimeError, ReturnSignal, BreakSignal, ContinueSignal, ZdlThrowable,
    python_error,
)


class Range:
    def __init__(self, start, stop, inclusive=False, step=1):
        if step == 0:
            raise ZdlRuntimeError("range() step must not be zero", type_name="ValueError")
        self.start = start
        self.stop = stop
        self.inclusive = inclusive
        self.step = step

    def _py_range(self):
        if self.inclusive:
            adjustment = -1 if self.step < 0 else 1
            stop = self.stop + adjustment
        else:
            stop = self.stop
        try:
            return range(self.start, stop, self.step)
        except (TypeError, ValueError) as e:
            raise ZdlRuntimeError(f"Invalid range: {e}", type_name="TypeError")

    def __iter__(self):
        return iter(self._py_range())

    def __len__(self):
        return len(self._py_range())

    def __getitem__(self, idx):
        return list(self)[idx]

    def __repr__(self):
        op = "..=" if self.inclusive else ".."
        return f"{self.start}{op}{self.stop}"


class Environment:
    def __init__(self, parent=None):
        self.parent = parent
        self.values = {}

    def define(self, name, value, mutable):
        if name in self.values:
            raise ZdlRuntimeError(f"'{name}' is already defined")
        self.values[name] = [value, mutable]

    def get(self, name, line=None, col=None, evaluator=None):
        env = self
        while env is not None:
            if name in env.values:
                return env.values[name][0]
            env = env.parent
        hint = None
        if evaluator is not None:
            suggestion = evaluator._suggest(name, evaluator._all_visible_names(self))
            if suggestion:
                hint = f"did you mean '{suggestion}'?"
        raise ZdlRuntimeError(f"'{name}' is not defined", line, col, hint=hint)

    def set(self, name, value, line=None, col=None):
        env = self
        while env is not None:
            if name in env.values:
                if not env.values[name][1]:
                    raise ZdlRuntimeError(
                        f"Cannot assign to immutable '{name}'", line, col,
                    )
                env.values[name][0] = value
                return
            env = env.parent
        raise ZdlRuntimeError(f"'{name}' is not defined", line, col)

    def delete(self, name, line=None, col=None):
        if name in self.values:
            if not self.values[name][1]:
                raise ZdlRuntimeError(
                    f"Cannot delete immutable '{name}'", line, col,
                )
            del self.values[name]
            return
        if self.parent:
            self.parent.delete(name, line, col)
            return
        raise ZdlRuntimeError(f"'{name}' is not defined", line, col)


class Function:
    def __init__(self, name, params, body, closure, evaluator, rest=None, kwrest=None,
                 defaults=None, defining_class=None, is_static=False, is_classmethod=False):
        self.name = name
        self.params = params
        self.rest = rest  # `*args` adı
        self.kwrest = kwrest  # `**kwargs` adı
        self.defaults = defaults or {}  # {parametre: ifade}; her çağrıda hesaplanır
        self.body = body
        self.closure = closure
        self.evaluator = evaluator  # tanımlayan dosyanın evaluator'ı
        self.defining_class = defining_class
        self.is_static = is_static
        self.is_classmethod = is_classmethod
        self.passes_cls = params[:1] == ["cls"]

    def __repr__(self):
        return f"<fn {self.name or '<lambda>'}()>"


class BuiltinFunction:
    is_static = is_classmethod = False

    def __init__(self, name, fn, named=()):
        self.name = name
        self.fn = fn
        self.named = named  # kabul edilen isimli argümanlar

    def __repr__(self):
        return f"<builtin {self.name}>"


class BuiltinType(BuiltinFunction):
    """`int`, `list` gibi: çağrılınca dönüştürür; `type()` ve `isinstance()` için türdür."""

    def __eq__(self, other):
        return isinstance(other, BuiltinType) and other.name == self.name

    def __hash__(self):
        return hash(self.name)

    def __repr__(self):
        return f"<type {self.name}>"


class BoundMethod:
    def __init__(self, target, name, fn):
        self.target = target
        self.name = name
        self.fn = fn

    def __repr__(self):
        return f"<method {self.name}>"


class BoundClassMethod:
    def __init__(self, cls, fn):
        self.cls = cls
        self.fn = fn

    def __repr__(self):
        return f"<classmethod {self.fn.name}>"


def _c3_mro(cls, bases):
    """C3 sıralaması: alt sınıf üsttekinden, soldaki taban sağdakinden önce gelir."""
    mro = [cls]
    seqs = [list(base.mro) for base in bases] + [list(bases)]
    while any(seqs):
        seqs = [seq for seq in seqs if seq]
        head = next((seq[0] for seq in seqs
                     if not any(seq[0] in other[1:] for other in seqs)), None)
        if head is None:
            raise ZdlRuntimeError(
                f"Cannot create a consistent method resolution order for class '{cls.name}'")
        mro.append(head)
        for seq in seqs:
            if seq[0] is head:
                del seq[0]
    return mro


class Class:
    def __init__(self, name, bases, body, closure, evaluator):
        self.name = name
        self.bases = bases
        self.closure = closure
        self.evaluator = evaluator
        self.mro = _c3_mro(self, bases)
        self.methods = {}
        self.class_attrs = {}
        self.properties = {}
        for stmt in body:
            if isinstance(stmt, ast.FnDef):
                params = stmt.params
                if stmt.decorators and stmt.is_classmethod and params[:1] != ["cls"]:
                    # Sarmalayıcı `cls`'yi ancak argüman olarak iletebilir
                    params = ["cls"] + params
                fn = Function(
                    stmt.name, params, stmt.body, closure, evaluator, rest=stmt.rest,
                    kwrest=stmt.kwrest, defaults=stmt.defaults,
                    defining_class=self,
                    is_static=stmt.is_static,
                    is_classmethod=stmt.is_classmethod,
                )
                if stmt.decorators:
                    fn = evaluator._decorate_method(stmt, fn, closure)
                self.methods[stmt.name] = fn
            elif isinstance(stmt, (ast.LetStmt, ast.VarStmt)):
                value = evaluator.eval_expr(stmt.value, closure)
                self.class_attrs[stmt.name] = (value, isinstance(stmt, ast.VarStmt))
            elif isinstance(stmt, ast.PropertyDef):
                self.properties[stmt.name] = stmt
            elif isinstance(stmt, ast.PassStmt):
                pass
            else:
                raise ZdlRuntimeError(
                    f"Only methods, properties and let/var allowed in class body, "
                    f"got {type(stmt).__name__}",
                    stmt.line, stmt.col,
                )

    def lookup_method(self, name):
        for cls in self.mro:
            if name in cls.methods:
                return cls.methods[name]
        return None

    def lookup_attr(self, name):
        for cls in self.mro:
            if name in cls.class_attrs:
                return cls.class_attrs[name]
        return None

    def lookup_property(self, name):
        for cls in self.mro:
            if name in cls.properties:
                return cls.properties[name]
        return None

    def __repr__(self):
        return f"<class {self.name}>"


class Instance:
    def __init__(self, cls):
        self.cls = cls
        self.attrs = {}

    def __repr__(self):
        return f"<{self.cls.name} object>"

    def special(self, name, *args):
        method = self.cls.lookup_method(name)
        if method is None:
            raise TypeError(f"'{self.cls.name}' object has no {name}")
        return method.evaluator._call_function(method, [self, *args])

    def __hash__(self):
        if self.cls.lookup_method("__hash__") is not None:
            return self.special("__hash__")
        if self.cls.lookup_method("__eq__") is not None:
            raise TypeError(f"'{self.cls.name}' defines __eq__ but not __hash__")
        return id(self)

    def __bool__(self):
        for name in ("__bool__", "__len__"):
            if self.cls.lookup_method(name) is not None:
                return bool(self.special(name))
        return True

    def __len__(self):
        return self.special("__len__")

    def __iter__(self):
        return iter(self.special("__iter__"))

    def __contains__(self, item):
        if self.cls.lookup_method("__contains__") is not None:
            return bool(self.special("__contains__", item))
        return any(item == x for x in self)

    def __getitem__(self, key):
        return self.special("__getitem__", key)

    def __setitem__(self, key, value):
        self.special("__setitem__", key, value)

    def __delitem__(self, key):
        self.special("__delitem__", key)

    def __neg__(self):
        return self.special("__neg__")


def _add_operators():
    """`__add__` gibi ZDL metotlarını Python işleçlerine bağlar; böylece `sorted`, `sum`, `in`
    ve liste karşılaştırması da çalışır."""
    def binary(name):
        def call(self, other):
            if self.cls.lookup_method(name) is None:
                return NotImplemented
            return self.special(name, other)
        return call

    names = ["eq", "lt", "le", "gt", "ge"]
    for op in ("add", "sub", "mul", "truediv", "floordiv", "mod", "pow",
               "and", "or", "xor", "lshift", "rshift"):
        names += [op, "r" + op]
    for name in names:
        setattr(Instance, f"__{name}__", binary(f"__{name}__"))


_add_operators()


class ErrorClass(Class):
    """Yerleşik hata sınıfı. Kullanıcı sınıfları bundan türeyebilir."""

    def __init__(self, name, *bases):
        super().__init__(name, list(bases), [], None, None)

    def __repr__(self):
        return f"<error class {self.name}>"


def _error_init(args):
    instance, *rest = args
    if len(rest) > 1:
        raise ZdlRuntimeError(
            f"{instance.cls.name}() takes at most 1 argument, got {len(rest)}")
    instance.attrs["message"] = to_string(rest[0]) if rest else ""


def _error_classes():
    root = ErrorClass("Error")
    root.methods["__init__"] = BuiltinFunction("__init__", _error_init)
    classes = {"Error": root}
    for name in ("ValueError", "TypeError", "RuntimeError", "KeyError", "IndexError",
                 "ZeroDivisionError", "OverflowError", "RangeError", "AssertionError",
                 "OSError", "EOFError"):
        classes[name] = ErrorClass(name, root)
    classes["FileNotFoundError"] = ErrorClass("FileNotFoundError", classes["OSError"])
    return classes


# Tek kopya: bir modülün fırlattığı ValueError, başka dosyada da aynı sınıftır
ERROR_CLASSES = _error_classes()


def _throwable(instance, line, col):
    if instance.cls.lookup_method("__str__") is not None:
        message = to_string(instance)
    else:
        message = to_string(instance.attrs.get("message", ""))
    return ZdlThrowable(instance.cls.name, message, line, col, value=instance)


def to_string(v):
    """`print` ve `str()` çıktısı."""
    if isinstance(v, str):
        return v
    if isinstance(v, Instance):
        method = v.cls.lookup_method("__str__")
        if method is not None and not method.is_static and not method.is_classmethod:
            result = v.cls.evaluator._call_function(method, [v])
            if isinstance(result, str):
                return result
        if ERROR_CLASSES["Error"] in v.cls.mro:
            message = to_string(v.attrs.get("message", ""))
            return f"{v.cls.name}: {message}" if message else v.cls.name
    try:
        return _literal(v, ())
    except ValueError as e:  # Python'un int basamak sınırı
        raise python_error(e)


def _literal(v, parents):
    """Değerin ZDL yazımı: listenin içinde de `true`, `none`."""
    if v is None:
        return "none"
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, str):
        return repr(v)
    if not isinstance(v, (list, tuple, dict, set)):
        return str(v)
    if id(v) in parents:
        return "..."  # kendini içeren liste
    parents += (id(v),)
    if isinstance(v, dict):
        return "{" + ", ".join(f"{_literal(k, parents)}: {_literal(x, parents)}"
                               for k, x in v.items()) + "}"
    if isinstance(v, set):
        if not v:
            return "set()"
        try:
            v = sorted(v)  # çıktı her çalıştırmada aynı olsun
        except TypeError:
            pass
        return "{" + ", ".join(_literal(x, parents) for x in v) + "}"
    text = ", ".join(_literal(x, parents) for x in v)
    if isinstance(v, list):
        return f"[{text}]"
    return f"({text},)" if len(v) == 1 else f"({text})"


_TYPE_NAMES = (
    ("none", type(None)), ("bool", bool), ("int", int), ("float", float), ("str", str),
    ("list", list), ("tuple", tuple), ("dict", dict), ("set", set), ("range", Range),
    ("class", (Class, BuiltinType)),
    ("function", (Function, BuiltinFunction, BoundMethod, BoundClassMethod)),
)


def type_name(v):
    return next((name for name, cls in _TYPE_NAMES if isinstance(v, cls)),
                type(v).__name__.replace("Zdl", "").lower())


def _same(a, b):
    """`is`: aynı nesne. Sayı ve metinde Python'un önbelleğine bağlı kalmamak için değer."""
    if isinstance(a, (int, float, str, BuiltinType)):
        return type(a) is type(b) and a == b
    return a is b


def _iterate(iterable, line, col):
    try:
        iterator = iter(iterable)
    except TypeError:
        raise ZdlRuntimeError(f"'{to_string(iterable)}' is not iterable", line, col,
                              type_name="TypeError")
    return _guarded(iterator, line, col)


def _guarded(iterator, line, col):
    try:
        yield from iterator
    except ZdlError:
        raise
    except Exception as e:  # ör. gezilirken değişen sözlük, bozuk kodlamalı dosya
        raise python_error(e, line, col)


class Super:
    def __init__(self, instance, remaining):
        self.instance = instance
        self.remaining = remaining

    def __repr__(self):
        return "<super>"


class Module:
    def __init__(self, name):
        self.name = name
        self.attrs = {}

    def __repr__(self):
        return f"<module {self.name}>"


# Ön tanımlıdır; `import` ile de alınabilir
BUILTIN_MODULES = ("math", "random", "time", "os", "sys", "json")


class ModuleLoader:
    """`.zd` dosyalarından modül yükler, önbelleğe alır ve döngüsel import'u engeller."""

    def __init__(self, search_paths=None):
        self.search_paths = list(search_paths or ["."])
        self.cache = {}
        self.namespaces = {}
        self.loading = []

    def _find_file(self, name):
        parts = name.replace(".", os.sep)
        for base in self.search_paths:
            for candidate in (
                os.path.join(base, parts + ".zd"),
                os.path.join(base, parts, "__init__.zd"),
            ):
                if os.path.isfile(candidate):
                    return os.path.abspath(candidate)
        return None

    def load(self, name, line=None, col=None):
        path = self._find_file(name)
        if path is None:
            raise ZdlRuntimeError(f"module '{name}' not found", line, col)
        if path in self.cache:
            return self.cache[path]
        if path in self.loading:
            raise ZdlRuntimeError(f"circular import detected for '{name}'", line, col)
        from .lexer import Lexer
        from .parser import Parser
        self.loading.append(path)
        try:
            try:
                with open(path, "r", encoding="utf-8") as f:
                    source = f.read()
            except (OSError, UnicodeDecodeError) as e:
                raise ZdlRuntimeError(f"cannot read module '{name}': {e}", line, col)
            try:
                program = Parser(Lexer(source).tokenize()).parse_program()
            except ZdlError as e:
                e.attach(path, source)
                raise
            module_eval = Evaluator(
                source=source, filename=path,
                module_loader=self, search_paths=self.search_paths,
            )
            module_eval.run(program)
            module = Module(name)
            module.attrs = {k: v[0] for k, v in module_eval.global_env.values.items()}
            self.cache[path] = module
            return module
        finally:
            self.loading.pop()

    def load_package(self, name, line=None, col=None):
        """`import a.b` için `a`'yı döner; alt modülleri öznitelik olarak bağlar."""
        parts = name.split(".")
        top = parent = None
        for i, part in enumerate(parts, 1):
            full = ".".join(parts[:i])
            path = self._find_file(full)
            if i < len(parts) and (path is None or path in self.loading):
                # `__init__.zd` yok ya da şu an yükleniyor: boş ad alanı kullan
                module = self.namespaces.setdefault(full, Module(full))
            else:
                module = self.load(full, line, col)
            if parent is None:
                top = module
            else:
                parent.attrs[part] = module
            parent = module
        return top


# ---------- yerleşik türlerin metotları ----------

def _methods(cls, custom=None, **counts):
    """{ad: (fonksiyon, en az, en çok argüman)}; `custom` Python'dan farklı davrananlar."""
    custom = custom or {}
    table = {}
    for name, count in counts.items():
        low, high = count if isinstance(count, tuple) else (count, count)
        table[name] = (custom.get(name) or getattr(cls, name), low, high)
    return table


_METHODS = (
    (list, _methods(list, append=1, extend=1, insert=2, pop=(0, 1), remove=1, index=(1, 3),
                    count=1, clear=0, copy=0, reverse=0)),
    (str, _methods(
        str, {"join": lambda s, items: s.join(map(to_string, items)),
              "contains": lambda s, part: part in s},
        upper=0, lower=0, title=0, capitalize=0, strip=(0, 1), lstrip=(0, 1), rstrip=(0, 1),
        split=(0, 2), splitlines=0, join=1, replace=(2, 3), startswith=1, endswith=1,
        find=(1, 3), contains=1, format=(0, 1000), count=(1, 3), isdigit=0, isalpha=0)),
    (dict, _methods(
        dict, {"keys": list, "values": lambda d: list(d.values()),
               "items": lambda d: [[k, v] for k, v in d.items()]},
        keys=0, values=0, items=0, get=(1, 2), pop=(1, 2), setdefault=(1, 2), update=1,
        clear=0, copy=0)),
    (set, _methods(set, add=1, remove=1, discard=1, union=1, intersection=1, difference=1,
                   issubset=1, clear=0, copy=0)),
    (tuple, _methods(tuple, count=1, index=(1, 3))),
)


class Evaluator:
    def __init__(self, source=None, filename="<input>", module_loader=None,
                 search_paths=None, argv=None):
        self.builtin_env = Environment()  # ayrı kapsam: kullanıcı aynı adı tanımlayabilir
        self.global_env = Environment(parent=self.builtin_env)
        self.source = source
        self.filename = filename
        default_paths = ["."]
        if getattr(sys, "frozen", False):
            meipass = getattr(sys, "_MEIPASS", None)
            if meipass and meipass not in default_paths:
                default_paths.append(meipass)
        self.module_loader = module_loader or ModuleLoader(search_paths or default_paths)
        self.argv = argv if argv is not None else []
        self._install_builtins()

    def _install_builtins(self):
        b = self.builtin_env
        b.define("print", BuiltinFunction("print", self._builtin_print, ("sep", "end")), False)
        b.define("len", BuiltinFunction("len", self._builtin_len), False)
        for name, fn in (
            ("str", self._builtin_str), ("int", self._builtin_int),
            ("float", self._builtin_float), ("bool", self._builtin_bool),
            ("list", lambda args: list(*args)), ("tuple", lambda args: tuple(*args)),
            ("dict", lambda args: dict(*args)), ("set", lambda args: set(*args)),
        ):
            b.define(name, BuiltinType(name, fn), False)
        for name, fn in (("ord", ord), ("chr", chr), ("abs", abs), ("round", round)):
            b.define(name, BuiltinFunction(name, lambda args, fn=fn: fn(*args)), False)
        b.define("input", BuiltinFunction("input", self._builtin_input), False)
        b.define("type", BuiltinFunction("type", self._builtin_type), False)
        b.define("isinstance", BuiltinFunction("isinstance", self._builtin_isinstance), False)
        b.define("map", BuiltinFunction("map", self._builtin_map), False)
        b.define("filter", BuiltinFunction("filter", self._builtin_filter), False)
        b.define("reduce", BuiltinFunction("reduce", self._builtin_reduce), False)
        b.define("range", BuiltinFunction("range", self._builtin_range), False)
        b.define("sum", BuiltinFunction("sum", self._builtin_sum), False)
        b.define("sorted", BuiltinFunction("sorted", self._builtin_sorted,
                                           ("key", "reverse")), False)
        for name, fn in (("min", min), ("max", max)):
            b.define(name, BuiltinFunction(name, self._min_max(fn), ("key",)), False)
        self._list_sort = BuiltinFunction("sort", self._sort, ("key", "reverse"))
        b.define("reversed", BuiltinFunction("reversed", self._builtin_reversed), False)
        b.define("enumerate", BuiltinFunction("enumerate", self._builtin_enumerate), False)
        b.define("zip", BuiltinFunction("zip", self._builtin_zip), False)
        b.define("any", BuiltinFunction("any", self._builtin_any), False)
        b.define("all", BuiltinFunction("all", self._builtin_all), False)
        for name, cls in ERROR_CLASSES.items():
            b.define(name, cls, False)
        self._install_modules()
        from . import mathlib, stdlib
        mathlib.install(self)
        stdlib.install(self)

    def _builtin_print(self, args, sep=" ", end="\n"):
        print(*map(to_string, args), sep=to_string(sep), end=to_string(end))

    def _key(self, fn):
        return None if fn is None else lambda x: self._call_value(fn, [x], None, None)

    def _min_max(self, fn):
        return lambda args, key=None: fn(*args, key=self._key(key))

    def _sort(self, args, key=None, reverse=False):
        if len(args) != 1:
            raise ZdlRuntimeError("list.sort() takes no positional arguments")
        args[0].sort(key=self._key(key), reverse=bool(reverse))

    def _builtin_input(self, args):
        if len(args) > 1:
            raise ZdlRuntimeError("input() takes 0 or 1 argument")
        return input(*map(to_string, args))

    def _builtin_type(self, args):
        if len(args) != 1:
            raise ZdlRuntimeError("type() takes 1 argument")
        if isinstance(args[0], Instance):
            return args[0].cls
        name = type_name(args[0])
        known = self.builtin_env.values.get(name, [None])[0]
        return known if isinstance(known, BuiltinType) else BuiltinType(name, self._no_constructor)

    def _no_constructor(self, args):
        raise ZdlRuntimeError("this type cannot be created by calling it")

    def _builtin_isinstance(self, args):
        if len(args) != 2:
            raise ZdlRuntimeError("isinstance() takes 2 arguments")
        value, expected = args
        if isinstance(expected, (list, tuple)):
            return any(self._builtin_isinstance([value, t]) for t in expected)
        if isinstance(expected, Class):
            return isinstance(value, Instance) and expected in value.cls.mro
        if isinstance(expected, BuiltinType):
            return type_name(value) == expected.name
        raise ZdlRuntimeError("isinstance() needs a type or class", type_name="TypeError")

    def _builtin_len(self, args):
        if len(args) != 1:
            raise ZdlRuntimeError("len() takes 1 argument")
        return len(args[0])

    def _builtin_str(self, args):
        if len(args) != 1:
            raise ZdlRuntimeError("str() takes 1 argument")
        return self._to_string(args[0])

    def _builtin_int(self, args):
        if not 1 <= len(args) <= 2:
            raise ZdlRuntimeError("int() takes 1 or 2 arguments")
        return int(*args)

    def _builtin_float(self, args):
        if len(args) != 1:
            raise ZdlRuntimeError("float() takes 1 argument")
        return float(args[0])

    def _builtin_bool(self, args):
        if len(args) != 1:
            raise ZdlRuntimeError("bool() takes 1 argument")
        return self._truthy(args[0])

    def _builtin_sum(self, args):
        if len(args) != 1:
            raise ZdlRuntimeError("sum() takes 1 argument")
        try:
            return sum(args[0])
        except TypeError:
            raise ZdlRuntimeError("sum() needs an iterable of numbers", type_name="TypeError")

    def _builtin_sorted(self, args, key=None, reverse=False):
        if len(args) != 1:
            raise ZdlRuntimeError("sorted() takes 1 argument")
        return sorted(args[0], key=self._key(key), reverse=bool(reverse))

    def _builtin_reversed(self, args):
        if len(args) != 1:
            raise ZdlRuntimeError("reversed() takes 1 argument")
        return list(reversed(list(args[0])))

    def _builtin_enumerate(self, args):
        if len(args) != 1:
            raise ZdlRuntimeError("enumerate() takes 1 argument")
        return [[i, v] for i, v in enumerate(args[0])]

    def _builtin_zip(self, args):
        if len(args) < 2:
            raise ZdlRuntimeError("zip() takes at least 2 arguments")
        return [list(t) for t in zip(*args)]

    def _builtin_any(self, args):
        if len(args) != 1:
            raise ZdlRuntimeError("any() takes 1 argument")
        return any(self._truthy(x) for x in args[0])

    def _builtin_all(self, args):
        if len(args) != 1:
            raise ZdlRuntimeError("all() takes 1 argument")
        return all(self._truthy(x) for x in args[0])

    def _install_modules(self):
        import random as _random
        import time as _time

        b = self.builtin_env

        r = Module("random")
        r.attrs["random"] = BuiltinFunction("random", lambda a: _random.random())
        r.attrs["randint"] = BuiltinFunction("randint", lambda a: _random.randint(*a))
        r.attrs["randrange"] = BuiltinFunction("randrange", lambda a: _random.randrange(*a))
        r.attrs["choice"] = BuiltinFunction("choice", lambda a: _random.choice(*a))
        r.attrs["uniform"] = BuiltinFunction("uniform", lambda a: _random.uniform(*a))
        r.attrs["shuffle"] = BuiltinFunction("shuffle", lambda a: self._random_shuffle(a))
        r.attrs["sample"] = BuiltinFunction("sample", lambda a: _random.sample(*a))
        r.attrs["seed"] = BuiltinFunction("seed", lambda a: _random.seed(*a) or None)
        b.define("random", r, False)

        t = Module("time")
        t.attrs["now"] = BuiltinFunction("now", lambda a: _time.time())
        t.attrs["time"] = BuiltinFunction("time", lambda a: _time.time())
        t.attrs["sleep"] = BuiltinFunction("sleep", lambda a: _time.sleep(*a) or None)
        t.attrs["perf"] = BuiltinFunction("perf", lambda a: _time.perf_counter())
        b.define("time", t, False)

    def _random_shuffle(self, args):
        import random as _random
        if len(args) != 1:
            raise ZdlRuntimeError("shuffle() takes 1 argument")
        _random.shuffle(args[0])
        return None

    def _is_callable(self, fn):
        if isinstance(fn, Instance):
            return fn.cls.lookup_method("__call__") is not None
        return isinstance(fn, (Function, BuiltinFunction, BoundMethod, BoundClassMethod, Class))

    def _iterable_items(self, iterable, name):
        try:
            return iter(iterable)
        except TypeError:
            raise ZdlRuntimeError(f"{name}() needs an iterable", type_name="TypeError")

    def _builtin_map(self, args):
        if len(args) != 2:
            raise ZdlRuntimeError("map() takes 2 arguments")
        if self._is_callable(args[0]):
            fn, iterable = args
        else:
            iterable, fn = args
        if not self._is_callable(fn):
            raise ZdlRuntimeError("map() needs a function")
        return [self._call_value(fn, [item], None, None) for item in self._iterable_items(iterable, "map")]

    def _builtin_filter(self, args):
        if len(args) != 2:
            raise ZdlRuntimeError("filter() takes 2 arguments")
        if self._is_callable(args[0]):
            fn, iterable = args
        else:
            iterable, fn = args
        if not self._is_callable(fn):
            raise ZdlRuntimeError("filter() needs a function")
        return [item for item in self._iterable_items(iterable, "filter")
                if self._truthy(self._call_value(fn, [item], None, None))]

    def _builtin_reduce(self, args):
        if len(args) == 2:
            a, b = args
            if self._is_callable(a):
                fn, iterable = a, b
            else:
                iterable, fn = a, b
            has_init = False
            init = None
        elif len(args) == 3:
            a, b, c = args
            if self._is_callable(a):
                fn, iterable, init = a, b, c
            else:
                iterable, fn, init = a, b, c
            has_init = True
        else:
            raise ZdlRuntimeError("reduce() takes 2 or 3 arguments")
        if not self._is_callable(fn):
            raise ZdlRuntimeError("reduce() needs a function")
        items = list(self._iterable_items(iterable, "reduce"))
        if has_init:
            acc = init
        else:
            if not items:
                raise ZdlRuntimeError("reduce() of empty list without initial value", type_name="ValueError")
            acc = items[0]
            items = items[1:]
        for item in items:
            acc = self._call_value(fn, [acc, item], None, None)
        return acc

    def _builtin_range(self, args):
        if len(args) == 1:
            return Range(0, args[0], False)
        if len(args) == 2:
            return Range(args[0], args[1], False)
        if len(args) == 3:
            return Range(args[0], args[1], False, args[2])
        raise ZdlRuntimeError("range() takes 1-3 arguments")

    def _call_builtin(self, fn, args, line, col, kwargs):
        try:
            if not kwargs:
                return fn.fn(args)
            for name in kwargs:
                if name not in fn.named:
                    raise ZdlRuntimeError(
                        f"{fn.name}() got an unexpected named argument '{name}'", line, col)
            return fn.fn(args, **kwargs)
        except ZdlError:
            raise
        except Exception as e:
            raise python_error(e, line, col)

    def _bind_args(self, fn, args, kwargs, line, col):
        """Çağrıyı parametrelerle eşler; varsayılanlar dışındaki değerleri döner."""
        label = f"{fn.name or '<lambda>'}()"
        count = len(fn.params)
        if len(args) > count and fn.rest is None or (
                len(args) < count and not kwargs and not fn.defaults):
            limit = "at least " if fn.rest else "at most " if fn.defaults else ""
            raise ZdlRuntimeError(
                f"{label} takes {limit}{count} arguments, got {len(args)}", line, col)
        values = dict(zip(fn.params, args))
        extra = {}
        for name, value in (kwargs or {}).items():
            if name in values:
                raise ZdlRuntimeError(f"{label} got '{name}' twice", line, col)
            if name in fn.params:
                values[name] = value
            elif fn.kwrest is not None:
                extra[name] = value
            else:
                raise ZdlRuntimeError(
                    f"{label} got an unexpected named argument '{name}'", line, col)
        for name in fn.params:
            if name not in values and name not in fn.defaults:
                raise ZdlRuntimeError(f"{label} is missing argument '{name}'", line, col)
        if fn.rest is not None:
            values[fn.rest] = args[count:]
        if fn.kwrest is not None:
            values[fn.kwrest] = extra
        return values

    def _call_function(self, fn, args, line=None, col=None, implicit_cls=None, kwargs=None):
        if isinstance(fn, BoundMethod):
            return self._call_function(fn.fn, [fn.target] + args, line, col, None, kwargs)
        if isinstance(fn, BoundClassMethod):
            if fn.fn.passes_cls:
                return self._call_function(fn.fn, [fn.cls] + args, line, col, None, kwargs)
            return self._call_function(fn.fn, args, line, col, fn.cls, kwargs)
        if isinstance(fn, BuiltinFunction):
            return self._call_builtin(fn, args, line, col, kwargs)
        if isinstance(fn, Function):
            if fn.evaluator is not self:
                # Hatalar fonksiyonun tanımlandığı dosyayı göstersin
                return fn.evaluator._call_function(fn, args, line, col, implicit_cls, kwargs)
            call_env = Environment(parent=fn.closure)
            values = self._bind_args(fn, args, kwargs, line, col)
            for name, val in values.items():
                call_env.define(name, val, mutable=True)
            if implicit_cls is not None:
                call_env.define("cls", implicit_cls, mutable=False)
            if fn.defining_class is not None:
                # super() için; adı ZDL kodundan yazılamaz
                call_env.define("<class>", fn.defining_class, mutable=False)
            try:
                for name, stmt in fn.defaults.items():
                    if name not in values:  # önceki parametreleri görebilir
                        call_env.define(name, self.eval_expr(stmt, call_env), mutable=True)
                for stmt in fn.body:
                    self.exec_stmt(stmt, call_env)
            except ReturnSignal as r:
                return r.value
            except ZdlError as e:
                self._attach_source(e, stmt)
                raise
            except RecursionError:
                raise ZdlRuntimeError("maximum recursion depth exceeded",
                                      line, col) from None
            return None
        raise ZdlRuntimeError(f"'{fn}' is not callable", line, col)

    def _bind_method(self, target, name, method):
        if method.is_static:
            return method
        if method.is_classmethod:
            cls = target.cls if isinstance(target, Instance) else target
            return BoundClassMethod(cls, method)
        if isinstance(target, Instance):
            return BoundMethod(target, name, method)
        return method

    def _instance_attr(self, target, name, line, col):
        """Metot dışındaki nitelik; yoksa AttributeError."""
        if name in target.attrs:
            return target.attrs[name]
        prop = target.cls.lookup_property(name)
        if prop is not None:
            return self._property_value(target, prop, line, col)
        attr = target.cls.lookup_attr(name)
        if attr is None:
            raise AttributeError(name)
        return attr[0]

    def _invoke_method(self, target, name, args, line, col, kwargs=None):
        if isinstance(target, Super):
            for cls in target.remaining:
                if name in cls.methods:
                    return self._call_function(cls.methods[name], [target.instance] + args,
                                               line, col, None, kwargs)
            if name == "__init__" and not args and not kwargs:
                return None  # zincirin sonu: ortak bir kök sınıf yok
            raise ZdlRuntimeError(f"super() has no method '{name}'", line, col)
        if isinstance(target, Module):
            if name not in target.attrs:
                raise ZdlRuntimeError(
                    f"module '{target.name}' has no method '{name}'", line, col,
                )
            return self._call_value(target.attrs[name], args, line, col, kwargs)
        if isinstance(target, (Class, Instance)):
            cls = target if isinstance(target, Class) else target.cls
            method = cls.lookup_method(name)
            if method is not None:
                return self._call_function(self._bind_method(target, name, method),
                                           args, line, col, None, kwargs)
            try:  # nitelikte saklanan fonksiyon: a.f(1)
                if target is cls:
                    fn = cls.lookup_attr(name)[0]
                else:
                    fn = self._instance_attr(target, name, line, col)
            except (AttributeError, TypeError):
                raise ZdlRuntimeError(f"'{cls.name}' has no method '{name}'", line, col)
            return self._call_value(fn, args, line, col, kwargs)
        if isinstance(target, list) and name == "sort":
            return self._call_builtin(self._list_sort, [target] + args, line, col, kwargs)
        if kwargs:
            raise ZdlRuntimeError(
                f"{name}() got an unexpected named argument '{next(iter(kwargs))}'", line, col)
        table = getattr(target, "zdl_methods", None)
        if table is None:
            table = next((t for cls, t in _METHODS if isinstance(target, cls)), None)
            if table is None:
                raise ZdlRuntimeError(f"Type '{type_name(target)}' has no methods", line, col)
        if name not in table:
            raise ZdlRuntimeError(f"'{type_name(target)}' has no method '{name}'", line, col)
        method = table[name]
        try:
            if not isinstance(method, tuple):
                return method(args, line, col)
            fn, low, high = method
            if not low <= len(args) <= high:
                limit = low if low == high else f"{low} to {high}"
                raise ZdlRuntimeError(
                    f"{type_name(target)}.{name}() takes {limit} arguments, got {len(args)}",
                    line, col)
            return fn(target, *args)
        except ZdlRuntimeError:
            raise
        except Exception as e:
            raise python_error(e, line, col)

    def run(self, program):
        try:
            for stmt in program.stmts:
                self.exec_stmt(stmt, self.global_env)
        except ZdlError as e:
            self._attach_source(e, stmt)
            raise

    def exec_block(self, stmts, env):
        try:
            for stmt in stmts:
                self.exec_stmt(stmt, env)
        except ZdlError as e:
            self._attach_source(e, stmt)
            raise

    def _attach_source(self, error, stmt):
        if (error.filename is None and error.line is None
                and isinstance(error, ZdlRuntimeError)):
            error.locate(stmt.line, stmt.col)
        error.attach(self.filename, self.source)

    def _all_visible_names(self, env):
        names = []
        seen = set()
        while env is not None:
            for name in env.values:
                if name not in seen:
                    seen.add(name)
                    names.append(name)
            env = env.parent
        return names

    @staticmethod
    def _suggest(name, candidates):
        def levenshtein(a, b):
            if len(a) < len(b):
                a, b = b, a
            prev = list(range(len(b) + 1))
            for i, ca in enumerate(a, 1):
                curr = [i]
                for j, cb in enumerate(b, 1):
                    curr.append(min(prev[j] + 1, curr[j - 1] + 1,
                                    prev[j - 1] + (ca != cb)))
                prev = curr
            return prev[-1]

        best = None
        best_dist = 3
        for candidate in candidates:
            dist = levenshtein(name, candidate)
            if dist < best_dist:
                best_dist = dist
                best = candidate
        return best if best_dist <= 2 else None

    def exec_stmt(self, stmt, env):
        if isinstance(stmt, ast.AssertStmt):
            if not self._truthy(self.eval_expr(stmt.cond, env)):
                msg = (self._to_string(self.eval_expr(stmt.message, env))
                       if stmt.message is not None else "assertion failed")
                error = Instance(ERROR_CLASSES["AssertionError"])
                error.attrs["message"] = msg
                raise _throwable(error, stmt.line, stmt.col)
        elif isinstance(stmt, ast.PassStmt):
            pass
        elif isinstance(stmt, ast.MultiAssignStmt):
            self._exec_multi_assign(stmt, env)
        elif isinstance(stmt, (ast.ImportStmt, ast.FromImportStmt)):
            self._exec_import(stmt, env)
        elif isinstance(stmt, ast.LetStmt):
            val = self.eval_expr(stmt.value, env)
            env.define(stmt.name, val, mutable=False)
        elif isinstance(stmt, ast.VarStmt):
            val = self.eval_expr(stmt.value, env)
            env.define(stmt.name, val, mutable=True)
        elif isinstance(stmt, ast.AssignStmt):
            val = self.eval_expr(stmt.value, env)
            env.set(stmt.name, val, stmt.line, stmt.col)
        elif isinstance(stmt, ast.IndexAssignStmt):
            target = self.eval_expr(stmt.target, env)
            index = self.eval_expr(stmt.index, env)
            value = self.eval_expr(stmt.value, env)
            try:
                target[index] = value
            except (TypeError, IndexError, KeyError, ValueError) as e:
                raise python_error(e, stmt.line, stmt.col,
                )
        elif isinstance(stmt, ast.FnDef):
            fn = Function(stmt.name, stmt.params, stmt.body, env, self, rest=stmt.rest,
                          kwrest=stmt.kwrest, defaults=stmt.defaults)
            if stmt.decorators:
                fn = self._decorate(stmt, fn, env)
            env.define(stmt.name, fn, mutable=False)
        elif isinstance(stmt, ast.ReturnStmt):
            val = None if stmt.value is None else self.eval_expr(stmt.value, env)
            raise ReturnSignal(val)
        elif isinstance(stmt, ast.ExprStmt):
            self.eval_expr(stmt.expr, env)
        elif isinstance(stmt, ast.IfStmt):
            self._exec_if(stmt, env)
        elif isinstance(stmt, ast.WhileStmt):
            self._exec_while(stmt, env)
        elif isinstance(stmt, ast.ForStmt):
            self._exec_for(stmt, env)
        elif isinstance(stmt, ast.WithStmt):
            self._exec_with(stmt, env)
        elif isinstance(stmt, ast.BreakStmt):
            raise BreakSignal()
        elif isinstance(stmt, ast.ContinueStmt):
            raise ContinueSignal()
        elif isinstance(stmt, ast.MatchStmt):
            self._exec_match(stmt, env)
        elif isinstance(stmt, ast.ThrowStmt):
            val = self.eval_expr(stmt.value, env)
            if not (isinstance(val, Instance) and ERROR_CLASSES["Error"] in val.cls.mro):
                raise ZdlRuntimeError(
                    f"throw expects an error value, got {type_name(val)}",
                    stmt.line, stmt.col,
                )
            raise _throwable(val, stmt.line, stmt.col)
        elif isinstance(stmt, ast.TryStmt):
            self._exec_try(stmt, env)
        elif isinstance(stmt, ast.ClassDef):
            self._exec_class(stmt, env)
        elif isinstance(stmt, ast.AttrAssignStmt):
            self._exec_attr_assign(stmt, env)
        elif isinstance(stmt, ast.AugAssignStmt):
            val = self.eval_expr(stmt.value, env)
            current = env.get(stmt.name, stmt.line, stmt.col)
            new_val = self._apply_binop(stmt.op[:-1], current, val,
                                        stmt.line, stmt.col)
            env.set(stmt.name, new_val, stmt.line, stmt.col)
        elif isinstance(stmt, ast.AugIndexAssignStmt):
            target = self.eval_expr(stmt.target, env)
            index = self.eval_expr(stmt.index, env)
            val = self.eval_expr(stmt.value, env)
            try:
                current = target[index]
            except (TypeError, IndexError, KeyError, ValueError) as e:
                raise python_error(e, stmt.line, stmt.col)
            new_val = self._apply_binop(stmt.op[:-1], current, val,
                                        stmt.line, stmt.col)
            try:
                target[index] = new_val
            except (TypeError, IndexError, KeyError, ValueError) as e:
                raise python_error(e, stmt.line, stmt.col)
        elif isinstance(stmt, ast.AugAttrAssignStmt):
            target = self.eval_expr(stmt.target, env)
            if not isinstance(target, Instance):
                raise ZdlRuntimeError(
                    f"Cannot set attribute on '{type(target).__name__}'",
                    stmt.line, stmt.col,
                )
            prop = target.cls.lookup_property(stmt.name)
            if stmt.name in target.attrs:
                current = target.attrs[stmt.name]
            elif prop is not None:
                current = self._property_value(target, prop,
                                               stmt.line, stmt.col)
            else:
                attr = target.cls.lookup_attr(stmt.name)
                if attr is None:
                    raise ZdlRuntimeError(
                        f"'{target.cls.name}' has no attribute '{stmt.name}'",
                        stmt.line, stmt.col,
                    )
                current = attr[0]
            val = self.eval_expr(stmt.value, env)
            new_val = self._apply_binop(stmt.op[:-1], current, val,
                                        stmt.line, stmt.col)
            if prop is not None:
                self._call_property_setter(target, prop, new_val,
                                           stmt.line, stmt.col)
            else:
                target.attrs[stmt.name] = new_val
        elif isinstance(stmt, ast.DelStmt):
            for target_expr in stmt.targets:
                self._exec_del(target_expr, env)
        else:
            raise ZdlRuntimeError(f"Unknown statement: {type(stmt).__name__}")

    def _exec_multi_assign(self, stmt, env):
        value = self.eval_expr(stmt.value, env)
        targets = stmt.targets
        bindings = {}
        if len(targets) == 1:
            sub = self._match_pattern(targets[0], value, env)
            if sub is None:
                raise ZdlRuntimeError(
                    f"Cannot unpack '{self._to_string(value)}'",
                    stmt.line, stmt.col, type_name="ValueError")
            bindings.update(sub)
        else:
            if not isinstance(value, (list, tuple)) or len(value) != len(targets):
                raise ZdlRuntimeError(
                    f"Cannot unpack {len(targets)} values from "
                    f"'{self._to_string(value)}'", stmt.line, stmt.col, type_name="ValueError")
            for pat, item in zip(targets, value):
                sub = self._match_pattern(pat, item, env)
                if sub is None:
                    raise ZdlRuntimeError(
                        f"Cannot unpack '{self._to_string(value)}'",
                        stmt.line, stmt.col, type_name="ValueError")
                bindings.update(sub)
        for name, val in bindings.items():
            if stmt.kind in ("let", "var"):
                env.define(name, val, mutable=(stmt.kind == "var"))
            else:
                env.set(name, val, stmt.line, stmt.col)

    def _builtin_module(self, path):
        """`math` veya `math.stats` gibi yerleşik modül; değilse None."""
        root, *rest = path.split(".")
        if root not in BUILTIN_MODULES:
            return None
        module = self.builtin_env.values[root][0]
        for part in rest:
            module = module.attrs.get(part) if isinstance(module, Module) else None
        return module if isinstance(module, Module) else None

    def _bind_module(self, name, module, env):
        # Aynı modülü yeniden bağlamak hata değildir (`import a.b` + `import a.c`, `import math`)
        if name not in env.values or env.values[name][0] is not module:
            env.define(name, module, mutable=False)

    def _exec_import(self, stmt, env):
        builtin = None
        if self.module_loader._find_file(stmt.module_path) is None:  # kullanıcının dosyası önce
            builtin = self._builtin_module(stmt.module_path)
        if builtin is not None and isinstance(stmt, ast.ImportStmt) and not stmt.alias:
            root = stmt.module_path.split(".")[0]
            self._bind_module(root, self.builtin_env.values[root][0], env)
            return
        if isinstance(stmt, ast.ImportStmt) and not stmt.alias and "." in stmt.module_path:
            module = self.module_loader.load_package(stmt.module_path,
                                                     stmt.line, stmt.col)
            self._bind_module(stmt.module_path.split(".")[0], module, env)
            return
        module = builtin or self.module_loader.load(stmt.module_path, stmt.line, stmt.col)
        if isinstance(stmt, ast.ImportStmt):
            env.define(stmt.alias or stmt.module_path, module, mutable=False)
            return
        for name, alias in stmt.items:
            if name not in module.attrs:
                raise ZdlRuntimeError(
                    f"cannot import name '{name}' from '{stmt.module_path}'",
                    stmt.line, stmt.col,
                )
            env.define(alias or name, module.attrs[name], mutable=False)

    def _exec_if(self, stmt, env):
        if self._truthy(self.eval_expr(stmt.cond, env)):
            self.exec_block(stmt.body, Environment(parent=env))
            return
        for cond, body in stmt.elifs:
            if self._truthy(self.eval_expr(cond, env)):
                self.exec_block(body, Environment(parent=env))
                return
        if stmt.else_body is not None:
            self.exec_block(stmt.else_body, Environment(parent=env))

    def _exec_while(self, stmt, env):
        while self._truthy(self.eval_expr(stmt.cond, env)):
            iter_env = Environment(parent=env)
            try:
                self.exec_block(stmt.body, iter_env)
            except BreakSignal:
                break
            except ContinueSignal:
                continue

    def _exec_for(self, stmt, env):
        iterable = self.eval_expr(stmt.iterable, env)
        iterator = _iterate(iterable, stmt.line, stmt.col)
        names = stmt.vars or [stmt.var]
        for item in iterator:
            iter_env = Environment(parent=env)
            if len(names) > 1:
                if not isinstance(item, (list, tuple)) or len(item) != len(names):
                    raise ZdlRuntimeError(
                        f"Cannot unpack {len(names)} values from '{self._to_string(item)}'",
                        stmt.line, stmt.col, type_name="ValueError")
                for name, value in zip(names, item):
                    iter_env.define(name, value, mutable=True)
            else:
                iter_env.define(names[0], item, mutable=True)
            try:
                self.exec_block(stmt.body, iter_env)
            except BreakSignal:
                break
            except ContinueSignal:
                continue

    def _exec_match(self, stmt, env):
        value = self.eval_expr(stmt.value, env)
        for case in stmt.cases:
            bindings = self._match_pattern(case.pattern, value, env)
            if bindings is None:
                continue
            case_env = Environment(parent=env)
            for name, val in bindings.items():
                case_env.define(name, val, mutable=True)
            if case.guard is not None:
                if not self._truthy(self.eval_expr(case.guard, case_env)):
                    continue
            self.exec_block(case.body, case_env)
            return

    def _match_pattern(self, pattern, value, env):
        if isinstance(pattern, ast.WildcardPattern):
            return {}
        if isinstance(pattern, ast.BindPattern):
            return {pattern.name: value}
        if isinstance(pattern, ast.LiteralPattern):
            pattern_value = self.eval_expr(pattern.value, env)
            if value == pattern_value:
                return {}
            return None
        if isinstance(pattern, ast.ClassPattern):
            expected = env.get(pattern.name, pattern.line, pattern.col, self)
            return {} if self._builtin_isinstance([value, expected]) else None
        if isinstance(pattern, ast.RangePattern):
            if not isinstance(value, (int, float)):
                return None
            if pattern.inclusive:
                if pattern.start <= value <= pattern.stop:
                    return {}
            else:
                if pattern.start <= value < pattern.stop:
                    return {}
            return None
        if isinstance(pattern, ast.OrPattern):
            for p in pattern.patterns:
                result = self._match_pattern(p, value, env)
                if result is not None:
                    return result
            return None
        if isinstance(pattern, ast.ListPattern):
            if not isinstance(value, (list, tuple)):
                return None
            result = {}
            if pattern.rest_name is not None:
                if len(value) < len(pattern.elements):
                    return None
                for pat, val in zip(pattern.elements, value[:len(pattern.elements)]):
                    sub = self._match_pattern(pat, val, env)
                    if sub is None:
                        return None
                    result.update(sub)
                result[pattern.rest_name] = value[len(pattern.elements):]
                return result
            else:
                if len(value) != len(pattern.elements):
                    return None
                for pat, val in zip(pattern.elements, value):
                    sub = self._match_pattern(pat, val, env)
                    if sub is None:
                        return None
                    result.update(sub)
                return result
        if isinstance(pattern, ast.DictPattern):
            if not isinstance(value, dict):
                return None
            result = {}
            for key, val_pattern in pattern.entries:
                if key not in value:
                    return None
                sub = self._match_pattern(val_pattern, value[key], env)
                if sub is None:
                    return None
                result.update(sub)
            return result
        raise ZdlRuntimeError(f"Unknown pattern: {type(pattern).__name__}")

    def _exec_try(self, stmt, env):
        try:
            try:
                self.exec_block(stmt.try_body, Environment(parent=env))
            except ZdlError as e:
                clause = self._matching_catch(stmt.catches, e, env)
                if clause is None:
                    raise
                catch_env = Environment(parent=env)
                if clause.var:
                    # Yerleşik hatada mesaj metni, kullanıcının hata sınıfında nesne
                    value = getattr(e, "value", None)
                    if value is None or isinstance(value.cls, ErrorClass):
                        value = e.message
                    catch_env.define(clause.var, value, mutable=True)
                self.exec_block(clause.body, catch_env)
        finally:
            if stmt.finally_body is not None:
                self.exec_block(stmt.finally_body, Environment(parent=env))

    def _matching_catch(self, catches, error, env):
        if isinstance(error, ZdlThrowable):
            cls = error.value.cls
        else:  # programlama ve sözdizimi hatalarında tür yoktur; yakalanmazlar
            cls = ERROR_CLASSES.get(getattr(error, "type_name", None))
        if cls is None:
            return None
        for clause in catches:
            if clause.type is None:
                return clause
            expected = env.get(clause.type, clause.line, clause.col, self)
            if not isinstance(expected, Class):
                raise ZdlRuntimeError(f"'{clause.type}' is not an error class",
                                      clause.line, clause.col)
            if expected in cls.mro:
                return clause
        return None

    def _exec_with(self, stmt, env):
        ctx = self.eval_expr(stmt.expr, env)
        if isinstance(ctx, Instance) and ctx.cls.lookup_method("__exit__") is None:
            raise ZdlRuntimeError(f"'{ctx.cls.name}' has no method '__exit__'",
                                  stmt.line, stmt.col)
        value = self._invoke_method(ctx, "__enter__", [], stmt.line, stmt.col)
        block_env = Environment(parent=env)
        if stmt.name is not None:
            block_env.define(stmt.name, value, mutable=True)
        error = [None, None]
        try:
            self.exec_block(stmt.body, block_env)
        except ZdlThrowable as e:
            error = [e.type_name, e.message]
            raise
        except ZdlRuntimeError as e:
            error = [e.type_name or "RuntimeError", e.message]
            raise
        finally:
            self._invoke_method(ctx, "__exit__", error, stmt.line, stmt.col)

    def _decorate(self, stmt, value, env):
        """Dekoratörleri yukarıdan aşağı değerlendirir, aşağıdan yukarı uygular."""
        fns = [self.eval_expr(d, env) for d in stmt.decorators]
        for node, fn in zip(reversed(stmt.decorators), reversed(fns)):
            value = self._call_value(fn, [value], node.line, node.col)
        return value

    def _decorate_method(self, stmt, fn, env):
        result = self._decorate(stmt, fn, env)
        if not isinstance(result, Function):
            raise ZdlRuntimeError(
                f"decorator of method '{stmt.name}' must return a function",
                stmt.line, stmt.col)
        # Kopya: dekoratör aynı fonksiyonu başka yerde de kullanıyor olabilir
        result = copy.copy(result)
        result.is_static = fn.is_static
        result.is_classmethod = fn.is_classmethod
        result.passes_cls = fn.passes_cls
        return result

    def _exec_class(self, stmt, env):
        bases = []
        for base_name in stmt.bases:
            base = env.get(base_name, stmt.line, stmt.col)
            if not isinstance(base, Class):
                raise ZdlRuntimeError(
                    f"Cannot inherit from non-class '{base_name}'",
                    stmt.line, stmt.col,
                )
            bases.append(base)
        cls = Class(stmt.name, bases, stmt.body, env, self)
        if stmt.decorators:
            cls = self._decorate(stmt, cls, env)
        env.define(stmt.name, cls, mutable=False)

    def _call_property_setter(self, instance, prop, value, line, col):
        if prop.setter is None:
            raise ZdlRuntimeError(
                f"property '{prop.name}' has no setter", line, col,
            )
        owner = self._property_owner(instance, prop)
        fn = Function(f"{prop.name}.setter", ["self"] + list(prop.setter_params),
                      prop.setter, owner.closure, owner.evaluator,
                      defining_class=owner)
        self._call_function(fn, [instance, value], line, col)

    def _property_owner(self, instance, prop):
        return next(c for c in instance.cls.mro if c.properties.get(prop.name) is prop)

    def _property_value(self, instance, prop, line, col):
        if prop.getter is None:
            raise ZdlRuntimeError(
                f"property '{prop.name}' has no getter", line, col,
            )
        owner = self._property_owner(instance, prop)
        fn = Function(prop.name, ["self"], prop.getter, owner.closure,
                      owner.evaluator, defining_class=owner)
        return self._call_function(fn, [instance], line, col)

    def _exec_attr_assign(self, stmt, env):
        target = self.eval_expr(stmt.target, env)
        value = self.eval_expr(stmt.value, env)
        if isinstance(target, Instance):
            prop = target.cls.lookup_property(stmt.name)
            if prop is not None:
                self._call_property_setter(target, prop, value,
                                           stmt.line, stmt.col)
                return
            target.attrs[stmt.name] = value
        else:
            raise ZdlRuntimeError(
                f"Cannot set attribute '{stmt.name}' on '{type(target).__name__}'",
                stmt.line, stmt.col,
            )

    def _exec_del(self, target_expr, env):
        if isinstance(target_expr, ast.Ident):
            env.delete(target_expr.name, target_expr.line, target_expr.col)
            return
        if isinstance(target_expr, ast.Index):
            target = self.eval_expr(target_expr.target, env)
            index = self.eval_expr(target_expr.index, env)
            try:
                del target[index]
            except (TypeError, IndexError, KeyError, ValueError) as e:
                raise python_error(e, target_expr.line, target_expr.col)
            return
        if isinstance(target_expr, ast.Attr):
            target = self.eval_expr(target_expr.target, env)
            if isinstance(target, Instance):
                if target_expr.name in target.attrs:
                    del target.attrs[target_expr.name]
                    return
                raise ZdlRuntimeError(
                    f"'{target.cls.name}' has no attribute '{target_expr.name}'",
                    target_expr.line, target_expr.col,
                )
            raise ZdlRuntimeError(
                f"Type '{type(target).__name__}' has no attribute '{target_expr.name}'",
                target_expr.line, target_expr.col,
            )
        raise ZdlRuntimeError(
            f"Cannot delete {type(target_expr).__name__}",
            target_expr.line, target_expr.col,
        )

    def eval_expr(self, expr, env):
        if isinstance(expr, ast.IntLit):
            return expr.value
        if isinstance(expr, ast.FloatLit):
            return expr.value
        if isinstance(expr, ast.StrLit):
            return self._process_escapes(expr.value)
        if isinstance(expr, ast.BoolLit):
            return expr.value
        if isinstance(expr, ast.NoneLit):
            return None
        if isinstance(expr, ast.InterpolatedStr):
            out = []
            for part in expr.parts:
                if isinstance(part, ast.StrLit):
                    out.append(self._process_escapes(part.value))
                else:
                    out.append(self._to_string(self.eval_expr(part, env)))
            return "".join(out)
        if isinstance(expr, ast.FormattedValue):
            value = self.eval_expr(expr.expr, env)
            if not isinstance(value, (int, float)) or isinstance(value, bool):
                value = to_string(value)
            try:
                return format(value, expr.spec)
            except (ValueError, OverflowError) as e:
                raise python_error(e, expr.line, expr.col)
        if isinstance(expr, ast.Ident):
            return env.get(expr.name, expr.line, expr.col, self)
        if isinstance(expr, ast.ListLit):
            return [self.eval_expr(e, env) for e in expr.elements]
        if isinstance(expr, ast.TupleLit):
            return tuple(self.eval_expr(e, env) for e in expr.elements)
        if isinstance(expr, ast.DictLit):
            result = {}
            for key_node, val_node in expr.entries:
                key = self.eval_expr(key_node, env)
                self._check_key(key, key_node)
                result[key] = self.eval_expr(val_node, env)
            return result
        if isinstance(expr, ast.ListComp):
            generators = expr.generators or [(expr.var, expr.iterable)]
            return [self.eval_expr(expr.element, e)
                    for e in self._comp_environments(
                        generators, expr.cond, env, expr.line, expr.col,
                    )]
        if isinstance(expr, ast.DictComp):
            result = {}
            for e in self._comp_environments(
                    expr.generators, expr.cond, env, expr.line, expr.col):
                key = self.eval_expr(expr.key, e)
                self._check_key(key, expr.key)
                result[key] = self.eval_expr(expr.value, e)
            return result
        if isinstance(expr, ast.SuperExpr):
            try:
                current = env.get("<class>")
            except ZdlRuntimeError:
                raise ZdlRuntimeError(
                    "super() outside method", expr.line, expr.col,
                )
            try:
                instance = env.get("self")
                mro = instance.cls.mro
                return Super(instance, mro[mro.index(current) + 1:])
            except (ZdlRuntimeError, AttributeError, ValueError):
                raise ZdlRuntimeError(
                    "super() requires 'self'", expr.line, expr.col,
                )
        if isinstance(expr, ast.Slice):
            start = None if expr.start is None else self.eval_expr(expr.start, env)
            stop = None if expr.stop is None else self.eval_expr(expr.stop, env)
            step = None if expr.step is None else self.eval_expr(expr.step, env)
            return slice(start, stop, step)
        if isinstance(expr, ast.Compare):
            left_val = self.eval_expr(expr.left, env)
            for op, comp in zip(expr.ops, expr.comparators):
                right_val = self.eval_expr(comp, env)
                if not self._apply_binop(op, left_val, right_val,
                                         expr.line, expr.col):
                    return False
                left_val = right_val
            return True
        if isinstance(expr, ast.BinOp):
            return self._eval_binop(expr, env)
        if isinstance(expr, ast.UnaryOp):
            return self._eval_unaryop(expr, env)
        if isinstance(expr, ast.Call):
            callee = self.eval_expr(expr.callee, env)
            args, kwargs = self._eval_args(expr.args, env)
            return self._call_value(callee, args, expr.line, expr.col, kwargs)
        if isinstance(expr, ast.MethodCall):
            target = self.eval_expr(expr.target, env)
            args, kwargs = self._eval_args(expr.args, env)
            return self._invoke_method(target, expr.name, args, expr.line, expr.col, kwargs)
        if isinstance(expr, ast.Index):
            target = self.eval_expr(expr.target, env)
            index = self.eval_expr(expr.index, env)
            try:
                return target[index]
            except (IndexError, KeyError, TypeError, ValueError) as e:
                raise python_error(e, expr.line, expr.col,
                )
        if isinstance(expr, ast.Attr):
            target = self.eval_expr(expr.target, env)
            if isinstance(target, Module):
                if expr.name in target.attrs:
                    return target.attrs[expr.name]
                raise ZdlRuntimeError(
                    f"module '{target.name}' has no attribute '{expr.name}'",
                    expr.line, expr.col,
                )
            if isinstance(target, Class):
                attr = target.lookup_attr(expr.name)
                if attr is not None:
                    return attr[0]
                if target.lookup_property(expr.name) is not None:
                    raise ZdlRuntimeError(
                        f"property '{expr.name}' requires an instance",
                        expr.line, expr.col,
                    )
                method = target.lookup_method(expr.name)
                if method is not None:
                    return self._bind_method(target, expr.name, method)
                raise ZdlRuntimeError(
                    f"'{target.name}' has no attribute '{expr.name}'",
                    expr.line, expr.col,
                )
            if isinstance(target, Instance):
                try:
                    return self._instance_attr(target, expr.name, expr.line, expr.col)
                except AttributeError:
                    pass
                method = target.cls.lookup_method(expr.name)
                if method is not None:
                    return self._bind_method(target, expr.name, method)
                raise ZdlRuntimeError(
                    f"'{target.cls.name}' has no attribute '{expr.name}'",
                    expr.line, expr.col,
                )
            raise ZdlRuntimeError(
                f"Type '{type(target).__name__}' has no attribute '{expr.name}'",
                expr.line, expr.col,
            )
        if isinstance(expr, ast.Ternary):
            cond = self.eval_expr(expr.cond, env)
            return self.eval_expr(expr.then if self._truthy(cond) else expr.else_, env)
        if isinstance(expr, ast.Lambda):
            return Function(None, expr.params,
                            [ast.ReturnStmt(value=expr.body, line=expr.line,
                                            col=expr.col)], env, self, rest=expr.rest,
                            kwrest=expr.kwrest, defaults=expr.defaults)
        raise ZdlRuntimeError(f"Unknown expression: {type(expr).__name__}")

    def _check_key(self, key, node):
        try:
            hash(key)
        except TypeError as e:
            raise python_error(e, node.line, node.col)

    def _comp_environments(self, generators, cond, env, line, col):
        def recurse(idx, cur_env):
            if idx == len(generators):
                if cond is None or self._truthy(self.eval_expr(cond, cur_env)):
                    yield cur_env
                return
            var, iterable_node = generators[idx]
            iterable = self.eval_expr(iterable_node, cur_env)
            iterator = _iterate(iterable, line, col)
            for item in iterator:
                next_env = Environment(parent=cur_env)
                if isinstance(var, list):
                    if not isinstance(item, (list, tuple)) or len(item) != len(var):
                        raise ZdlRuntimeError(
                            f"Cannot unpack {len(var)} values from "
                            f"'{self._to_string(item)}'", line, col, type_name="ValueError")
                    for name, val in zip(var, item):
                        next_env.define(name, val, mutable=True)
                else:
                    next_env.define(var, item, mutable=True)
                yield from recurse(idx + 1, next_env)

        yield from recurse(0, env)

    def _truthy(self, v):
        return bool(v)

    _to_string = staticmethod(to_string)

    def _process_escapes(self, s):
        result = []
        i = 0
        while i < len(s):
            if s[i] == "\\" and i + 1 < len(s):
                nxt = s[i + 1]
                if nxt == "n":
                    result.append("\n")
                elif nxt == "t":
                    result.append("\t")
                elif nxt == "\\":
                    result.append("\\")
                elif nxt == '"':
                    result.append('"')
                elif nxt == "'":
                    result.append("'")
                else:
                    result.append("\\" + nxt)
                i += 2
            else:
                result.append(s[i])
                i += 1
        return "".join(result)

    def _eval_binop(self, expr, env):
        op = expr.op
        if op == "and":
            l = self.eval_expr(expr.left, env)
            if not self._truthy(l):
                return l
            return self.eval_expr(expr.right, env)
        if op == "or":
            l = self.eval_expr(expr.left, env)
            if self._truthy(l):
                return l
            return self.eval_expr(expr.right, env)

        l = self.eval_expr(expr.left, env)
        r = self.eval_expr(expr.right, env)

        if op == "..":
            return Range(l, r, inclusive=False)
        if op == "..=":
            return Range(l, r, inclusive=True)

        return self._apply_binop(op, l, r, expr.line, expr.col)

    def _apply_binop(self, op, l, r, line=None, col=None):
        try:
            if op == "+": return l + r
            if op == "-": return l - r
            if op == "*": return l * r
            if op == "/": return l / r
            if op == "//": return l // r
            if op == "%": return l % r
            if op == "**": return l ** r
            if op == "==": return l == r
            if op == "!=": return l != r
            if op == "<": return l < r
            if op == ">": return l > r
            if op == "<=": return l <= r
            if op == ">=": return l >= r
            if op == "in": return l in r
            if op == "not in": return l not in r
            if op == "&": return l & r
            if op == "|": return l | r
            if op == "^": return l ^ r
            if op == "<<": return l << r
            if op == ">>": return l >> r
            if op == "is": return _same(l, r)
            if op == "is not": return not _same(l, r)
        except (TypeError, ZeroDivisionError, ValueError, OverflowError,
                RecursionError) as e:
            hint = None
            if isinstance(e, TypeError) and op == "+":
                hint = (f"cannot add {type(l).__name__} and {type(r).__name__}; "
                        f"try converting with str(), int() or float()")
            elif isinstance(e, ZeroDivisionError):
                hint = "division by zero is not allowed"
            raise python_error(e, line, col, hint=hint,
            )
        raise ZdlRuntimeError(f"Unknown operator: {op}", line, col)

    def _eval_unaryop(self, expr, env):
        v = self.eval_expr(expr.operand, env)
        try:
            if expr.op == "-":
                return -v
            if expr.op == "+":
                return +v
            if expr.op == "~":
                return ~v
        except TypeError as e:
            raise python_error(e, expr.line, expr.col)
        if expr.op == "not":
            return not self._truthy(v)
        raise ZdlRuntimeError(f"Unknown unary operator: {expr.op}")

    def _eval_args(self, nodes, env):
        """(sıralı argümanlar, isimli argümanlar | None)"""
        args, kwargs = [], None
        for node in nodes:
            if isinstance(node, ast.Spread):
                value = self.eval_expr(node.value, env)
                try:
                    args.extend(value)
                except TypeError:
                    raise ZdlRuntimeError(f"'{to_string(value)}' is not iterable",
                                          node.line, node.col, type_name="TypeError")
            elif isinstance(node, (ast.NamedArg, ast.SpreadNamed)):
                value = self.eval_expr(node.value, env)
                if isinstance(node, ast.NamedArg):
                    value = {node.name: value}
                elif not isinstance(value, dict) or not all(isinstance(k, str) for k in value):
                    raise ZdlRuntimeError("** needs a dict with string keys",
                                          node.line, node.col, type_name="TypeError")
                kwargs = kwargs or {}
                for name in value:
                    if name in kwargs:
                        raise ZdlRuntimeError(f"named argument '{name}' given twice",
                                              node.line, node.col)
                kwargs.update(value)
            else:
                args.append(self.eval_expr(node, env))
        return args, kwargs

    def _call_value(self, callee, args, line, col, kwargs=None):
        if isinstance(callee, Class):
            instance = Instance(callee)
            init = callee.lookup_method("__init__")
            if init is not None:
                self._call_function(init, [instance] + args, line, col, None, kwargs)
            elif args or kwargs:
                raise ZdlRuntimeError(
                    f"{callee.name}() takes 0 arguments, got {len(args) + len(kwargs or ())}",
                    line, col,
                )
            return instance
        if isinstance(callee, Instance):
            method = callee.cls.lookup_method("__call__")
            if method is not None:
                return self._call_function(method, [callee] + args, line, col, None, kwargs)
        return self._call_function(callee, args, line, col, None, kwargs)
