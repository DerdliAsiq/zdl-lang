"""ZDL kaynak biçimlendirici (girintiyi 4 boşluğa normalize eder)."""

from .errors import ZdlSyntaxError
from .lexer import Lexer
from .tokens import TokenType


_OPENERS = (TokenType.LPAREN, TokenType.LBRACKET, TokenType.LBRACE)
_CLOSERS = (TokenType.RPAREN, TokenType.RBRACKET, TokenType.RBRACE)


def _is_comment_or_blank(line):
    stripped = line.lstrip()
    return stripped == "" or stripped.startswith("#")


def format_source(source):
    """Biçimlendirilmiş kaynağı ve değişip değişmediğini döner."""
    raw_lines = source.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    if raw_lines and raw_lines[-1] == "":
        raw_lines.pop()
    # Sekmeleri girintide 4 boşluğa çevir ki Lexer tab yasağına takılmasın
    lines = []
    for line in raw_lines:
        stripped = line.lstrip(" \t")
        indent = line[: len(line) - len(stripped)].replace("\t", "    ")
        lines.append(indent + stripped)
    normalized = "\n".join(lines) + "\n"

    from .parser import Parser
    try:
        tokens = Lexer(normalized).tokenize()
        Parser(tokens).parse_program()
    except ZdlSyntaxError as e:
        raise ZdlSyntaxError(f"cannot format invalid source: {e.msg}",
                             e.line, e.col)
    opened = {}
    closed = {}
    parens = {}  # satır başına net parantez değişimi (string/yorum içi sayılmaz)
    for tok in tokens:
        if tok.type == TokenType.INDENT:
            opened[tok.line] = tok.value
        elif tok.type == TokenType.DEDENT:
            closed[tok.line] = closed.get(tok.line, 0) + 1
        elif tok.type in _OPENERS:
            parens[tok.line] = parens.get(tok.line, 0) + 1
        elif tok.type in _CLOSERS:
            parens[tok.line] = parens.get(tok.line, 0) - 1

    widths = [0]  # açık blokların kaynaktaki girinti genişlikleri
    formatted = []
    blank_run = 0
    paren_depth = 0
    for idx, raw in enumerate(lines, 1):
        del widths[len(widths) - closed.get(idx, 0):]
        if idx in opened:
            widths.append(opened[idx])
        stripped = raw.lstrip(" \t")
        prev_line = lines[idx - 2] if idx > 1 else ""
        is_continuation = (
            paren_depth > 0
            or prev_line.rstrip().endswith("|>")
            or stripped.startswith("|>")
        )

        if stripped == "":
            blank_run += 1
            if blank_run <= 2:
                formatted.append("")
            continue
        blank_run = 0

        if is_continuation:
            new_line = raw.rstrip()
        elif stripped.startswith("#"):
            # Lexer yorumlara girinti token'ı üretmez: bloğu kendi genişliğinden bul
            nxt = next((i for i in range(idx + 1, len(lines) + 1)
                        if not _is_comment_or_blank(lines[i - 1])), None)
            if nxt and lines[nxt - 1].lstrip().startswith("|>"):
                new_line = raw.rstrip()
            else:
                levels = widths + ([opened[nxt]] if nxt in opened else [])
                width = len(raw) - len(stripped)
                level = sum(w <= width for w in levels) - 1
                new_line = "    " * level + stripped.rstrip()
        else:
            new_line = "    " * (len(widths) - 1) + stripped.rstrip()
        formatted.append(new_line)
        paren_depth += parens.get(idx, 0)

    result = "\n".join(formatted).rstrip() + "\n"
    return result, result != source
