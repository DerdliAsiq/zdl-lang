"""ZDL soyut sözdizimi ağacının düğümleri.

`dataclass` kullanılmaz: yüzden fazla sınıfı her açılışta yeniden üretmek programı yavaşlatır."""


class Node:
    """Sınıf nitelikleri düğümün alanları ve varsayılanlarıdır; listeler her düğüme özeldir."""

    fields = ()
    _containers = ()
    line = 0
    col = 0

    def __init_subclass__(cls):
        cls.fields = tuple(name for name in vars(cls) if not name.startswith("__"))
        cls._containers = tuple((name, type(vars(cls)[name])) for name in cls.fields
                                if isinstance(vars(cls)[name], (list, dict)))

    def __init__(self, **values):
        for name, container in self._containers:
            if name not in values:
                values[name] = container()
        self.__dict__.update(values)

    def __repr__(self):
        return f"{type(self).__name__}({', '.join(f'{k}={v!r}' for k, v in vars(self).items())})"


class IntLit(Node):
    value = 0


class FloatLit(Node):
    value = 0.0


class StrLit(Node):
    value = ""


class BoolLit(Node):
    value = False


class NoneLit(Node):
    pass


class InterpolatedStr(Node):
    parts = []


class FormattedValue(Node):  # "{ifade:.2f}"
    expr = None
    spec = ""


class Ident(Node):
    name = ""


class ListLit(Node):
    elements = []


class DictLit(Node):
    entries = []  # list of (key_node, val_node)


class ListComp(Node):
    element = None
    var = ""
    iterable = None
    cond = None
    generators = []  # [(var, iterable), ...]


class BinOp(Node):
    op = None
    left = None
    right = None


class UnaryOp(Node):
    op = None
    operand = None


class Call(Node):
    callee = None
    args = []


class Spread(Node):  # çağrıda `*liste`
    value = None


class SpreadNamed(Node):  # çağrıda `**sozluk`
    value = None


class NamedArg(Node):  # çağrıda `ad=değer`
    name = ""
    value = None


class MethodCall(Node):
    target = None
    name = ""
    args = []


class Index(Node):
    target = None
    index = None


class Ternary(Node):
    cond = None
    then = None
    else_ = None


class Lambda(Node):
    params = []
    rest = None  # `*args`
    kwrest = None  # `**kwargs`
    defaults = {}  # {parametre: ifade}
    body = None


class DictComp(Node):
    key = None
    value = None
    generators = []
    cond = None


class AssertStmt(Node):
    cond = None
    message = None


class MultiAssignStmt(Node):
    targets = []  # BindPattern / ListPattern / ...
    value = None
    kind = "assign"  # "let", "var", "assign"


class ImportStmt(Node):
    module_path = ""
    alias = None


class FromImportStmt(Node):
    module_path = ""
    items = []  # [(name, alias), ...]


class SuperExpr(Node):
    pass


class LetStmt(Node):
    name = ""
    value = None


class VarStmt(Node):
    name = ""
    value = None


class AssignStmt(Node):
    name = ""
    value = None


class IndexAssignStmt(Node):
    target = None
    index = None
    value = None


class FnDef(Node):
    name = ""
    params = []
    body = []
    is_static = False
    is_classmethod = False
    rest = None  # `*args`
    kwrest = None  # `**kwargs`
    defaults = {}  # {parametre: ifade}
    decorators = []


class ReturnStmt(Node):
    value = None


class ExprStmt(Node):
    expr = None


class IfStmt(Node):
    cond = None
    body = []
    elifs = []
    else_body = None


class WhileStmt(Node):
    cond = None
    body = []


class WithStmt(Node):
    expr = None
    name = None
    body = []


class ForStmt(Node):
    var = ""
    vars = []
    iterable = None
    body = []


class BreakStmt(Node):
    pass


class ContinueStmt(Node):
    pass


class PassStmt(Node):
    pass


class Program(Node):
    stmts = []


class WildcardPattern(Node):
    pass


class BindPattern(Node):
    name = ""


class LiteralPattern(Node):
    value = None


class ClassPattern(Node):  # case Sinif():
    name = ""


class RangePattern(Node):
    start = None
    stop = None
    inclusive = False


class OrPattern(Node):
    patterns = []


class ListPattern(Node):
    elements = []
    rest_name = None


class DictPattern(Node):
    entries = []


class MatchCase(Node):
    pattern = None
    guard = None
    body = []


class MatchStmt(Node):
    value = None
    cases = []


class ThrowStmt(Node):
    value = None


class CatchClause(Node):
    type = None
    var = None
    body = []


class TryStmt(Node):
    try_body = []
    catches = []  # CatchClause
    finally_body = None


class Attr(Node):
    target = None
    name = ""


class AttrAssignStmt(Node):
    target = None
    name = ""
    value = None


class PropertyDef(Node):
    name = ""
    getter = None
    setter = None
    setter_params = []


class ClassDef(Node):
    name = ""
    bases = []
    body = []
    decorators = []


class AugAssignStmt(Node):
    name = ""
    op = ""
    value = None


class AugIndexAssignStmt(Node):
    target = None
    index = None
    op = ""
    value = None


class AugAttrAssignStmt(Node):
    target = None
    name = ""
    op = ""
    value = None


class DelStmt(Node):
    targets = []


class TupleLit(Node):
    elements = []


class Slice(Node):
    start = None
    stop = None
    step = None


class Compare(Node):
    left = None
    ops = []
    comparators = []
