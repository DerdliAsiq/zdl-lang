from enum import Enum, auto


class TokenType(Enum):
    # Literals
    INT = auto()
    FLOAT = auto()
    STRING = auto()
    IDENT = auto()

    # Keywords
    LET = auto()
    VAR = auto()
    FN = auto()
    IF = auto()
    ELIF = auto()
    ELSE = auto()
    WHILE = auto()
    FOR = auto()
    IN = auto()
    MATCH = auto()
    CASE = auto()
    RETURN = auto()
    BREAK = auto()
    CONTINUE = auto()
    IMPORT = auto()
    FROM = auto()
    AS = auto()
    CLASS = auto()
    DEL = auto()
    PUB = auto()
    TRUE = auto()
    FALSE = auto()
    NONE = auto()
    AND = auto()
    OR = auto()
    NOT = auto()
    TRY = auto()
    CATCH = auto()
    FINALLY = auto()
    THROW = auto()
    ASYNC = auto()
    AWAIT = auto()
    ASSERT = auto()
    WITH = auto()
    PASS = auto()
    IS = auto()
    STATIC = auto()
    PROPERTY = auto()

    # Operators
    ASSIGN = auto()
    PLUS = auto()
    MINUS = auto()
    STAR = auto()
    SLASH = auto()
    FLOORDIV = auto()
    MOD = auto()
    POW = auto()
    EQ = auto()
    NEQ = auto()
    LT = auto()
    GT = auto()
    LE = auto()
    GE = auto()
    PIPE = auto()
    BITOR = auto()
    DOT = auto()
    DOTDOT = auto()
    DOTDOT_EQ = auto()
    ARROW = auto()

    # Delimiters
    LPAREN = auto()
    RPAREN = auto()
    LBRACKET = auto()
    RBRACKET = auto()
    LBRACE = auto()
    RBRACE = auto()
    COLON = auto()
    COMMA = auto()
    AT = auto()
    BITAND = auto()
    BITXOR = auto()
    TILDE = auto()
    LSHIFT = auto()
    RSHIFT = auto()

    # Structure
    NEWLINE = auto()
    INDENT = auto()
    DEDENT = auto()
    EOF = auto()


class Token:
    __slots__ = ("type", "value", "line", "col", "quote", "raw")

    def __init__(self, type, value, line, col, quote=1, raw=False):
        self.type = type
        self.value = value
        self.line = line
        self.col = col
        self.quote = quote  # string'in açılış tırnağı sayısı (1 veya 3)
        self.raw = raw  # r"...": kaçış ve interpolation yok

    def __repr__(self):
        return f"Token({self.type.name}, {self.value!r}, {self.line}:{self.col})"


KEYWORDS = {
    "let": TokenType.LET,
    "var": TokenType.VAR,
    "fn": TokenType.FN,
    "if": TokenType.IF,
    "elif": TokenType.ELIF,
    "else": TokenType.ELSE,
    "while": TokenType.WHILE,
    "for": TokenType.FOR,
    "in": TokenType.IN,
    "match": TokenType.MATCH,
    "case": TokenType.CASE,
    "return": TokenType.RETURN,
    "break": TokenType.BREAK,
    "continue": TokenType.CONTINUE,
    "import": TokenType.IMPORT,
    "from": TokenType.FROM,
    "as": TokenType.AS,
    "class": TokenType.CLASS,
    "del": TokenType.DEL,
    "pub": TokenType.PUB,
    "true": TokenType.TRUE,
    "false": TokenType.FALSE,
    "none": TokenType.NONE,
    "and": TokenType.AND,
    "or": TokenType.OR,
    "not": TokenType.NOT,
    "try": TokenType.TRY,
    "catch": TokenType.CATCH,
    "finally": TokenType.FINALLY,
    "throw": TokenType.THROW,
    "async": TokenType.ASYNC,
    "await": TokenType.AWAIT,
    "assert": TokenType.ASSERT,
    "with": TokenType.WITH,
    "pass": TokenType.PASS,
    "is": TokenType.IS,
    "static": TokenType.STATIC,
    "property": TokenType.PROPERTY,
}