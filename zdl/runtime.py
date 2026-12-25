"""Derlenmiş ZDL programlarının kullandığı nesneler, yerleşik işlevler ve hata çevirisi.

ZDL fonksiyonları Python fonksiyonu, ZDL sınıfları Python sınıfıdır; hız buradan gelir."""

import re
from types import BuiltinFunctionType, FunctionType, MethodType

from .errors import ZdlError, ZdlRuntimeError, ZdlThrowable, python_error


def plain_name(name):
    """Derleyicinin verdiği `ad#12` isminden ZDL adını döner."""
    return name.split("#")[0]


# ---------- nesneler ----------

class Range:
    def __init__(self, start, stop, inclusive=False, step=1):
        if step == 0:
            raise ZdlRuntimeError("range() step must not be zero", type_name="ValueError")
        self.start = start
        self.stop = stop
        self.inclusive = inclusive
        self.step = step

    def _py_range(self):
        stop = self.stop
        if self.inclusive:
            stop += -1 if self.step < 0 else 1
        try:
            return range(self.start, stop, self.step)
        except (TypeError, ValueError) as e:
            raise ZdlRuntimeError(f"Invalid range: {e}", type_name="TypeError")

    def __iter__(self):
        return iter(self._py_range())

    def __len__(self):
        return len(self._py_range())

    def __getitem__(self, idx):
        result = self._py_range()[idx]
        return list(result) if isinstance(result, range) else result

    def __repr__(self):
        op = "..=" if self.inclusive else ".."
        return f"{self.start}{op}{self.stop}"


class Module:
    __slots__ = ("_name", "__dict__")

    def __init__(self, name, attrs=()):
        object.__setattr__(self, "_name", name)
        self.__dict__.update(attrs)

    def __getattr__(self, name):  # yalnızca bulunamayan isimlerde çağrılır
        raise ZdlRuntimeError(f"module '{self._name}' has no attribute '{name}'")

    def __setattr__(self, name, value):
        raise ZdlRuntimeError(f"Cannot set attribute '{name}' on 'module'")

    def __repr__(self):
        return f"<module {self._name}>"


class BuiltinFunction:
    def __init__(self, name, fn, named=()):
        self.name = name
        self.fn = fn
        self.named = named  # kabul edilen isimli argümanlar

    def __call__(self, *args, **kwargs):
        for name in kwargs:
            if name not in self.named:
                raise ZdlRuntimeError(
                    f"{self.name}() got an unexpected named argument '{name}'")
        return self.fn(*args, **kwargs)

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


class ZdlObject:
    """Bütün ZDL sınıflarının tabanı. Özel metaclass yok: CPython'da nesne üretimini yavaşlatır."""

    def __repr__(self):
        return f"<{type(self).__name__} object>"

    def __iter__(self):
        raise TypeError(f"'{type(self).__name__}' object is not iterable")


def is_class(v):
    return isinstance(v, type) and issubclass(v, ZdlObject)


def _error_init(self, *args):
    if len(args) > 1:
        raise ZdlRuntimeError(
            f"{type(self).__name__}() takes at most 1 argument, got {len(args)}")
    self.message = to_string(args[0]) if args else ""


def _error_classes():
    classes = {"Error": type("Error", (ZdlObject,), {"__init__": _error_init})}
    for name in ("ValueError", "TypeError", "RuntimeError", "KeyError", "IndexError",
                 "ZeroDivisionError", "OverflowError", "RangeError", "AssertionError",
                 "OSError", "EOFError"):
        classes[name] = type(name, (classes["Error"],), {})
    classes["FileNotFoundError"] = type("FileNotFoundError", (classes["OSError"],), {})
    return classes


# Tek kopya: bir modülün fırlattığı ValueError, başka dosyada da aynı sınıftır
ERROR_CLASSES = _error_classes()
ERROR = ERROR_CLASSES["Error"]
BUILTIN_ERRORS = frozenset(ERROR_CLASSES.values())


