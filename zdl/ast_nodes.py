from dataclasses import dataclass, field
from typing import Any, Optional


@dataclass
class Node:
    line: int = 0
    col: int = 0


@dataclass
class IntLit(Node):
    value: int = 0

@dataclass
class FloatLit(Node):
    value: float = 0.0

@dataclass
class StrLit(Node):
    value: str = ""

@dataclass
class BoolLit(Node):
    value: bool = False

@dataclass
class NoneLit(Node):
    pass

@dataclass
class InterpolatedStr(Node):
    parts: list = field(default_factory=list)

@dataclass
class FormattedValue(Node):  # "{ifade:.2f}"
    expr: Node = None
    spec: str = ""

@dataclass
class Ident(Node):
    name: str = ""

@dataclass
class ListLit(Node):
    elements: list = field(default_factory=list)

@dataclass
class DictLit(Node):
    entries: list = field(default_factory=list)   # list of (key_node, val_node)

@dataclass
class ListComp(Node):
    element: Node = None
    var: str = ""
    iterable: Node = None
    cond: Optional[Node] = None
    generators: list = field(default_factory=list)  # [(var, iterable), ...]

@dataclass
class BinOp(Node):
    op: Any = None
    left: Node = None
    right: Node = None

@dataclass
class UnaryOp(Node):
    op: Any = None
    operand: Node = None

@dataclass
class Call(Node):
    callee: Node = None
    args: list = field(default_factory=list)

@dataclass
class Spread(Node):  # çağrıda `*liste`
    value: Node = None

@dataclass
class SpreadNamed(Node):  # çağrıda `**sozluk`
    value: Node = None

@dataclass
class NamedArg(Node):  # çağrıda `ad=değer`
    name: str = ""
    value: Node = None

@dataclass
class MethodCall(Node):
    target: Node = None
    name: str = ""
    args: list = field(default_factory=list)

@dataclass
class Index(Node):
    target: Node = None
    index: Node = None

@dataclass
class Ternary(Node):
    cond: Node = None
    then: Node = None
    else_: Node = None

@dataclass
class Lambda(Node):
    params: list = field(default_factory=list)
    rest: Optional[str] = None  # `*args`
    kwrest: Optional[str] = None  # `**kwargs`
    defaults: dict = field(default_factory=dict)  # {parametre: ifade}
    body: Node = None


@dataclass
class DictComp(Node):
    key: Node = None
    value: Node = None
    generators: list = field(default_factory=list)
    cond: Optional[Node] = None

@dataclass
class AssertStmt(Node):
    cond: Node = None
    message: Optional[Node] = None

@dataclass
class MultiAssignStmt(Node):
    targets: list = field(default_factory=list)  # BindPattern / ListPattern / ...
    value: Node = None
    kind: str = "assign"  # "let", "var", "assign"

@dataclass
class ImportStmt(Node):
    module_path: str = ""
    alias: Optional[str] = None

@dataclass
class FromImportStmt(Node):
    module_path: str = ""
    items: list = field(default_factory=list)  # [(name, alias), ...]

@dataclass
class SuperExpr(Node):
    pass

@dataclass
class LetStmt(Node):
    name: str = ""
    value: Node = None

@dataclass
class VarStmt(Node):
    name: str = ""
    value: Node = None

@dataclass
class AssignStmt(Node):
    name: str = ""
    value: Node = None

@dataclass
class IndexAssignStmt(Node):
    target: Node = None
    index: Node = None
    value: Node = None

@dataclass
class FnDef(Node):
    name: str = ""
    params: list = field(default_factory=list)
    body: list = field(default_factory=list)
    is_static: bool = False
    is_classmethod: bool = False
    rest: Optional[str] = None  # `*args`
    kwrest: Optional[str] = None  # `**kwargs`
    defaults: dict = field(default_factory=dict)  # {parametre: ifade}
    decorators: list = field(default_factory=list)

@dataclass
class ReturnStmt(Node):
    value: Optional[Node] = None

@dataclass
class ExprStmt(Node):
    expr: Node = None

@dataclass
class IfStmt(Node):
    cond: Node = None
    body: list = field(default_factory=list)
    elifs: list = field(default_factory=list)
    else_body: Optional[list] = None

@dataclass
class WhileStmt(Node):
    cond: Node = None
    body: list = field(default_factory=list)

@dataclass
class WithStmt(Node):
    expr: Node = None
    name: Optional[str] = None
    body: list = field(default_factory=list)

@dataclass
class ForStmt(Node):
    var: str = ""
    vars: list = field(default_factory=list)
    iterable: Node = None
    body: list = field(default_factory=list)

@dataclass
class BreakStmt(Node):
    pass

@dataclass
class ContinueStmt(Node):
    pass

@dataclass
class PassStmt(Node):
    pass

@dataclass
class Program(Node):
    stmts: list = field(default_factory=list)

@dataclass
class WildcardPattern(Node):
    pass

@dataclass
class BindPattern(Node):
    name: str = ""

@dataclass
class LiteralPattern(Node):
    value: Node = None

@dataclass
class ClassPattern(Node):  # case Sinif():
    name: str = ""

@dataclass
class RangePattern(Node):
    start: Any = None
    stop: Any = None
    inclusive: bool = False

@dataclass
class OrPattern(Node):
    patterns: list = field(default_factory=list)

@dataclass
class ListPattern(Node):
    elements: list = field(default_factory=list)
    rest_name: Optional[str] = None

@dataclass
class DictPattern(Node):
    entries: list = field(default_factory=list)


@dataclass
class MatchCase(Node):
    pattern: Node = None
    guard: Optional[Node] = None
    body: list = field(default_factory=list)

@dataclass
class MatchStmt(Node):
    value: Node = None
    cases: list = field(default_factory=list)


@dataclass
class ThrowStmt(Node):
    value: Node = None

@dataclass
class CatchClause(Node):
    type: Optional[str] = None
    var: Optional[str] = None
    body: list = field(default_factory=list)

@dataclass
class TryStmt(Node):
    try_body: list = field(default_factory=list)
    catches: list = field(default_factory=list)  # CatchClause
    finally_body: Optional[list] = None


@dataclass
class Attr(Node):
    target: Node = None
    name: str = ""


@dataclass
class AttrAssignStmt(Node):
    target: Node = None
    name: str = ""
    value: Node = None


@dataclass
class PropertyDef(Node):
    name: str = ""
    getter: Optional[list] = None
    setter: Optional[list] = None
    setter_params: list = field(default_factory=list)

@dataclass
class ClassDef(Node):
    name: str = ""
    bases: list = field(default_factory=list)
    body: list = field(default_factory=list)
    decorators: list = field(default_factory=list)


@dataclass
class AugAssignStmt(Node):
    name: str = ""
    op: str = ""
    value: Node = None

@dataclass
class AugIndexAssignStmt(Node):
    target: Node = None
    index: Node = None
    op: str = ""
    value: Node = None

@dataclass
class AugAttrAssignStmt(Node):
    target: Node = None
    name: str = ""
    op: str = ""
    value: Node = None

@dataclass
class DelStmt(Node):
    targets: list = field(default_factory=list)

@dataclass
class TupleLit(Node):
    elements: list = field(default_factory=list)

@dataclass
class Slice(Node):
    start: Optional[Node] = None
    stop: Optional[Node] = None
    step: Optional[Node] = None

@dataclass
class Compare(Node):
    left: Node = None
    ops: list = field(default_factory=list)
    comparators: list = field(default_factory=list)
