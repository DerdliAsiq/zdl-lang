"""ZDL AST -> Python AST derleyicisi.

- Her ZDL değişkeni `ad#sayı` adlı tek bir Python değişkenidir; blok kapsamı, gölgeleme ve
  değişmezlik derlerken çözülür. `$` ile başlayan isimler `runtime.HELPERS` içindedir.
- Döngüde her adım yeni kapsam açar. Döngü değişkenini yakalayan fonksiyon, değeri alan bir
  üretici (factory) içinde kurulur; değişken sonradan değişiyorsa `Box` kullanılır.
- Python satır numarası konum tablosunun sırasıdır (bkz. `runtime.Unit`)."""

import ast as py
import warnings

from . import ast_nodes as ast
from .errors import ZdlSyntaxError
from .runtime import (
    DIRECT, NATIVE_METHODS, PYTHON_NAMES, BuiltinFunction, Module, undefined,
)

_OPERATORS = {
    "+": py.Add, "-": py.Sub, "*": py.Mult, "/": py.Div, "//": py.FloorDiv, "%": py.Mod,
    "**": py.Pow, "&": py.BitAnd, "|": py.BitOr, "^": py.BitXor, "<<": py.LShift,
    ">>": py.RShift,
}
_COMPARISONS = {
    "==": py.Eq, "!=": py.NotEq, "<": py.Lt, ">": py.Gt, "<=": py.LtE, ">=": py.GtE,
    "in": py.In, "not in": py.NotIn,
}
_UNARY = {"-": py.USub, "+": py.UAdd, "~": py.Invert, "not": py.Not}
_LITERALS = (ast.IntLit, ast.FloatLit, ast.StrLit, ast.BoolLit, ast.NoneLit)
_ESCAPES = {"n": "\n", "t": "\t", "\\": "\\", '"': '"', "'": "'"}
_CLASS = "<class>"  # super() için sınıfı tutan gizli değişken
_LOAD, _STORE, _DEL = py.Load(), py.Store(), py.Del()


class Var:
    def __init__(self, name, pyname, scope, mutable):
        self.name = name
        self.pyname = pyname
        self.scope = scope
        self.mutable = mutable
        self.declared = False  # tanımı metinde geçildi mi?
        self.deleted = False
        self.boxed = False
        self.const = None  # derlerken bilinen yerleşik modül veya fonksiyon


class Scope:
    def __init__(self, parent, func, loop=False):
        self.parent = parent
        self.func = func
        self.loop = loop or (parent is not None and parent.func is func and parent.loop)
        self.vars = {}


class Func:
    """Python fonksiyonu düzeyi; None üst düzeydir."""

    def __init__(self):
        self.outer = {}  # {pyname: Var}: dıştan alınıp burada değiştirilenler


def _children(node):
    if isinstance(node, (list, tuple)):
        yield from node
    elif isinstance(node, dict):
        yield from node.values()
    elif isinstance(node, ast.Node):
        for name in node.fields:
            yield getattr(node, name)


def _mentioned(node, inside=False):
    """Alt ağaçtaki fonksiyon ve lambda gövdelerinin andığı isimler."""
    names, pending = set(), [(node, inside)]
    while pending:
        node, inside = pending.pop()
        if isinstance(node, (ast.FnDef, ast.Lambda, ast.PropertyDef)):
            inside = True
        elif inside:
            if isinstance(node, (ast.Ident, ast.AssignStmt, ast.AugAssignStmt,
                                 ast.BindPattern, ast.ClassPattern)):
                names.add(node.name)
            elif isinstance(node, ast.CatchClause):
                names.add(node.type)
            elif isinstance(node, ast.ClassDef):
                names.update(node.bases)
            elif isinstance(node, ast.SuperExpr):
                names.update((_CLASS, "self"))
        pending.extend((child, inside) for child in _children(node)
                       if isinstance(child, (ast.Node, list, tuple, dict)))
    return names


def _find(node, kinds):
    pending, found = [node], []
    while pending:
        node = pending.pop()
        if isinstance(node, kinds):
            found.append(node)
        pending.extend(c for c in _children(node) if isinstance(c, (ast.Node, list, tuple, dict)))
    return found


def _changed(stmts):
    """Bloğun içinde (iç fonksiyonlar dahil) yeniden atanan veya silinen isimler."""
    names = set()
    for node in _find(stmts, (ast.AssignStmt, ast.AugAssignStmt, ast.MultiAssignStmt, ast.DelStmt)):
        if isinstance(node, ast.MultiAssignStmt):
            if node.kind == "assign":
                names.update(name for t in node.targets for name in _pattern_names(t))
        elif isinstance(node, ast.DelStmt):
            names.update(t.name for t in node.targets if isinstance(t, ast.Ident))
        else:
            names.add(node.name)
    return names


def _pattern_names(pattern):
    if isinstance(pattern, ast.BindPattern):
        return [pattern.name]
    if isinstance(pattern, ast.ListPattern):
        names = [n for p in pattern.elements for n in _pattern_names(p)]
        return names + ([pattern.rest_name] if pattern.rest_name else [])
    if isinstance(pattern, ast.DictPattern):
        return [n for _, p in pattern.entries for n in _pattern_names(p)]
    if isinstance(pattern, ast.OrPattern):
        return list(dict.fromkeys(n for p in pattern.patterns for n in _pattern_names(p)))
    return []


def _declared(stmt):
    """Deyimin bulunduğu kapsama eklediği isimler: [(isim, değişebilir mi)]"""
    if isinstance(stmt, (ast.LetStmt, ast.VarStmt)):
        return [(stmt.name, isinstance(stmt, ast.VarStmt))]
    if isinstance(stmt, ast.MultiAssignStmt) and stmt.kind != "assign":
        return [(n, stmt.kind == "var") for t in stmt.targets for n in _pattern_names(t)]
    if isinstance(stmt, (ast.FnDef, ast.ClassDef)):
        return [(stmt.name, False)]
    if isinstance(stmt, ast.ImportStmt):
        return [(stmt.alias or stmt.module_path.split(".")[0], False)]
    if isinstance(stmt, ast.FromImportStmt):
        return [(alias or name, False) for name, alias in stmt.items]
    return []


def process_escapes(text):
    if "\\" not in text:
        return text
    out, i = [], 0
    while i < len(text):
        if text[i] == "\\" and i + 1 < len(text):
            out.append(_ESCAPES.get(text[i + 1], "\\" + text[i + 1]))
            i += 2
        else:
            out.append(text[i])
            i += 1
    return "".join(out)


def _name(name):
    return py.Name(name, _LOAD)


def _python_name(name):
    """Parametre adı; Python'un parametre olarak kabul etmediği isimler ayrılır."""
    return name + "#p" if name in ("None", "True", "False", "__debug__") else name