class Box:
    """Döngüde yakalanan ve sonradan değişen değişkenin her adımdaki ayrı hücresi."""


# ---------- metin gösterimi ve türler ----------

def to_string(v):
    """`print` ve `str()` çıktısı."""
    kind = type(v)
    if kind is str:
        return v
    if kind is int or kind is float:
        return str(v)
    if isinstance(v, ZdlObject):
        if kind.__str__ is not object.__str__:
            result = kind.__str__(v)
            if isinstance(result, str):
                return result
        if isinstance(v, ERROR):
            message = to_string(getattr(v, "message", ""))
            return f"{kind.__name__}: {message}" if message else kind.__name__
        return ZdlObject.__repr__(v)
    return literal(v, ())


def literal(v, parents=()):
    """Değerin ZDL yazımı: listenin içinde de `true`, `none`."""
    if v is None:
        return "none"
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, str):
        return repr(v)
    if is_class(v):
        return f"<{'error class' if v in BUILTIN_ERRORS else 'class'} {v.__name__}>"
    if isinstance(v, FunctionType):
        return f"<fn {plain_name(v.__name__)}()>"
    if isinstance(v, MethodType):
        kind = "classmethod" if isinstance(v.__self__, type) else "method"
        return f"<{kind} {plain_name(v.__name__)}>"
    if not isinstance(v, (list, tuple, dict, set)):
        return repr(v)
    if id(v) in parents:
        return "..."  # kendini içeren liste
    parents += (id(v),)
    if isinstance(v, dict):
        return "{" + ", ".join(f"{literal(k, parents)}: {literal(x, parents)}"
                               for k, x in v.items()) + "}"
    if isinstance(v, set):
        if not v:
            return "set()"
        try:
            v = sorted(v)  # çıktı her çalıştırmada aynı olsun
        except TypeError:
            pass
        return "{" + ", ".join(literal(x, parents) for x in v) + "}"
    text = ", ".join(literal(x, parents) for x in v)
    if isinstance(v, list):
        return f"[{text}]"
    return f"({text},)" if len(v) == 1 else f"({text})"


_FUNCTIONS = (FunctionType, MethodType, BuiltinFunction, BuiltinFunctionType)
_TYPE_NAMES = (
    ("none", type(None)), ("bool", bool), ("int", int), ("float", float), ("str", str),
    ("list", list), ("tuple", tuple), ("dict", dict), ("set", set), ("range", Range),
    ("class", (type, BuiltinType)), ("function", _FUNCTIONS),
)
_ZDL_NAMES = {"NoneType": "none", "builtin_function_or_method": "function",
              "ZdlFile": "file", "TextBuffer": "file", "BuiltinFunction": "function", "BuiltinType": "class",
              "type": "class", "Module": "module", "Range": "range"}


def type_name(v):
    name = type(v).__name__
    return next((zdl for zdl, cls in _TYPE_NAMES if isinstance(v, cls)),
                _ZDL_NAMES.get(name, name))


def is_type(value, expected):
    """`isinstance(value, expected)`"""
    if is_class(expected):
        return isinstance(value, expected)
    if isinstance(expected, BuiltinType):
        return type_name(value) == expected.name
    if isinstance(expected, (list, tuple)):
        return any(is_type(value, t) for t in expected)
    raise ZdlRuntimeError("isinstance() needs a type or class", type_name="TypeError")


def same(a, b):
    """`is`: aynı nesne. Sayı ve metinde Python'un önbelleğine bağlı kalmamak için değer."""
    if isinstance(a, (int, float, str, BuiltinType)):
        return type(a) is type(b) and a == b
    return a is b


# ---------- yerleşik türlerin metotları ----------

def _methods(cls, custom=None, **counts):
    """{ad: (fonksiyon, en az, en çok argüman)}; `custom` Python'dan farklı davrananlar."""
    custom = custom or {}
    table = {}
    for name, count in counts.items():
        low, high = count if isinstance(count, tuple) else (count, count)
        table[name] = (custom.get(name) or getattr(cls, name), low, high)
    return table


