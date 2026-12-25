"""ZDL kaynak biçimlendirici (girintiyi 4 boşluğa normalize eder)."""

from .errors import ZdlSyntaxError
from .lexer import Lexer
from .tokens import TokenType


_OPENERS = (TokenType.LPAREN, TokenType.LBRACKET, TokenType.LBRACE)
_CLOSERS = (TokenType.RPAREN, TokenType.RBRACKET, TokenType.RBRACE)


def _open_quotes(lines):
    """Her satırın sonunda açık kalan üçlü tırnağı (yoksa None) döner."""
    result, quote = [], None
    for line in lines:
        i = 0
        while i < len(line):
            ch = line[i]
            if quote:
                if ch == "\\":
                    i += 1
                elif line.startswith(quote, i):
                    i += len(quote) - 1
                    quote = None
            elif ch == "#":
                break
            elif ch in "\"'":
                quote = ch * 3 if line.startswith(ch * 3, i) else ch
                i += len(quote) - 1
            i += 1
        if quote and len(quote) == 1:
            quote = None  # kapanmamış tek satırlık metin: hatayı Lexer bildirir
        result.append(quote)
    return result


def _is_comment_or_blank(line):
    stripped = line.lstrip()
    return stripped == "" or stripped.startswith("#")


def _meaning(tokens):
    """Girinti genişliği ve konumlar dışında programı belirleyen her şey."""
    return [(t.type, None if t.type in (TokenType.INDENT, TokenType.DEDENT) else t.value)
            for t in tokens]


def format_source(source):
    """Biçimlendirilmiş kaynağı ve değişip değişmediğini döner."""
    raw_lines = source.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    if raw_lines and raw_lines[-1] == "":
        raw_lines.pop()
    # Sekmeleri girintide 4 boşluğa çevir ki Lexer tab yasağına takılmasın
    # Çok satırlı metnin içi programın verisidir; hiç değiştirilmez
    unclosed = _open_quotes(raw_lines)
    in_string = [False] + [quote is not None for quote in unclosed[:-1]]
    lines = []
    for line, inside in zip(raw_lines, in_string):
        if inside:
            lines.append(line)
            continue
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
        if in_string[idx - 1]:
            formatted.append(raw)
            blank_run = 0
            paren_depth += parens.get(idx, 0)
            continue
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
            new_line = raw if unclosed[idx - 1] else raw.rstrip()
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
            new_line = "    " * (len(widths) - 1) + (
                stripped if unclosed[idx - 1] else stripped.rstrip())
        formatted.append(new_line)
        paren_depth += parens.get(idx, 0)

    result = "\n".join(formatted).rstrip() + "\n"
    if _meaning(Lexer(result).tokenize()) != _meaning(tokens):
        raise ZdlSyntaxError("formatter would change the meaning of this file")
    return result, result != source
