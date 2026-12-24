"""Çalıştırmadan statik kontrol: sözdizimi + tanımsız isim taraması."""

from dataclasses import fields, is_dataclass

from . import ast_nodes as ast
from .errors import ZdlSyntaxError
from .evaluator import Evaluator


def _walk(node, visit):
    if isinstance(node, ast.Node):
        visit(node)
    if is_dataclass(node) and not isinstance(node, type):
        for f in fields(node):
            _walk(getattr(node, f.name, None), visit)
    elif isinstance(node, (list, tuple)):
        for item in node:
            _walk(item, visit)
    elif isinstance(node, dict):
        for value in node.values():
            _walk(value, visit)


def _pattern_names(pattern):
    if isinstance(pattern, ast.BindPattern):
        return [pattern.name]
    names = []
    if isinstance(pattern, ast.ListPattern):
        for p in pattern.elements:
            names.extend(_pattern_names(p))
        if pattern.rest_name:
            names.append(pattern.rest_name)
    elif isinstance(pattern, ast.DictPattern):
        for _, p in pattern.entries:
            names.extend(_pattern_names(p))
    elif isinstance(pattern, ast.OrPattern):
        for p in pattern.patterns:
            names.extend(_pattern_names(p))
    return names


class _DeclarationCollector:
    def __init__(self):
        self.names = set(Evaluator().global_env.values)
        self.names.update({"self", "cls"})

    def collect(self, program):
        _walk(program, self._visit)
        return self.names

    def _visit(self, node):
        if isinstance(node, (ast.LetStmt, ast.VarStmt, ast.AssignStmt,
                             ast.AugAssignStmt)):
            self.names.add(node.name)
        elif isinstance(node, ast.MultiAssignStmt):
            for target in node.targets:
                self.names.update(_pattern_names(target))
        elif isinstance(node, ast.FnDef):
            self.names.add(node.name)
            self.names.update(node.params)
        elif isinstance(node, ast.Lambda):
            self.names.update(node.params)
        elif isinstance(node, ast.ClassDef):
            self.names.add(node.name)
        elif isinstance(node, ast.ForStmt):
            self.names.update(node.vars or [node.var])
        elif isinstance(node, ast.ListComp):
            self.names.add(node.var)
            for var, _ in node.generators:
                if isinstance(var, list):
                    self.names.update(var)
                else:
                    self.names.add(var)
        elif isinstance(node, ast.DictComp):
            for var, _ in node.generators:
                if isinstance(var, list):
                    self.names.update(var)
                else:
                    self.names.add(var)
        elif isinstance(node, ast.MatchCase):
            self.names.update(_pattern_names(node.pattern))
        elif isinstance(node, ast.TryStmt) and node.catch_var:
            self.names.add(node.catch_var)
        elif isinstance(node, ast.ImportStmt):
            self.names.add(node.alias or node.module_path.split(".")[0])
        elif isinstance(node, ast.FromImportStmt):
            for name, alias in node.items:
                self.names.add(alias or name)
        elif isinstance(node, ast.PropertyDef):
            self.names.update(node.setter_params)


def check_source(source, filename="<input>"):
    """Kaynağı çalıştırmadan doğrular; hata nesneleri listesi döner."""
    from .lexer import Lexer
    from .parser import Parser

    try:
        program = Parser(Lexer(source).tokenize()).parse_program()
    except ZdlSyntaxError as e:
        e.attach(filename, source)
        return [e]

    known = _DeclarationCollector().collect(program)
    errors = []
    suggest = Evaluator._suggest

    def visit(node):
        if isinstance(node, ast.Ident) and node.name not in known:
            hint = None
            near = suggest(node.name, known)
            if near:
                hint = f"did you mean '{near}'?"
            err = ZdlSyntaxError(
                f"'{node.name}' is not defined",
                node.line, node.col,
                source_line=(source.split("\n")[node.line - 1]
                             if node.line and node.line <= len(source.split("\n"))
                             else None),
                hint=hint,
            )
            errors.append(err)

    _walk(program, visit)
    return errors