_CUSTOM = {
    str: {"join": lambda s, items: s.join(map(to_string, items)),
          "contains": lambda s, part: part in s},
    dict: {"keys": list, "values": lambda d: list(d.values()),
           "items": lambda d: [[k, v] for k, v in d.items()]},
}
_METHODS = (
    (list, _methods(list, append=1, extend=1, insert=2, pop=(0, 1), remove=1, index=(1, 3),
                    count=1, clear=0, copy=0, reverse=0, sort=0)),
    (str, _methods(
        str, _CUSTOM[str],
        upper=0, lower=0, title=0, capitalize=0, strip=(0, 1), lstrip=(0, 1), rstrip=(0, 1),
        split=(0, 2), splitlines=0, join=1, replace=(2, 3), startswith=1, endswith=1,
        find=(1, 3), contains=1, format=(0, 1000), count=(1, 3), isdigit=0, isalpha=0)),
    (dict, _methods(
        dict, _CUSTOM[dict],
        keys=0, values=0, items=0, get=(1, 2), pop=(1, 2), setdefault=(1, 2), update=1,
        clear=0, copy=0)),
    (set, _methods(set, add=1, remove=1, discard=1, union=1, intersection=1, difference=1,
                   issubset=1, clear=0, copy=0)),
    (tuple, _methods(tuple, count=1, index=(1, 3))),
)


def _native_methods():
    """Python'da da aynı davrandığı için doğrudan çağrılabilen metotlar: {ad: argüman sayıları}"""
    custom = {name for names in _CUSTOM.values() for name in names}
    native = {}
    for _, table in _METHODS:
        for name, (_, low, high) in table.items():
            if name not in custom:
                native.setdefault(name, set()).update(range(low, high + 1))
    return native


NATIVE_METHODS = _native_methods()
# Yerleşik Python türlerinin ZDL'ye sızmaması gereken isimleri ve ZDL'ye özgü metotlar;
# bunlara call_method / get_attr bakar
PYTHON_NAMES = frozenset(
    name for cls in (str, list, dict, set, tuple, int, float, FunctionType, type)
    for name in dir(cls)) | {name for names in _CUSTOM.values() for name in names}


def _no_method(target, name):
    if isinstance(target, Module):
        return ZdlRuntimeError(f"module '{target._name}' has no method '{name}'")
    if _is_open(target):
        cls = target if isinstance(target, type) else type(target)
        return ZdlRuntimeError(f"'{cls.__name__}' has no method '{name}'")
    if not any(isinstance(target, cls) for cls, _ in _METHODS):
        return ZdlRuntimeError(f"Type '{type_name(target)}' has no methods")
    return ZdlRuntimeError(f"'{type_name(target)}' has no method '{name}'")


def _is_open(target):
    """Nitelikleri doğrudan Python nitelikleri olan ZDL değerleri."""
    return isinstance(target, (ZdlObject, Module)) or is_class(target)


def call_method(target, name, *args, **kwargs):
    """Yavaş yol: adı bir Python yerleşik türünde de geçen metotlar."""
    if _is_open(target):
        if isinstance(target, Module) and name not in target.__dict__ or name in dir(object):
            if not (isinstance(target, ZdlObject) and hasattr(type(target), name)):
                raise _no_method(target, name)
        method = getattr(target, name, None)
        if method is None:
            raise _no_method(target, name)
        return method(*args, **kwargs)
    table = next((t for cls, t in _METHODS if isinstance(target, cls)), None)
    if table is None or name not in table:
        raise _no_method(target, name)
    fn, low, high = table[name]
    label = f"{type_name(target)}.{name}()"
    if name == "sort":
        if args:
            raise ZdlRuntimeError("list.sort() takes no positional arguments")
        low = high = 0
    allowed = ("key", "reverse") if name == "sort" else ()
    for key in kwargs:
        if key not in allowed:
            raise ZdlRuntimeError(f"{label} got an unexpected named argument '{key}'")
    if not low <= len(args) <= high:
        limit = low if low == high else f"{low} to {high}"
        raise ZdlRuntimeError(f"{label} takes {limit} arguments, got {len(args)}")
    return fn(target, *args, **kwargs)


