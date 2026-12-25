"""Çalıştırmadan statik kontrol: sözdizimi + kapsam analizi (`zdl check`, `zdl lsp`)."""

import re
from dataclasses import dataclass, field, fields

from . import ast_nodes as ast
from .errors import ZdlSyntaxError
from .evaluator import Evaluator, _literal
from .lexer import Lexer
from .parser import Parser


@dataclass(eq=False)
class Symbol:
    name: str
    detail: str  # "fn topla(a, b)", "let x" gibi
    line: int
    col: int


@dataclass(eq=False)
class Scope:
    parent: object
    start: int  # ilk ve son satır (1'den başlar)
    end: int
    indent: int
    symbols: dict = field(default_factory=dict)

    def lookup(self, name):
        scope = self
        while scope is not None:
            if name in scope.symbols:
                return scope.symbols[name]
            scope = scope.parent
        return None


# Bloğu aynı satırda verebilen deyimler
_INLINE = re.compile(r"\s*(if|elif|else|while|for|fn|with|try|catch|finally|case|class|pub|"
                     r"static|get|set)\b")


def _signature(node):
    parts = []
    for name in node.params:
        default = node.defaults.get(name)
        if default is not None:
            literal = isinstance(default, (ast.IntLit, ast.FloatLit, ast.StrLit, ast.BoolLit))
            name += "=" + (_literal(default.value, ()) if literal else "...")
        parts.append(name)
    return ", ".join(parts + [star + name for star, name in
                              (("*", node.rest), ("**", node.kwrest)) if name])