def _call(helper, *args):
    return py.Call(_name("$" + helper), list(args), [])


def _is_simple(node):
    """Değeri hesaplanırken başka değişkeni değiştiremeyen ifade."""
    return not _find(node, (ast.Call, ast.MethodCall, ast.Attr, ast.Index))


class Compiler:
    _counter = 0  # bütün birimlerde ortak: `ad#sayı` tek bir değişkendir

    def __init__(self, unit, scope, builtins, find_module, interactive=False):
        self.unit = unit
        self.scope = scope
        self.func = scope.func
        self.builtins = builtins
        self.find_module = find_module  # yol -> yerleşik Module veya None
        self.interactive = interactive  # REPL: tanımsız isim sonradan tanımlanabilir
        self.constants = {}
        self.method_and_attr = set()
        self.in_init = False
        self.removable = set()  # programın bir yerinde `del ad` ile silinen isimler
        self.ambiguous = set()  # bkz. _parameter

    # ---------- temel ----------

    def _new_id(self):
        Compiler._counter += 1
        return Compiler._counter

    def _temp(self):
        return f"$t{self._new_id()}"

    def _at(self, result, node, kind=""):
        """Python düğümüne ZDL konumunu verir."""
        return self._place(result, self._reserve(node, kind))

    def _reserve(self, node, kind=""):
        """Konum tablosunda yer ayırır. Kendi kod nesnesi olan düğümler (fonksiyon, lambda,
        liste üretimi) bunu içlerinden önce yapmalıdır: PyPy, içerideki satır numarası
        fonksiyonunkinden küçükse konumu kaybeder."""
        self.unit.positions.append((node.line or None, node.col, kind))
        return len(self.unit.positions) - 1

    @staticmethod
    def _place(result, position):
        result.lineno = result.end_lineno = position
        result.col_offset = result.end_col_offset = 0
        return result

    def _const(self, value):
        name = f"$k{self._new_id()}"
        self.constants[name] = value
        return _name(name)

    def compile(self, program):
        """(kod nesnesi, sabitler) döner. Son ifade deyiminin değeri `$result` olur."""
        attrs = {n.name for n in _find(program, (ast.AttrAssignStmt, ast.AugAttrAssignStmt))}
        methods = {s.name for c in _find(program, ast.ClassDef) for s in c.body
                   if isinstance(s, ast.FnDef)}
        self.method_and_attr = attrs & methods
        self.removable = {t.name for d in _find(program, ast.DelStmt) for t in d.targets
                          if isinstance(t, ast.Ident)}
        functions = _find(program, (ast.FnDef, ast.Lambda))
        self.ambiguous = self.removable | {
            i.name for f in functions if f.defaults
            for i in _find(f.defaults, ast.Ident)}
        stmts = program.stmts
        result = None
        if self.interactive and stmts and isinstance(stmts[-1], ast.ExprStmt):
            stmts, result = stmts[:-1], stmts[-1]
        try:
            body = self._statements(stmts, hoist=True)
            if result is not None:
                body.append(self._at(py.Assign([py.Name("$result", _STORE)],
                                               self._expr(result.expr)), result))
            module = py.fix_missing_locations(py.Module(body, []))
            with warnings.catch_warnings():  # ör. finally içinde return
                warnings.simplefilter("ignore", SyntaxWarning)
                return compile(module, self.unit.key, "exec"), self.constants
        except (RecursionError, MemoryError, SyntaxError):
            raise ZdlSyntaxError("Code is nested too deeply") from None

    # ---------- isimler ----------

    def _new_var(self, scope, name, mutable, plain=False):
        if plain:
            pyname = _python_name(name)
        else:
            pyname = f"{name}#{self._new_id()}"
        var = scope.vars[name] = Var(name, pyname, scope, mutable)
        return var

    def _lookup(self, name, scope=None):
        """Var | (iç Var, dış sonuç) | yerleşik adı (str) | None"""
        scope = scope or self.scope
        while scope is not None:
            var = scope.vars.get(name)
            if var is not None:
                if var.declared and name not in self.removable:
                    return var
                if var.declared or scope.func is not self.func:
                    # Silinmiş olabilir; ya da fonksiyon, isim tanımlanmadan önce çağrılabilir
                    outer = scope.parent and self._lookup(name, scope.parent)
                    if outer is None and name in self.builtins:
                        outer = name
                    return var if outer is None else (var, outer)
            scope = scope.parent
        return name if name in self.builtins else None

    def _visible(self):
        names, scope = [], self.scope
        while scope is not None:
            names += [n for n in scope.vars if n != _CLASS]
            scope = scope.parent
        return names + list(self.builtins)

    def _load(self, found, name, node):
        if isinstance(found, Var):
            if found.boxed:
                return self._at(py.Attribute(_name(found.pyname), "v", _LOAD), node, found.name)
            if found.declared and name not in self.removable:
                # Kesin tanımlı isim hata veremez. Kendi konumu olmazsa CPython yan yana
                # yüklemeleri tek komutta birleştirir.
                return _name(found.pyname)
            return self._at(_name(found.pyname), node)
        if isinstance(found, tuple):
            inner, outer = found
            return self._at(_call("first_bound", self._thunk(self._load(inner, name, node)),
                                  self._thunk(self._load(outer, name, node))), node)
        if isinstance(found, str):
            return self._at(_name("$v_" + found), node)
        if self.interactive:
            return self._at(_call("dynamic", py.Constant(name)), node)
        message, hint = undefined(name, self._visible())
        return self._at(_call("fail", py.Constant(message), py.Constant(hint)), node)

    @staticmethod
    def _thunk(expr):
        return py.Lambda(py.arguments([], [], None, [], [], None, []), expr)

    def _ident(self, name, node):
        return self._load(self._lookup(name), name, node)

    def _target(self, var, ctx=_STORE):
        """Atama hedefi. İç fonksiyondan yazılıyorsa nonlocal / global bildirimi ister."""
        if var.boxed:
            return py.Attribute(_name(var.pyname), "v", ctx)
        if var.scope.func is not self.func and self.func is not None:
            self.func.outer[var.pyname] = var
        return py.Name(var.pyname, ctx)

    def _fail(self, node, message):
        return self._at(py.Expr(_call("fail", py.Constant(message))), node)

    def _declare(self, name, node, value):
        """`let` gibi bir tanım: [deyimler]"""
        var = self.scope.vars[name]
        if var.declared and not var.deleted:
            return [self._at(py.Expr(value), node),
                    self._fail(node, f"'{name}' is already defined")]
        before = []
        if var.deleted:  # `del` çalışmamış olabilir
            temp = self._temp()
            before = [self._at(py.Assign([py.Name(temp, _STORE)], value), node),
                      self._at(py.Expr(_call("check_free", py.Constant(name), self._thunk(
                          self._load(var, name, node)))), node)]
            value = _name(temp)
            var.mutable = dict(_declared(node)).get(name, True)  # `var` iken `let` olabilir
        var.declared, var.deleted = True, False
        return before + [self._at(py.Assign([self._target(var)], value), node)]

    def _writable(self, name, node):
        """(atanabilir Var, hatayı fırlatan deyim): biri None"""
        return self._check_writable(self._lookup(name), name, node)

    def _check_writable(self, found, name, node):
        if isinstance(found, tuple):
            found = found[0]
        if isinstance(found, Var) and found.mutable:
            return found, None
        if found is None and not self.interactive:
            message, _ = undefined(name, ())
            return None, self._fail(node, message)
        if found is None:
            return None, self._at(py.Expr(_call("dynamic", py.Constant(name))), node)
        return None, self._fail(node, f"Cannot assign to immutable '{name}'")

    def _assign(self, name, node, value):
        """Var olan değişkene atama: [deyimler]"""
        found = self._lookup(name)
        var, error = self._check_writable(found, name, node)
        if error:
            return [self._at(py.Expr(value), node), error]
        if name not in self.removable:
            return [self._at(py.Assign([self._target(var)], value), node)]
        temp = self._temp()
        return [self._at(py.Assign([py.Name(temp, _STORE)], value), node)] + self._first_bound(
            found, name, node, lambda var: py.Assign([self._target(var)], _name(temp)),
            "Cannot assign to immutable")

    def _first_bound(self, found, name, node, action, refusal):
        """Silinebilen isimde işlem, o an tanımlı olan en içteki değişkene uygulanır."""
        chain = [found]
        while isinstance(chain[-1], tuple):
            chain[-1:] = chain[-1]
        result = [self._at(py.Expr(self._load(chain[-1], name, node)), node)]
        for place in reversed(chain):
            if isinstance(place, Var) and place.mutable:
                store = self._at(action(place), node)
            else:
                store = self._fail(node, f"{refusal} '{name}'")
            if not isinstance(place, Var):
                result = [store]
                continue
            gone = py.Tuple([_name("$NameError"), _name("$AttributeError")], _LOAD)
            result = [self._at(py.Try(
                [self._at(py.Expr(self._load(place, name, node)), node)],
                [py.ExceptHandler(gone, None, result if place is not chain[-1]
                                  else [py.Raise(None, None)])], [store], []), node)]
        return result

    # ---------- bloklar ----------

    def _statements(self, stmts, hoist=False):
        if hoist:
            self._hoist(stmts)
        body = [s for stmt in stmts for s in self._stmt(stmt)]
        return self._boxes(self.scope) + body

    def _hoist(self, stmts):
        """Kapsamın isimlerini önceden açar; döngüde yakalanıp değişenleri kutular."""
        scope = self.scope
        order = {}
        for i, stmt in enumerate(stmts):
            for name, mutable in _declared(stmt):
                if name not in scope.vars:
                    self._new_var(scope, name, mutable)
                    order[name] = i
        if not scope.loop:
            return
        captured = _mentioned(stmts)
        if not captured & scope.vars.keys():
            return
        changed = _changed(stmts)
        for name, var in scope.vars.items():
            if name in captured and (
                    name in changed or name in order
                    and name in _mentioned(stmts[:order[name] + 1])):
                var.boxed = True

    @staticmethod
    def _boxes(scope):
        return [py.Assign([py.Name(v.pyname, _STORE)], _call("Box"))
                for v in scope.vars.values() if v.boxed]

    def _block(self, stmts, names=(), loop=False, prologue=None):
        """Yeni kapsamda blok. `names` blok başında tanımlı olanlar; `prologue(scope)` onlara
        değer veren deyimleri üretir."""
        outer, self.scope = self.scope, Scope(self.scope, self.func, loop)
        for name in names:
            if name not in self.scope.vars:
                self._new_var(self.scope, name, True)
        self._hoist(stmts)
        for name in names:
            self.scope.vars[name].declared = True
        start = prologue(self.scope) if prologue else []
        body = [s for stmt in stmts for s in self._stmt(stmt)]
        result = self._boxes(self.scope) + start + body
        self.scope = outer
        return result or [py.Pass()]

    # ---------- fonksiyonlar ----------

    def _captured(self, node):
        """Fonksiyonun kurulurken değerini (veya kutusunu) alması gereken döngü değişkenleri."""
        found = {}
        for name in _mentioned(node, True):
            scope = self.scope
            while scope is not None and scope.func is self.func:
                var = scope.vars.get(name)
                if var is not None:
                    # Kutulu değişken henüz tanımlanmamış olabilir: kendini çağıran fonksiyon
                    if scope.loop and (var.declared or var.boxed):
                        found[var.pyname] = var
                    if var.declared and name not in self.removable:
                        break
                scope = scope.parent
        return sorted(found)

    def _arguments(self, node, first=()):
        """(Python parametreleri, gövde başında düzeltilecekler: [(Var, ifade üreten)])"""
        params, defaults, fixes = [], [], []
        names = list(first) + [p for p in node.params if p not in first]
        for name in names:
            params.append(py.arg(self._parameter(name)[1]))
        for name in names:
            var, raw = self.scope.vars[name], _python_name(name)
            value = _name(raw) if var.pyname != raw else None
            default = node.defaults.get(name)
            if default is not None:
                if isinstance(default, _LITERALS):
                    defaults.append(self._expr(default))
                else:  # her çağrıda, önceki parametreler görünürken hesaplanır
                    defaults.append(_name("$MISSING"))
                    value = py.IfExp(py.Compare(_name(raw), [py.Is()], [_name("$MISSING")]),
                                     self._expr(default), _name(raw))
            if value is not None:
                fixes.append((var, value))
            var.declared = True
        rest = kwrest = None
        if node.rest:
            var, raw = self._parameter(node.rest)
            var.declared = True
            rest = py.arg(raw)
            fixes.append((var, _call("list", _name(raw))))
        if node.kwrest:
            var, raw = self._parameter(node.kwrest)
            var.declared = True
            kwrest = py.arg(raw)
            if var.pyname != raw:
                fixes.append((var, _name(raw)))
        return py.arguments([], params, rest, [], [], kwrest, defaults), fixes

    def _parameter(self, name):
        """(Var, Python parametre adı). İsimli argüman için parametre ZDL adını taşır; gövdede
        dıştaki aynı adlı parametreye de ulaşmak gerekebiliyorsa değişkenin adı ayrılır."""
        var = self._new_var(self.scope, name, True, plain=name not in self.ambiguous)
        return var, _python_name(name)

    def _enter(self):
        saved = self.scope, self.func
        self.func = Func()
        self.scope = Scope(self.scope, self.func)
        return saved

    def _function(self, node, name, first=(), is_init=False):
        """FnDef için ([deyimler], fonksiyon ifadesi)."""
        position = self._reserve(node)
        identity = self._new_id()
        pyname = f"{name}#{identity}"
        captured = self._captured(node)
        saved = self._enter()
        arguments, fixes = self._arguments(node, first)
        body = [py.Assign([py.Name(var.pyname, _STORE)], value) for var, value in fixes]
        self._hoist(node.body)
        previous, self.in_init = self.in_init, is_init
        body += [s for stmt in node.body for s in self._stmt(stmt)]
        self.in_init = previous
        func = self.func
        self.scope, self.func = saved
        for var in func.outer.values():
            if var.scope.func is not self.func and self.func is not None:
                self.func.outer.setdefault(var.pyname, var)
        nonlocals = [n for n, v in func.outer.items() if v.scope.func is not None]
        globals_ = [n for n, v in func.outer.items() if v.scope.func is None]
        if nonlocals:
            body.insert(0, py.Nonlocal(nonlocals))
        if globals_:
            body.insert(0, py.Global(globals_))
        self.unit.functions[str(identity)] = (
            len(arguments.args), bool(node.defaults), bool(node.rest))
        definition = self._place(_def(pyname, arguments, body or [py.Pass()]), position)
        if not captured:
            return [definition], _name(pyname)
        factory = self._temp()
        make = _def(factory, _positional(captured), [definition, py.Return(_name(pyname))])
        return [self._place(make, position)], py.Call(_name(factory), [_name(n) for n in captured], [])

    def _lambda(self, node):
        position = self._reserve(node)
        captured = self._captured(node)
        saved = self._enter()
        arguments, fixes = self._arguments(node)
        body = self._expr(node.body)
        self.scope, self.func = saved
        for var, value in reversed(fixes):
            body = py.Call(py.Lambda(_positional([var.pyname]), body), [value], [])
        result = self._place(py.Lambda(arguments, body), position)
        if captured:
            result = py.Call(py.Lambda(_positional(captured), result),
                             [_name(n) for n in captured], [])
        return self._place(result, position)

    def _decorated(self, node, make):
        """Dekoratörler yukarıdan aşağı değerlendirilir, aşağıdan yukarı uygulanır."""
        if not node.decorators:
            return make()
        before, names = [], []
        for d in node.decorators:
            names.append(self._temp())
            before.append(self._at(py.Assign([py.Name(names[-1], _STORE)], self._expr(d)), d))
        stmts, value = make()
        for name, d in zip(reversed(names), reversed(node.decorators)):
            value = self._at(py.Call(_name(name), [value], []), d, "call")
        return before + stmts, value

    def _class(self, node):
        members = self._temp()
        body = [py.Assign([py.Name(members, _STORE)], py.Dict([], []))]
        outer = self.scope
        self.scope = Scope(outer, self.func)
        hidden = None
        if any(_find(s, ast.SuperExpr) for s in node.body):
            hidden = self._new_var(self.scope, _CLASS, False)
            hidden.declared = True
            hidden.boxed = self.scope.loop
            body += self._boxes(self.scope)

        def put(name, value, stmt):
            body.append(self._at(py.Assign([py.Subscript(
                _name(members), py.Constant(name), _STORE)], value), stmt))

        for stmt in node.body:
            if isinstance(stmt, (ast.LetStmt, ast.VarStmt)):
                value = self._expr(stmt.value)
                if not isinstance(stmt.value, _LITERALS):
                    value = _call("class_attr", value)
                put(stmt.name, value, stmt)
            elif isinstance(stmt, ast.FnDef):
                first = ("cls",) if stmt.is_classmethod else ()
                stmts, value = self._decorated(stmt, lambda: self._function(
                    stmt, stmt.name, first, is_init=stmt.name == "__init__"))
                body += stmts
                wrap = ("staticmethod" if stmt.is_static
                        else "classmethod" if stmt.is_classmethod else None)
                if stmt.decorators:
                    value = _call("class_method", py.Constant(stmt.name), value,
                                  _name("$" + wrap) if wrap else py.Constant(None))
                elif wrap:
                    value = _call(wrap, value)
                put(stmt.name, value, stmt)
            elif isinstance(stmt, ast.PropertyDef):
                parts = []
                for code, params in ((stmt.getter, ["self"]),
                                     (stmt.setter, ["self"] + stmt.setter_params)):
                    if code is None:
                        parts.append(py.Constant(None))
                        continue
                    stmts, value = self._function(ast.FnDef(
                        name=stmt.name, params=params, body=code,
                        line=stmt.line, col=stmt.col), stmt.name)
                    body += stmts
                    parts.append(value)
                put(stmt.name, _call("make_property", py.Constant(stmt.name), *parts), stmt)
            elif not isinstance(stmt, ast.PassStmt):
                body.append(self._fail(stmt, "Only methods, properties and let/var allowed in "
                                             f"class body, got {type(stmt).__name__}"))
        value = _call("make_class", py.Constant(node.name),
                      py.Tuple([self._ident(b, node) for b in node.bases], _LOAD),
                      py.Tuple([py.Constant(b) for b in node.bases], _LOAD), _name(members))
        self._at(value, node)
        if hidden is not None:
            body.append(self._at(py.Assign([self._target(hidden)], value), node))
            value = self._load(hidden, _CLASS, node)
        self.scope = outer
        return body, value

    # ---------- deyimler ----------

    def _stmt(self, stmt):
        return getattr(self, "_do_" + type(stmt).__name__)(stmt)

    def _do_LetStmt(self, stmt):
        return self._declare(stmt.name, stmt, self._expr(stmt.value))

    _do_VarStmt = _do_LetStmt

    def _do_AssignStmt(self, stmt):
        return self._assign(stmt.name, stmt, self._expr(stmt.value))

    def _binop(self, op, left, right, node):
        return self._at(py.BinOp(left, _OPERATORS[op](), right), node, op)

    def _operand(self, node, before):
        """`x += değer`: değer önce hesaplanır (hesabı x'i değiştirebilir)."""
        value = self._expr(node)
        if _is_simple(node):
            return value
        name = self._temp()
        before.append(self._at(py.Assign([py.Name(name, _STORE)], value), node))
        return _name(name)

    def _do_AugAssignStmt(self, stmt):
        before = []
        value = self._operand(stmt.value, before)
        result = self._binop(stmt.op[:-1], self._ident(stmt.name, stmt), value, stmt)
        return before + self._assign(stmt.name, stmt, result)

    def _do_IndexAssignStmt(self, stmt):
        # ZDL sırası: hedef, indeks, değer (Python önce değeri hesaplar)
        before = []
        keep = self._expr if _is_simple(stmt.value) else lambda node: self._operand(node, before)
        target, index = keep(stmt.target), keep(stmt.index)
        return before + [self._at(py.Assign([self._at(
            py.Subscript(target, index, _STORE), stmt)], self._expr(stmt.value)), stmt)]

    def _keep(self, node, before):
        name = self._temp()
        before.append(self._at(py.Assign([py.Name(name, _STORE)], self._expr(node)), node))
        return name

    def _do_AugIndexAssignStmt(self, stmt):
        before = []
        target, index = self._keep(stmt.target, before), self._keep(stmt.index, before)
        value = self._operand(stmt.value, before)

        def place(ctx):
            return self._at(py.Subscript(_name(target), _name(index), ctx), stmt)
        return before + [self._at(py.Assign(
            [place(_STORE)], self._binop(stmt.op[:-1], place(_LOAD), value, stmt)), stmt)]

    def _do_AttrAssignStmt(self, stmt):
        before = []
        found = self._lookup(stmt.target.name) if isinstance(stmt.target, ast.Ident) else None
        if isinstance(stmt.target, ast.Ident) and stmt.target.name != "self" and not (
                isinstance(found, Var) and found.mutable):
            return [self._at(py.Expr(_call(
                "set_attr", self._expr(stmt.target), py.Constant(stmt.name),
                self._expr(stmt.value))), stmt)]
        target = (self._expr(stmt.target) if _is_simple(stmt.value)
                  else self._operand(stmt.target, before))
        return before + [self._at(py.Assign([self._at(
            py.Attribute(target, stmt.name, _STORE), stmt, "set")], self._expr(stmt.value)), stmt)]

    def _do_AugAttrAssignStmt(self, stmt):
        before = []
        target = self._keep(stmt.target, before)
        value = self._operand(stmt.value, before)
        current = self._at(py.Attribute(_name(target), stmt.name, _LOAD), stmt, "attr")
        return before + [self._at(py.Assign(
            [self._at(py.Attribute(_name(target), stmt.name, _STORE), stmt, "set")],
            self._binop(stmt.op[:-1], current, value, stmt)), stmt)]

    def _do_MultiAssignStmt(self, stmt):
        targets, value = stmt.targets, stmt.value
        if len(targets) == 1 and isinstance(targets[0], ast.BindPattern):
            store = self._assign if stmt.kind == "assign" else self._declare
            return store(targets[0].name, stmt, self._expr(value))
        removable = any(n in self.removable for t in targets for n in _pattern_names(t))
        flat = (all(isinstance(t, ast.BindPattern) for t in targets) and len(targets) > 1
                and not removable)
        result = []
        if flat and isinstance(value, ast.TupleLit) and len(value.elements) == len(targets) \
                and not any(isinstance(e, ast.Spread) for e in value.elements):
            source = self._expr(value)
        else:
            name = self._temp()
            source = self._expr(value)
            if len(targets) > 1:
                source = self._at(_call("unpack", source, py.Constant(len(targets))), stmt)
            result.append(self._at(py.Assign([py.Name(name, _STORE)], source), stmt))
            source = _name(name)
        if flat:
            names = [(t.name, None) for t in targets]
        else:
            def item(i):
                return lambda: py.Subscript(_name(name), py.Constant(i), _LOAD)
            subjects = ([item(i) for i in range(len(targets))] if len(targets) > 1
                        else [lambda: _name(name)])
            names = []
            for target, subject in zip(targets, subjects):
                test, binds = self._pattern(target, subject)
                if test is not None:
                    result.append(self._at(py.If(py.UnaryOp(py.Not(), test), [py.Expr(
                        _call("bad_unpack", subject()))], []), stmt))
                names += binds
        if removable:
            for bound, bind in names:
                result += (self._assign(bound, stmt, bind()) if stmt.kind == "assign"
                           else self._declare(bound, stmt, bind()))
            return result
        places, errors = [], []
        for bound, _ in names:
            if stmt.kind == "assign":
                var, error = self._writable(bound, stmt)
            else:
                var = self.scope.vars[bound]
                error = None
                if var.declared and not var.deleted:
                    error = self._fail(stmt, f"'{bound}' is already defined")
                var.declared, var.deleted = True, False
            if error:
                errors.append(error)
            else:
                places.append(self._target(var))
        if errors:
            return result + errors[:1]
        if flat:
            return result + [self._at(py.Assign([py.Tuple(places, _STORE)], source), stmt)]
        return result + [self._at(py.Assign([place], bind()), stmt)
                         for place, (_, bind) in zip(places, names)]

    def _do_FnDef(self, stmt):
        stmts, value = self._decorated(stmt, lambda: self._function(stmt, stmt.name))
        return stmts + self._declare(stmt.name, stmt, value)

    def _do_ClassDef(self, stmt):
        stmts, value = self._decorated(stmt, lambda: self._class(stmt))
        return stmts + self._declare(stmt.name, stmt, value)

    def _do_ReturnStmt(self, stmt):
        value = None if stmt.value is None else self._expr(stmt.value)
        if self.in_init and value is not None:  # Python __init__'ten değer kabul etmez
            return [self._at(py.Expr(value), stmt), py.Return(None)]
        return [self._at(py.Return(value), stmt)]

    def _do_ExprStmt(self, stmt):
        return [self._at(py.Expr(self._expr(stmt.expr)), stmt)]

    def _do_PassStmt(self, stmt):
        return [self._at(py.Pass(), stmt)]

    def _do_BreakStmt(self, stmt):
        return [self._at(py.Break(), stmt)]

    def _do_ContinueStmt(self, stmt):
        return [self._at(py.Continue(), stmt)]

    def _do_IfStmt(self, stmt):
        orelse = self._block(stmt.else_body) if stmt.else_body else []
        branches = [(stmt.cond, stmt.body)] + stmt.elifs
        # Koşullar metin sırasıyla derlenir, zincir sondan kurulur
        built = [(self._expr(cond), self._block(body)) for cond, body in branches]
        for test, body in reversed(built):
            orelse = [self._at(py.If(test, body, orelse), stmt)]
        return orelse

    def _do_WhileStmt(self, stmt):
        test = self._expr(stmt.cond)
        return [self._at(py.While(test, self._block(stmt.body, loop=True), []), stmt)]

    def _do_ForStmt(self, stmt):
        names = stmt.vars or [stmt.var]
        iterable = self._iterable(stmt.iterable, len(names))
        places = []

        def prologue(scope):
            before = []
            for name in names:
                var = scope.vars[name]
                if var.boxed:
                    temp = self._temp()
                    places.append(py.Name(temp, _STORE))
                    before.append(py.Assign([self._target(var)], _name(temp)))
                else:
                    places.append(self._target(var))
            return before
        body = self._block(stmt.body, names, loop=True, prologue=prologue)
        target = places[0] if len(places) == 1 else py.Tuple(places, _STORE)
        return [self._at(py.For(target, iterable, body, []), stmt)]

    def _do_WithStmt(self, stmt):
        context, value, error, caught = (self._temp() for _ in range(4))
        body = self._block(
            stmt.body, [stmt.name] if stmt.name else [],
            prologue=lambda scope: [py.Assign([self._target(scope.vars[stmt.name])], _name(value))]
            if stmt.name else [])
        return [
            self._at(py.Assign([py.Name(context, _STORE)], self._expr(stmt.expr)), stmt),
            self._at(py.Assign([py.Name(value, _STORE)], _call("enter", _name(context))), stmt),
            self._at(py.Assign([py.Name(error, _STORE)], py.Constant(None)), stmt),
            self._at(py.Try(body, [py.ExceptHandler(_name("$Exception"), caught, [
                py.Assign([py.Name(error, _STORE)], _call("convert", _name(caught))),
                py.Raise(None, None)])], [], [
                    self._at(py.Expr(_call("leave", _name(context), _name(error))), stmt)]), stmt),
        ]

    def _do_TryStmt(self, stmt):
        body = self._block(stmt.try_body)
        handlers = []
        if stmt.catches:
            error = self._temp()
            chain = [py.Raise(None, None)]
            built = []
            for clause in stmt.catches:
                test = _call("matches", _name(error))
                if clause.type:
                    test.args.append(self._ident(clause.type, clause))

                def prologue(scope, clause=clause):
                    if not clause.var:
                        return []
                    return [py.Assign([self._target(scope.vars[clause.var])],
                                      _call("caught_value", _name(error)))]
                built.append((clause, test, self._block(
                    clause.body, [clause.var] if clause.var else [], prologue=prologue)))
            for clause, test, code in reversed(built):
                chain = [self._at(py.If(self._at(test, clause), code, chain), clause)]
            handlers = [py.ExceptHandler(_name("$Exception"), error, [
                py.Assign([py.Name(error, _STORE)], _call("convert", _name(error)))] + chain)]
        final = self._block(stmt.finally_body) if stmt.finally_body else []
        return [self._at(py.Try(body, handlers, [], final), stmt)]

    def _do_ThrowStmt(self, stmt):
        return [self._at(py.Raise(self._at(_call("throw", self._expr(stmt.value)), stmt), None),
                         stmt)]

    def _do_AssertStmt(self, stmt):
        test = self._expr(stmt.cond)
        message = self._expr(stmt.message) if stmt.message else py.Constant("assertion failed")
        return [self._at(py.If(py.UnaryOp(py.Not(), test), [self._at(py.Raise(
            _call("assertion", message), None), stmt)], []), stmt)]

    def _do_DelStmt(self, stmt):
        result = []
        for target in stmt.targets:
            if isinstance(target, ast.Ident):
                found = self._lookup(target.name)
                if found is None:
                    result.append(self._at(py.Expr(self._ident(target.name, target)), target))
                    continue
                inner = found[0] if isinstance(found, tuple) else found
                if isinstance(inner, Var) and inner.mutable:
                    inner.deleted = True
                result += self._first_bound(
                    found, target.name, target,
                    lambda var: py.Delete([self._target(var, _DEL)]), "Cannot delete immutable")
            elif isinstance(target, (ast.Index, ast.Attr)):
                value = self._expr(target.target)
                if isinstance(target, ast.Index):
                    place = self._at(py.Subscript(value, self._expr(target.index), _DEL), target)
                else:
                    place = self._at(py.Attribute(value, target.name, _DEL), target, "attr")
                result.append(self._at(py.Delete([place]), target))
            else:
                result.append(self._fail(target, f"Cannot delete {type(target).__name__}"))
        return result

    def _bind_import(self, name, value, const, stmt):
        var = self.scope.vars[name]
        if var.declared and not var.deleted:  # aynı modülü yeniden almak hata değildir
            value = _call("rebind", py.Constant(name), self._load(var, name, stmt), value)
        elif var.boxed is False:
            var.const = const
        var.declared, var.deleted = True, False
        return self._at(py.Assign([self._target(var)], self._at(value, stmt)), stmt)

    def _do_ImportStmt(self, stmt):
        path = stmt.module_path
        root = path.split(".")[0]
        module = self.find_module(path)
        if module is not None:
            if not stmt.alias and path != root:
                module = self.builtins[root]
            return [self._bind_import(stmt.alias or root, self._const(module), module, stmt)]
        value = _call("import", py.Constant(path), py.Constant(not stmt.alias and "." in path))
        return [self._bind_import(stmt.alias or root, value, None, stmt)]

    def _do_FromImportStmt(self, stmt):
        module = self.find_module(stmt.module_path)
        name = self._temp()
        source = (self._const(module) if module is not None
                  else _call("import", py.Constant(stmt.module_path), py.Constant(False)))
        result = [self._at(py.Assign([py.Name(name, _STORE)], source), stmt)]
        for item, alias in stmt.items:
            const = module.__dict__.get(item) if module is not None else None
            value = _call("member", _name(name), py.Constant(item), py.Constant(stmt.module_path))
            result.append(self._bind_import(alias or item, value, const, stmt))
        return result

    # ---------- match ----------

    def _pattern(self, pattern, subject):
        """(koşul | None, [(isim, değeri üreten)]); `subject()` incelenen değerin ifadesi."""
        if isinstance(pattern, ast.WildcardPattern):
            return None, []
        if isinstance(pattern, ast.BindPattern):
            return None, [(pattern.name, subject)]
        if isinstance(pattern, ast.LiteralPattern):
            return self._at(py.Compare(subject(), [py.Eq()], [self._expr(pattern.value)]),
                            pattern), []
        if isinstance(pattern, ast.ClassPattern):
            return self._at(_call("is_type", subject(), self._ident(pattern.name, pattern)),
                            pattern), []
        if isinstance(pattern, ast.RangePattern):
            number = py.Tuple([_name("$int"), _name("$float")], _LOAD)
            stop = py.LtE() if pattern.inclusive else py.Lt()
            return py.BoolOp(py.And(), [
                _call("isinstance", subject(), number),
                py.Compare(py.Constant(pattern.start), [py.LtE(), stop],
                           [subject(), py.Constant(pattern.stop)])]), []
        if isinstance(pattern, ast.OrPattern):
            built = [self._pattern(p, subject) for p in pattern.patterns]
            tests = [test or py.Constant(True) for test, _ in built]

            def choose(name):
                def value():
                    result = py.Constant(None)
                    for p, (_, binds) in zip(reversed(pattern.patterns), reversed(built)):
                        bind = dict(binds).get(name)
                        if bind is not None:
                            test = self._pattern(p, subject)[0] or py.Constant(True)
                            result = py.IfExp(test, bind(), result)
                    return result
                return value
            return py.BoolOp(py.Or(), tests), [(n, choose(n)) for n in _pattern_names(pattern)]
        if isinstance(pattern, ast.ListPattern):
            count = len(pattern.elements)
            tests = [_call("isinstance", subject(),
                           py.Tuple([_name("$list"), _name("$tuple")], _LOAD)),
                     py.Compare(_call("len", subject()),
                                [py.GtE() if pattern.rest_name else py.Eq()],
                                [py.Constant(count)])]
            parts = [(p, py.Constant, i) for i, p in enumerate(pattern.elements)]
        else:
            tests = [_call("isinstance", subject(), _name("$dict"))]
            tests += [py.Compare(py.Constant(key), [py.In()], [subject()])
                      for key, _ in pattern.entries]
            parts = [(p, py.Constant, key) for key, p in pattern.entries]
        binds = []
        for p, constant, key in parts:
            def item(key=key, constant=constant):
                return py.Subscript(subject(), constant(key), _LOAD)
            test, inner = self._pattern(p, item)
            if test is not None:
                tests.append(test)
            binds += inner
        if isinstance(pattern, ast.ListPattern) and pattern.rest_name:
            binds.append((pattern.rest_name, lambda: py.Subscript(
                subject(), py.Slice(py.Constant(count), None, None), _LOAD)))
        return py.BoolOp(py.And(), tests), binds

    def _do_MatchStmt(self, stmt):
        name = self._temp()
        built = []
        for case in stmt.cases:
            test, binds = self._pattern(case.pattern, lambda: _name(name))
            binds = list(dict(binds).items())
            guard = []

            def prologue(scope, case=case, binds=binds, guard=guard):
                if case.guard is None:
                    return [py.Assign([self._target(scope.vars[n])], value())
                            for n, value in binds]
                # Koruma ifadesi bağlanan isimleri görür: isimler koşulun içinde atanır
                for n, value in binds:
                    var = scope.vars[n]
                    guard.append(_call("set_box", _name(var.pyname), value()) if var.boxed else
                                 py.List([py.NamedExpr(self._target(var), value())], _LOAD))
                guard.append(self._expr(case.guard))
                guard.append([py.Assign([py.Name(v.pyname, _STORE)], _call("Box"))
                              for v in scope.vars.values() if v.boxed])
                return []
            body = self._block(case.body, [n for n, _ in binds], prologue=prologue)
            before = []
            if guard:
                before = guard.pop()
                body = body[len(before):] or [py.Pass()]
                test = py.BoolOp(py.And(), ([test] if test is not None else []) + guard
                                 + ([] if test is not None or len(guard) > 1
                                    else [py.Constant(True)]))
            built.append((case, test if test is not None else py.Constant(True), body, before))
        chain = []
        for case, test, body, before in reversed(built):
            chain = before + [self._at(py.If(test, body, chain), case)]
        return [self._at(py.Assign([py.Name(name, _STORE)], self._expr(stmt.value)), stmt)] + chain

    # ---------- ifadeler ----------

    def _expr(self, node):
        return getattr(self, "_on_" + type(node).__name__)(node)

    def _on_IntLit(self, node):
        return py.Constant(node.value)

    _on_FloatLit = _on_BoolLit = _on_IntLit

    def _on_NoneLit(self, node):
        return py.Constant(None)

    def _on_StrLit(self, node):
        return py.Constant(process_escapes(node.value))

    def _on_InterpolatedStr(self, node):
        parts = []
        for part in node.parts:
            value = self._expr(part)
            if not isinstance(part, ast.StrLit):
                if not isinstance(part, ast.FormattedValue):
                    value = self._at(_call("to_string", value), part)
                value = py.FormattedValue(value, -1, None)
            parts.append(value)
        return self._at(py.JoinedStr(parts), node)

    def _on_FormattedValue(self, node):
        return self._at(_call("format_value", self._expr(node.expr),
                              py.Constant(process_escapes(node.spec))), node)

    def _on_Ident(self, node):
        return self._ident(node.name, node)

    def _on_ListLit(self, node):
        return self._at(py.List([self._expr(e) for e in node.elements], _LOAD), node)

    def _on_TupleLit(self, node):
        return self._at(py.Tuple([self._expr(e) for e in node.elements], _LOAD), node)

    def _on_DictLit(self, node):
        return self._at(py.Dict([self._expr(k) for k, _ in node.entries],
                                [self._expr(v) for _, v in node.entries]), node)

    def _comprehension(self, node, build):
        position = self._reserve(node)
        outer = self.scope
        generators = []
        for var, iterable in node.generators:
            names = var if isinstance(var, list) else [var]
            source = self._iterable(iterable, len(names))
            self.scope = Scope(self.scope, self.func, loop=True)
            places = []
            for name in names:
                item = self._new_var(self.scope, name, True)
                item.declared = True
                places.append(py.Name(item.pyname, _STORE))
            target = places[0] if len(places) == 1 else py.Tuple(places, _STORE)
            generators.append(py.comprehension(target, source, [], 0))
        if node.cond is not None:
            generators[-1].ifs.append(self._expr(node.cond))
        result = self._place(build(generators), position)
        self.scope = outer
        return result

    def _on_ListComp(self, node):
        return self._comprehension(node, lambda g: py.ListComp(self._expr(node.element), g))

    def _on_DictComp(self, node):
        return self._comprehension(
            node, lambda g: py.DictComp(self._expr(node.key), self._expr(node.value), g))

    def _iterable(self, node, names):
        """`for` kaynağı; aralık, enumerate ve zip ara liste kurmadan gezilir."""
        if isinstance(node, ast.BinOp) and node.op in ("..", "..="):
            stop = self._expr(node.right)
            if node.op == "..=":
                stop = (py.Constant(node.right.value + 1) if isinstance(node.right, ast.IntLit)
                        else self._at(py.BinOp(stop, py.Add(), py.Constant(1)), node))
            args = [self._expr(node.left), stop]
            if isinstance(node.left, ast.IntLit) and node.left.value == 0:
                args = args[1:]
            return self._at(_call("range", *args), node)
        if isinstance(node, ast.Call) and isinstance(node.callee, ast.Ident) \
                and self._lookup(node.callee.name) == node.callee.name and not any(
                    isinstance(a, (ast.Spread, ast.NamedArg, ast.SpreadNamed)) for a in node.args):
            name, count = node.callee.name, len(node.args)
            if (name == "range" and 1 <= count <= 3 or name == "enumerate" and count == 1
                    and names == 2 or name == "zip" and count == names >= 2):
                return self._at(_call(name, *map(self._expr, node.args)), node)
        return self._expr(node)

    def _on_BinOp(self, node):
        op = node.op
        left, right = self._expr(node.left), self._expr(node.right)
        if op in _OPERATORS:
            return self._binop(op, left, right, node)
        if op in ("and", "or"):
            return self._at(py.BoolOp(py.And() if op == "and" else py.Or(), [left, right]), node)
        if op in ("..", "..="):
            return self._at(_call("Range", left, right, py.Constant(op == "..=")), node)
        return self._compare(left, [op], [right], node, [node.left, node.right])

    def _compare(self, left, ops, rights, node, sources):
        if "is" in ops or "is not" in ops:
            simple = len(ops) == 1 and any(isinstance(s, (ast.NoneLit, ast.BoolLit))
                                           for s in sources)
            if simple:
                kind = py.Is() if ops[0] == "is" else py.IsNot()
                return self._at(py.Compare(left, [kind], rights), node)
            # Zincirde her ikili ayrı karşılaştırılır; ara değerler basit değilse iki kez okunur
            pairs, previous = [], left
            for i, (op, right) in enumerate(zip(ops, rights)):
                test = (_call("same", previous, right) if op in ("is", "is not") else
                        py.Compare(previous, [_COMPARISONS[op]()], [right]))
                if op == "is not":
                    test = py.UnaryOp(py.Not(), test)
                pairs.append(self._at(test, node))
                previous = self._expr(sources[i + 1])
            return pairs[0] if len(pairs) == 1 else self._at(py.BoolOp(py.And(), pairs), node)
        return self._at(py.Compare(left, [_COMPARISONS[op]() for op in ops], rights), node)

    def _on_Compare(self, node):
        return self._compare(self._expr(node.left), node.ops,
                             [self._expr(c) for c in node.comparators], node,
                             [node.left] + node.comparators)

    def _on_UnaryOp(self, node):
        return self._at(py.UnaryOp(_UNARY[node.op](), self._expr(node.operand)), node)

    def _on_Ternary(self, node):
        return self._at(py.IfExp(self._expr(node.cond), self._expr(node.then),
                                 self._expr(node.else_)), node)

    def _on_Lambda(self, node):
        return self._lambda(node)

    def _on_Slice(self, node):
        return py.Slice(*(part and self._expr(part) for part in (node.start, node.stop, node.step)))

    def _on_Index(self, node):
        return self._at(py.Subscript(self._expr(node.target), self._expr(node.index), _LOAD), node)

    def _on_SuperExpr(self, node):
        cls, instance = self._lookup(_CLASS), self._lookup("self")
        if cls is None:
            return self._at(_call("fail", py.Constant("super() outside method")), node)
        if not isinstance(instance, Var):
            return self._at(_call("fail", py.Constant("super() requires 'self'")), node)
        return self._at(_call("super", self._load(cls, _CLASS, node),
                              self._load(instance, "self", node)), node)

    def _arguments_of(self, nodes):
        args, keywords = [], []
        for node in nodes:
            if isinstance(node, ast.Spread):
                args.append(self._at(py.Starred(self._expr(node.value), _LOAD), node))
            elif isinstance(node, ast.NamedArg):
                keywords.append(py.keyword(node.name, self._expr(node.value)))
            elif isinstance(node, ast.SpreadNamed):
                keywords.append(py.keyword(None, self._expr(node.value)))
            else:
                args.append(self._expr(node))
        return args, keywords

    def _known(self, node):
        """Derlerken bilinen yerleşik değer: `math.sqrt`, `math.stats.mean` ..."""
        if isinstance(node, ast.Ident):
            found = self._lookup(node.name)
            if isinstance(found, Var):
                return found.const
            return self.builtins[found] if isinstance(found, str) else None
        if isinstance(node, ast.Attr):
            owner = self._known(node.target)
            return owner.__dict__.get(node.name) if isinstance(owner, Module) else None
        return None

    def _known_call(self, value, args, keywords):
        """Bilinen yerleşik fonksiyon doğrudan, ara katman olmadan çağrılır."""
        if type(value) is BuiltinFunction and not keywords:
            return py.Call(self._const(value.fn), args, [])
        return py.Call(self._const(value), args, keywords)

    def _on_Call(self, node):
        args, keywords = self._arguments_of(node.args)
        kind = "named call" if keywords else "call"
        callee = node.callee
        if isinstance(callee, ast.Ident):
            found = self._lookup(callee.name)
            if isinstance(found, str) and found in DIRECT:
                _, low, high, named = DIRECT[found]
                if low <= len(args) <= high and not any(isinstance(a, py.Starred) for a in args) \
                        and all(k.arg in named for k in keywords):
                    return self._at(py.Call(_name("$b_" + found), args, keywords), node, kind)
        value = self._known(callee)
        if isinstance(value, BuiltinFunction) and not isinstance(callee, ast.Ident) \
                or isinstance(callee, ast.Ident) and isinstance(self._lookup(callee.name), Var) \
                and isinstance(value, BuiltinFunction):
            return self._at(self._known_call(value, args, keywords), node, kind)
        return self._at(py.Call(self._expr(callee), args, keywords), node, kind)

    def _on_MethodCall(self, node):
        name = node.name
        owner = self._known(node.target)
        args, keywords = self._arguments_of(node.args)
        if isinstance(owner, Module) and name in owner.__dict__:
            return self._at(self._known_call(owner.__dict__[name], args, keywords), node, "call")
        target = self._expr(node.target)
        kind = "named call" if keywords else "call"
        if name in self.method_and_attr and not isinstance(node.target, ast.SuperExpr):
            # Aynı adda hem metot hem nitelik varsa çağrı metodu seçer
            method = _call("bound_method", target, py.Constant(name))
            return self._at(py.Call(self._at(method, node, "method"), args, keywords), node, kind)
        native = name not in PYTHON_NAMES or isinstance(node.target, ast.SuperExpr)
        if not native and name in NATIVE_METHODS:
            spread = any(isinstance(a, py.Starred) for a in args)
            named = ("key", "reverse") if name == "sort" else ()
            native = not spread and len(args) in NATIVE_METHODS[name] and all(
                k.arg in named for k in keywords)
        if not native:
            return self._at(py.Call(_name("$call_method"),
                                    [target, py.Constant(name)] + args, keywords), node, kind)
        method = self._at(py.Attribute(target, name, _LOAD), node, "method")
        return self._at(py.Call(method, args, keywords), node, kind)

    def _on_Attr(self, node):
        known = self._known(node)
        if known is not None:
            return self._const(known)
        target = self._expr(node.target)
        is_self = isinstance(node.target, ast.Ident) and node.target.name == "self"
        if node.name in PYTHON_NAMES and not is_self:
            return self._at(_call("get_attr", target, py.Constant(node.name)), node, "attr")
        return self._at(py.Attribute(target, node.name, _LOAD), node, "attr")


def _positional(names):
    return py.arguments([], [py.arg(n) for n in names], None, [], [], None, [])


def _def(name, arguments, body):
    node = py.FunctionDef(name, arguments, body, [], None, None)
    if "type_params" in py.FunctionDef._fields:  # Python 3.12+
        node.type_params = []
    return node