def get_attr(target, name):
    """Yavaş yol: adı bir Python yerleşik türünde de geçen nitelikler."""
    if isinstance(target, Module):
        if name in target.__dict__:
            return target.__dict__[name]
        return Module.__getattr__(target, name)
    if isinstance(target, ZdlObject):
        if name in target.__dict__:
            return target.__dict__[name]
        cls = type(target)
    elif is_class(target):
        cls = target
    else:
        raise ZdlRuntimeError(f"Type '{type_name(target)}' has no attribute '{name}'")
    if any(name in c.__dict__ for c in cls.__mro__ if c not in (object, ZdlObject)):
        return getattr(target, name)
    raise ZdlRuntimeError(f"'{cls.__name__}' has no attribute '{name}'")


def set_attr(target, name, value):
    """Sınıf veya fonksiyon olabilecek hedefe atama; yalnızca nesnelere izin verir."""
    if not isinstance(target, ZdlObject):
        raise ZdlRuntimeError(f"Cannot set attribute '{name}' on '{type_name(target)}'")
    setattr(target, name, value)


# ---------- sınıf kurma ----------

def _unhashable(self):
    raise TypeError(f"'{type(self).__name__}' defines __eq__ but not __hash__")


def _ignore_result(init):
    def __init__(self, *args, **kwargs):
        init(self, *args, **kwargs)
    return __init__


def make_class(name, bases, base_names, members):
    for base, base_name in zip(bases, base_names):
        if not is_class(base):
            raise ZdlRuntimeError(f"Cannot inherit from non-class '{base_name}'")
    if "__eq__" in members and "__hash__" not in members:
        members["__hash__"] = _unhashable
    if "__iter__" in members:  # ZDL'de liste de döndürebilir
        items = members["__iter__"]
        members["__iter__"] = lambda self: iter(items(self))
    if "__bool__" in members:
        truth = members["__bool__"]
        members["__bool__"] = lambda self: bool(truth(self))
    if "__init__" in members:
        init = members["__init__"]
        if not isinstance(init, FunctionType) or not init.__name__.startswith("__init__#"):
            members["__init__"] = _ignore_result(init)
    members["__module__"] = "builtins"  # Python hata metinlerinde modül adı görünmesin
    try:
        return type(name, tuple(bases) or (ZdlObject,), members)
    except TypeError as e:
        if re.search("MRO|resolution order|duplicate base|cycle among base", str(e)):
            raise ZdlRuntimeError("Cannot create a consistent method resolution order "
                                  f"for class '{name}'") from None
        raise


def class_attr(value):
    """Sınıf alanındaki fonksiyon metot değildir: `a.f(1)` ilk argüman olarak `a` almaz."""
    return staticmethod(value) if isinstance(value, FunctionType) else value


def class_method(name, fn, wrap):
    if not isinstance(fn, FunctionType):
        raise ZdlRuntimeError(f"decorator of method '{name}' must return a function")
    return wrap(fn) if wrap else fn


def make_property(name, getter, setter):
    def no_getter(self):
        raise ZdlRuntimeError(f"property '{name}' has no getter")

    def no_setter(self, value):
        raise ZdlRuntimeError(f"property '{name}' has no setter")

    return property(getter or no_getter, setter or no_setter)


# ---------- derlenmiş kodun yardımcıları ----------

def fail(message, hint=None):
    raise ZdlRuntimeError(message, hint=hint)


def check_free(name, load):
    try:
        load()
    except (NameError, AttributeError):
        return
    raise ZdlRuntimeError(f"'{name}' is already defined")


def set_box(box, value):
    box.v = value
    return True