class Analysis:
    """Her blok kendi kapsamını açar; bir kapsamdaki isimler sıradan bağımsız görünür
    (fonksiyon gövdesi, kendinden sonra tanımlanan ismi kullanabilir)."""

    def __init__(self, program, source, filename="<input>"):
        self.source = source
        self.filename = filename
        self.lines = source.split("\n")
        self.builtins = Evaluator().builtin_env.values
        self.scopes = []
        self.names = []  # [(satır, sütun, isim, Symbol | None)]; None: yerleşik
        self.errors = []
        self._block(program.stmts, None, region=(1, len(self.lines), 0))

    # ---------- konumlar ----------

    def _find(self, name, line, col, after=""):
        """AST'de konumu olmayan ismi, deyimin başından itibaren metinde bulur."""
        pattern = re.compile(rf"(?<!\w){re.escape(name)}(?!\w)")
        for ln in range(line, min(line + 50, len(self.lines)) + 1):
            text, start = self.lines[ln - 1], col - 1 if ln == line else 0
            if after:
                at = text.find(after, start)
                if at < 0:
                    continue
                start, after = at + len(after), ""
            m = pattern.search(text, start)
            if m:
                return ln, m.start() + 1
        return line, col

    def _region(self, line):
        def indent(text):
            return len(text) - len(text.lstrip(" "))

        width = indent(self.lines[line - 1])
        end = line
        while end < len(self.lines) and (
                not self.lines[end].strip() or indent(self.lines[end]) >= width):
            end += 1
        return line, end, width

    def _block_region(self, stmt):
        text = self.lines[stmt.line - 1]
        if _INLINE.match(text) and text[: stmt.col - 1].strip():
            return stmt.line, stmt.line, 0  # `if x: print(x)`
        return self._region(stmt.line)

    # ---------- isimler ----------

    def _declare(self, scope, name, detail, line, col):
        symbol = Symbol(name, detail, line, col)
        scope.symbols[name] = symbol
        self.names.append((line, col, name, symbol))

    def _use(self, name, line, col, scope):
        symbol = scope.lookup(name)
        if symbol is not None or name in self.builtins:
            self.names.append((line, col, name, symbol))
            return
        visible = set(self.builtins)
        cur = scope
        while cur is not None:
            visible.update(cur.symbols)
            cur = cur.parent
        near = Evaluator._suggest(name, sorted(visible))
        error = ZdlSyntaxError(f"'{name}' is not defined", line, col,
                               hint=f"did you mean '{near}'?" if near else None)
        error.attach(self.filename, self.source)
        self.errors.append(error)

    def _pattern_names(self, pattern):
        """Desenin bağladığı isimler: [(isim, satır, sütun)]."""
        if isinstance(pattern, ast.BindPattern):
            return [(pattern.name, pattern.line, pattern.col)]
        children = []
        if isinstance(pattern, ast.ListPattern):
            children = pattern.elements
        elif isinstance(pattern, ast.DictPattern):
            children = [p for _, p in pattern.entries]
        elif isinstance(pattern, ast.OrPattern):
            children = pattern.patterns
        names = [item for child in children for item in self._pattern_names(child)]
        if isinstance(pattern, ast.ListPattern) and pattern.rest_name:
            names.append((pattern.rest_name,
                          *self._find(pattern.rest_name, pattern.line, pattern.col, "*")))
        return names

    def _hoist(self, stmt, scope):
        """Deyimin bulunduğu kapsama eklediği isimler."""
        at = stmt.line, stmt.col
        if isinstance(stmt, (ast.LetStmt, ast.VarStmt)):
            kind = "let" if isinstance(stmt, ast.LetStmt) else "var"
            self._declare(scope, stmt.name, f"{kind} {stmt.name}",
                          *self._find(stmt.name, *at, after=kind))
        elif isinstance(stmt, ast.MultiAssignStmt) and stmt.kind != "assign":
            for target in stmt.targets:
                for name, line, col in self._pattern_names(target):
                    self._declare(scope, name, f"{stmt.kind} {name}", line, col)
        elif isinstance(stmt, ast.FnDef):
            self._declare(scope, stmt.name,
                          f"fn {stmt.name}({_signature(stmt)})",
                          *self._find(stmt.name, *at, after="fn"))
        elif isinstance(stmt, ast.ClassDef):
            bases = f"({', '.join(stmt.bases)})" if stmt.bases else ""
            self._declare(scope, stmt.name, f"class {stmt.name}{bases}",
                          *self._find(stmt.name, *at, after="class"))
        elif isinstance(stmt, ast.ImportStmt):
            name = stmt.alias or stmt.module_path.split(".")[0]
            alias = f" as {stmt.alias}" if stmt.alias else ""
            self._declare(scope, name, f"import {stmt.module_path}{alias}",
                          *self._find(name, *at, after=" as " if alias else "import"))
        elif isinstance(stmt, ast.FromImportStmt):
            for name, alias in stmt.items:
                self._declare(scope, alias or name,
                              f"from {stmt.module_path} import {name}",
                              *self._find(alias or name, *at, after="import"))

    # ---------- gezinti ----------

    def _block(self, stmts, parent, names=(), exprs=(), region=None):
        """Yeni kapsam açar. `names`: [(isim, ayrıntı, satır, sütun)]."""
        scope = Scope(parent, *(region or self._block_region(stmts[0])))
        self.scopes.append(scope)
        for item in names:
            self._declare(scope, *item)
        for stmt in stmts:
            self._hoist(stmt, scope)
        for node in (*exprs, *stmts):
            self._visit(node, scope)

    def _function(self, node, scope):
        params = node.params + [name for name in (node.rest, node.kwrest) if name]
        defaults = list(node.defaults.values())
        names = [(p, f"parametre {p}", *self._find(p, node.line, node.col, "("))
                 for p in params]
        if isinstance(node, ast.Lambda):
            line = node.line
            self._block([], scope, names, [*defaults, node.body], (line, line, 0))
            return
        if node.is_classmethod and "cls" not in params:
            names.append(("cls", "parametre cls", node.line, node.col))
        self._block(node.body, scope, names, defaults)

    def _comprehension(self, node, exprs, scope):
        """Her `for` kendinden sonrakilerin göreceği bir kapsam açar."""
        for var, iterable in node.generators:
            self._visit(iterable, scope)
            scope = Scope(scope, node.line, node.line, 0)
            self.scopes.append(scope)
            for name in var if isinstance(var, list) else [var]:
                self._declare(scope, name, f"var {name}",
                              *self._find(name, node.line, node.col, "for "))
        for expr in exprs:
            self._visit(expr, scope)

    def _class(self, node, scope):
        for base in node.bases:
            self._use(base, *self._find(base, node.line, node.col, "("), scope)
        # Sınıf alanları kapsama girmez: metotlar onlara `self.` / `Sınıf.` ile ulaşır
        for stmt in node.body:
            if isinstance(stmt, ast.PropertyDef):
                own = ("self", "parametre self", stmt.line, stmt.col)
                if stmt.getter:
                    self._block(stmt.getter, scope, [own])
                if stmt.setter:
                    self._block(stmt.setter, scope, [own] + [
                        (p, f"parametre {p}", *self._find(p, stmt.line, stmt.col, "set("))
                        for p in stmt.setter_params])
            else:
                self._visit(stmt, scope)

    def _visit(self, node, scope):
        if isinstance(node, (list, tuple)):
            for item in node:
                self._visit(item, scope)
        if not isinstance(node, ast.Node):
            return
        if isinstance(node, ast.Ident):
            self._use(node.name, node.line, node.col, scope)
        elif isinstance(node, ast.ClassPattern):
            self._use(node.name, node.line, node.col, scope)
        elif isinstance(node, (ast.AssignStmt, ast.AugAssignStmt)):
            self._use(node.name, node.line, node.col, scope)
            self._visit(node.value, scope)
        elif isinstance(node, ast.MultiAssignStmt):
            if node.kind == "assign":
                for target in node.targets:
                    for item in self._pattern_names(target):
                        self._use(*item, scope)
            self._visit(node.value, scope)
        elif isinstance(node, (ast.FnDef, ast.Lambda)):
            self._visit(getattr(node, "decorators", None), scope)
            self._function(node, scope)
        elif isinstance(node, ast.ClassDef):
            self._visit(node.decorators, scope)
            self._class(node, scope)
        elif isinstance(node, ast.IfStmt):
            for cond, body in [(node.cond, node.body)] + node.elifs:
                self._visit(cond, scope)
                self._block(body, scope)
            if node.else_body:
                self._block(node.else_body, scope)
        elif isinstance(node, ast.WhileStmt):
            self._visit(node.cond, scope)
            self._block(node.body, scope)
        elif isinstance(node, ast.ForStmt):
            self._visit(node.iterable, scope)
            self._block(node.body, scope, [
                (name, f"var {name}", *self._find(name, node.line, node.col, "for"))
                for name in node.vars or [node.var]])
        elif isinstance(node, ast.WithStmt):
            self._visit(node.expr, scope)
            self._block(node.body, scope, [
                (node.name, f"var {node.name}",
                 *self._find(node.name, node.line, node.col, " as "))] if node.name else [])
        elif isinstance(node, ast.MatchStmt):
            self._visit(node.value, scope)
            for case in node.cases:
                self._visit(case.pattern, scope)
                self._block(case.body, scope,
                            [(name, f"var {name}", line, col)
                             for name, line, col in self._pattern_names(case.pattern)],
                            [case.guard])
        elif isinstance(node, ast.TryStmt):
            self._block(node.try_body, scope)
            for clause in node.catches:
                at = clause.line, clause.col
                if clause.type:
                    self._use(clause.type, *self._find(clause.type, *at, "catch"), scope)
                self._block(clause.body, scope, [
                    (clause.var, f"var {clause.var}",
                     *self._find(clause.var, *at, " as "))] if clause.var else [])
            if node.finally_body:
                self._block(node.finally_body, scope)
        elif isinstance(node, ast.ListComp):
            self._comprehension(node, [node.cond, node.element], scope)
        elif isinstance(node, ast.DictComp):
            self._comprehension(node, [node.cond, node.key, node.value], scope)
        else:
            for f in fields(node):
                self._visit(getattr(node, f.name), scope)


def analyze(source, filename="<input>"):
    """(Analysis, hatalar) döner; sözdizimi hatasında Analysis yerine None."""
    try:
        program = Parser(Lexer(source).tokenize()).parse_program()
    except ZdlSyntaxError as e:
        e.attach(filename, source)
        return None, [e]
    try:
        analysis = Analysis(program, source, filename)
    except RecursionError:
        error = ZdlSyntaxError("Code is nested too deeply")
        error.attach(filename, source)
        return None, [error]
    return analysis, analysis.errors


def check_source(source, filename="<input>"):
    """Kaynağı çalıştırmadan doğrular; hata nesneleri listesi döner."""
    return analyze(source, filename)[1]