def unpack(value, count):
    if not isinstance(value, (list, tuple)) or count is not None and len(value) != count:
        raise ZdlRuntimeError(f"Cannot unpack {'' if count is None else f'{count} values from '}"
                              f"'{to_string(value)}'", type_name="ValueError")
    return value


def bad_unpack(value):
    raise ZdlRuntimeError(f"Cannot unpack '{to_string(value)}'", type_name="ValueError")


def first_bound(inner, outer):
    """İç kapsamdaki isim henüz tanımlanmadıysa dıştakini kullanır."""
    try:
        return inner()
    except (NameError, AttributeError):
        return outer()


def format_value(value, spec):
    own = isinstance(value, ZdlObject) and type(value).__format__ is not object.__format__
    if not own and (not isinstance(value, (int, float)) or isinstance(value, bool)):
        value = to_string(value)
    return format(value, spec)


def throw(value):
    if not isinstance(value, ERROR):
        raise ZdlRuntimeError(f"throw expects an error value, got {type_name(value)}")
    if type(value).__str__ is not object.__str__:
        message = to_string(value)
    else:
        message = to_string(getattr(value, "message", ""))
    return ZdlThrowable(type(value).__name__, message, value=value)


def assertion(message):
    return throw(ERROR_CLASSES["AssertionError"](message))


def matches(error, expected=None):
    """`catch expected:` bu hatayı yakalar mı? Programlama hatasında tür yoktur; yakalanmaz."""
    if isinstance(error, ZdlThrowable):
        cls = type(error.value)
    else:
        cls = ERROR_CLASSES.get(getattr(error, "type_name", None))
    if cls is None:
        return False
    if expected is None:
        return True
    if not is_class(expected):
        raise ZdlRuntimeError(f"'{to_string(expected)}' is not an error class")
    return issubclass(cls, expected)


def caught_value(error):
    """`as e`: yerleşik hatada mesaj metni, kullanıcının hata sınıfında nesne."""
    value = getattr(error, "value", None)
    return error.message if value is None or type(value) in BUILTIN_ERRORS else value


def enter(context):
    if isinstance(context, ZdlObject) and not hasattr(type(context), "__exit__"):
        raise ZdlRuntimeError(f"'{type(context).__name__}' has no method '__exit__'")
    method = getattr(context, "__enter__", None)
    if method is None:
        raise _no_method(context, "__enter__")
    return method()


def leave(context, error):
    if error is None:
        context.__exit__(None, None)
    else:
        context.__exit__(getattr(error, "type_name", None) or "RuntimeError",
                         getattr(error, "message", str(error)))


# ---------- yerleşik işlevler ----------

def _takes(name, count, low, high):
    if not low <= count <= high:
        limit = low if high == low else (
            f"at least {low}" if high == _MANY else f"{low} to {high}")
        raise ZdlRuntimeError(f"{name}() takes {limit} argument{'s' if limit != 1 else ''}")


def _counted(name, fn, low, high):
    def call(*args, **kwargs):
        _takes(name, len(args), low, high)
        return fn(*args, **kwargs)
    return call


def is_callable(v):
    return callable(v)


def _function_first(name, a, b):
    fn, items = (a, b) if callable(a) else (b, a)
    if not callable(fn):
        raise ZdlRuntimeError(f"{name}() needs a function")
    try:
        return fn, iter(items)
    except TypeError:
        raise ZdlRuntimeError(f"{name}() needs an iterable", type_name="TypeError")


def _map(a, b):
    return list(map(*_function_first("map", a, b)))


def _filter(a, b):
    return list(filter(*_function_first("filter", a, b)))


def _reduce(a, b, *init):
    fn, items = _function_first("reduce", a, b)
    if init:
        result = init[0]
    else:
        result = next(items, Box)
        if result is Box:
            raise ZdlRuntimeError("reduce() of empty list without initial value",
                                  type_name="ValueError")
    for item in items:
        result = fn(result, item)
    return result


def _print(*args, sep=" ", end="\n"):
    print(*map(to_string, args), sep=to_string(sep), end=to_string(end))


def _input(*prompt):
    return input(*map(to_string, prompt))


def _type(value):
    if isinstance(value, ZdlObject):
        return type(value)
    name = type_name(value)
    known = BUILTINS.get(name)
    return known if isinstance(known, BuiltinType) else BuiltinType(name, _no_constructor)


def _no_constructor(*args):
    raise ZdlRuntimeError("this type cannot be created by calling it")


def _range(start, *rest):
    return Range(start, rest[0], False, *rest[1:]) if rest else Range(0, start)


def _enumerate(items):
    return [[i, v] for i, v in enumerate(items)]


def _zip(*lists):
    return [list(t) for t in zip(*lists)]


# {ad: (fonksiyon, en az, en çok argüman, isimli argümanlar)}. Argüman sayısı derlerken
# biliniyorsa fonksiyon doğrudan çağrılır.
_MANY = 10 ** 6
DIRECT = {
    "print": (_print, 0, _MANY, ("sep", "end")), "input": (_input, 0, 1, ()),
    "len": (len, 1, 1, ()), "type": (_type, 1, 1, ()), "isinstance": (is_type, 2, 2, ()),
    "map": (_map, 2, 2, ()), "filter": (_filter, 2, 2, ()), "reduce": (_reduce, 2, 3, ()),
    "range": (_range, 1, 3, ()), "sum": (sum, 1, 1, ()),
    "sorted": (sorted, 1, 1, ("key", "reverse")),
    "reversed": (lambda items: list(items)[::-1], 1, 1, ()),
    "enumerate": (_enumerate, 1, 1, ()), "zip": (_zip, 2, _MANY, ()),
    "any": (any, 1, 1, ()), "all": (all, 1, 1, ()),
    "ord": (ord, 1, 1, ()), "chr": (chr, 1, 1, ()), "abs": (abs, 1, 1, ()),
    "round": (round, 1, 2, ()), "min": (min, 1, _MANY, ("key",)), "max": (max, 1, _MANY, ("key",)),
    "str": (to_string, 1, 1, ()), "int": (int, 1, 2, ()), "float": (float, 1, 1, ()),
    "bool": (bool, 1, 1, ()), "list": (list, 0, 1, ()), "tuple": (tuple, 0, 1, ()),
    "dict": (dict, 0, 1, ()), "set": (set, 0, 1, ()),
}
_TYPES = ("str", "int", "float", "bool", "list", "tuple", "dict", "set")


def _core_builtins():
    names = {name: (BuiltinType if name in _TYPES else BuiltinFunction)(
                 name, _counted(name, fn, low, high), named)
             for name, (fn, low, high, named) in DIRECT.items()}
    names.update(ERROR_CLASSES)
    return names


BUILTINS = _core_builtins()


# ---------- hatalar ----------

class Unit:
    """Bir kaynak dosyanın derlenmiş hali. Python satır numarası, `positions` içindeki
    (satır, sütun, tür) kaydının sırasıdır; böylece her Python sürümünde sütun da bilinir."""

    _count = 0

    def __init__(self, filename, source):
        Unit._count += 1
        self.key = f"<zdl:{Unit._count}>"
        self.filename = filename
        self.source = source
        self.positions = [(None, None, "")]
        self.functions = {}  # {kimlik: (parametre sayısı, varsayılan var mı, *args var mı)}
        self.names = lambda: ()  # yakın isim önerisi için görünen isimler
        UNITS[self.key] = self


UNITS = {}
_ARGUMENTS = re.compile(
    r"(?P<name>[^\s()]+)\(\) (?:"
    r"takes (?:from \d+ to )?(?P<max>\d+) positional arguments? but (?P<given>\d+) w(?:as|ere) given"
    r"|missing (?P<missing>\d+) required positional arguments?: '(?P<first>[^']+)'.*"
    r"|got an unexpected keyword argument '(?P<unexpected>.*)'"
    r"|got multiple values for argument '(?P<twice>.*)'"
    r"|got multiple values for keyword argument '(?P<repeated>.*)'"
    r"|(?P<other>takes .*arguments?.*))$")
_NO_ATTRIBUTE = re.compile(r"(?:'(?P<obj>[^']+)' object|type object '(?P<cls>[^']+)')"
                           r" has no attribute '(?P<name>[^']+)'")
_OPERANDS = re.compile(r"for \+: '([^']+)' and '([^']+)'"
                       r"|can only concatenate (\w+) \(not \"([^\"]+)\"\)")
_NOT_ITERABLE = re.compile(r"'?([\w.]+)'? object is not iterable|must be an iterable, not (\w+)")


def _zdl_type(python_name):
    return _ZDL_NAMES.get(python_name, python_name)


def suggest(name, candidates):
    """En fazla iki harf farklı, en yakın isim."""
    def distance(a, b):
        prev = list(range(len(b) + 1))
        for i, ca in enumerate(a, 1):
            curr = [i]
            for j, cb in enumerate(b, 1):
                curr.append(min(prev[j] + 1, curr[j - 1] + 1, prev[j - 1] + (ca != cb)))
            prev = curr
        return prev[-1]

    best, best_distance = None, 3
    for candidate in candidates:
        if abs(len(candidate) - len(name)) < best_distance:
            d = distance(name, candidate)
            if d < best_distance:
                best, best_distance = candidate, d
    return best


def undefined(name, candidates):
    from .libs import LIBRARIES
    if name in LIBRARIES:
        return f"'{name}' is not defined", f"add 'import {name}'"
    near = suggest(name, candidates)
    return f"'{name}' is not defined", f"did you mean '{near}'?" if near else None


def _argument_error(m, unit, kind):
    name = m["name"].rsplit(".", 1)[-1]
    label = f"{plain_name(name)}()"
    if m["given"]:
        most = "at most " if " from " in m.string else ""
        return f"{label} takes {most}{m['max']} arguments, got {m['given']}"
    if m["missing"]:
        info = unit.functions.get(name.partition("#")[2]) if unit else None
        if info and not info[1] and kind != "named call":
            least = "at least " if info[2] else ""
            return f"{label} takes {least}{info[0]} arguments, got {info[0] - int(m['missing'])}"
        return f"{label} is missing argument '{plain_name(m['first'])}'"
    if m["unexpected"]:
        return f"{label} got an unexpected named argument '{m['unexpected']}'"
    if m["twice"]:
        return f"{label} got '{m['twice']}' twice"
    if m["repeated"]:
        return f"named argument '{m['repeated']}' given twice"
    return f"{label} {m['other'].replace('takes no arguments', 'takes 0 arguments')}"


def _translate(e, unit, kind, direct):
    """Python istisnasını konumsuz ZdlRuntimeError'a çevirir."""
    text = str(e)
    if isinstance(e, RecursionError):
        return ZdlRuntimeError("maximum recursion depth exceeded")
    if isinstance(e, NameError):
        name = plain_name(getattr(e, "name", None) or re.search(r"'([^']+)'", text).group(1))
        message, hint = undefined(name, unit.names() if unit else ())
        return ZdlRuntimeError(message, hint=hint)
    if isinstance(e, AttributeError) and direct:
        m = _NO_ATTRIBUTE.search(text)
        if m:
            name, owner = m["name"], m["obj"] or m["cls"]
            if owner == "Box":
                return ZdlRuntimeError(f"'{plain_name(kind)}' is not defined")
            if owner == "super":
                return ZdlRuntimeError(f"super() has no method '{name}'")
            known = _zdl_type(owner)
            if kind == "set":
                return ZdlRuntimeError(f"Cannot set attribute '{name}' on '{known}'")
            what = "method" if kind == "method" else "attribute"
            if known != owner or owner in ("int", "float", "bool", "function"):
                return ZdlRuntimeError(f"Type '{known}' has no {what}"
                                       + ("s" if what == "method" else f" '{name}'"))
            return ZdlRuntimeError(f"'{owner}' has no {what} '{name}'")
    if isinstance(e, AttributeError) and not direct:  # kütüphaneye yanlış türde değer verilmiş
        m = _NO_ATTRIBUTE.search(text)
        if m:
            return python_error(TypeError(f"unexpected {_zdl_type(m['obj'] or m['cls'])} value"))
    if isinstance(e, TypeError):
        m = _ARGUMENTS.match(text)
        if m:
            return ZdlRuntimeError(_argument_error(m, unit, kind))
        if text.endswith("object is not callable"):
            return ZdlRuntimeError(f"'{_zdl_type(text.split(chr(39))[1])}' is not callable")
        if "must be a mapping" in text or "keywords must be strings" in text:
            return ZdlRuntimeError("** needs a dict with string keys", type_name="TypeError")
        if "cannot unpack non-iterable" in text:
            return ZdlRuntimeError(f"Cannot unpack '{_zdl_type(text.split()[-2])}'",
                                   type_name="ValueError")
        m = _NOT_ITERABLE.search(text)
        if m:
            return ZdlRuntimeError(f"'{_zdl_type(m[1] or m[2])}' is not iterable",
                                   type_name="TypeError")
        m = _OPERANDS.search(text) if kind == "+" else None
        if m:
            # Metin Python sürümünden bağımsız olsun
            left, right = map(_zdl_type, (m[1], m[2]) if m[1] else (m[3], m[4]))
            return python_error(
                TypeError(f"unsupported operand type(s) for +: '{left}' and '{right}'"),
                hint=f"cannot add {left} and {right}; "
                     "try converting with str(), int() or float()")
    if isinstance(e, ValueError) and "values to unpack" in text:
        return ZdlRuntimeError(f"Cannot unpack: {text}", type_name="ValueError")
    if isinstance(e, ZeroDivisionError):
        return python_error(ZeroDivisionError("division by zero"),
                            hint="division by zero is not allowed")
    return python_error(e)


def convert(e):
    """Herhangi bir istisnayı konumu bilinen ZdlError'a çevirir."""
    if isinstance(e, ZdlError) and e.filename is not None:
        return e
    unit, line, direct = None, 0, False
    tb = e.__traceback__
    while tb is not None:  # en içteki ZDL satırı
        found = UNITS.get(tb.tb_frame.f_code.co_filename)
        direct = found is not None
        if direct:
            unit, line = found, tb.tb_lineno
        tb = tb.tb_next
    line, col, kind = unit.positions[line] if unit else (None, None, "")
    error = e
    if not isinstance(e, ZdlError):
        error = getattr(e, "zdl_error", None)
        if error is not None:
            return error
        error = _translate(e, unit, kind, direct)
        try:
            e.zdl_error = error
        except AttributeError:
            pass
    if unit is not None:
        if error.line is None and line:
            if isinstance(error, ZdlRuntimeError):
                error.locate(line, col)
            else:
                error.line, error.col = line, col
        error.attach(unit.filename, unit.source)
    return error


# Derlenmiş kodun gördüğü yardımcılar; `$` ile başlayan isim ZDL'de yazılamaz
HELPERS = {f"${fn.__name__}": fn for fn in (
    Range, Box, to_string, is_type, same, call_method, get_attr, set_attr, make_class, class_attr,
    class_method, make_property, fail, check_free, set_box, unpack, bad_unpack, first_bound, format_value,
    throw, assertion, matches, caught_value, enter, leave, convert, list, tuple, range, zip,
    enumerate, isinstance, len, super, staticmethod, classmethod, int, float, str, dict)}
for _error in (Exception, NameError, AttributeError):
    HELPERS[f"${_error.__name__}"] = _error
HELPERS["$MISSING"] = MISSING = object()
HELPERS["__builtins__"] = {}  # tanımsız isim Python'un yerleşiklerine düşmesin
for _name, _entry in DIRECT.items():
    HELPERS[f"$b_{_name}"] = _entry[0]
