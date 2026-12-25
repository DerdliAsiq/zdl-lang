from __future__ import annotations

import re

from .tokens import TokenType, Token, KEYWORDS
from .errors import ZdlSyntaxError


_NUMBER = re.compile(
    r"0[xX][0-9a-fA-F]+(?:_[0-9a-fA-F]+)*|0[bB][01]+(?:_[01]+)*|0[oO][0-7]+(?:_[0-7]+)*"
    r"|[0-9]+(?:_[0-9]+)*(?P<float>(?:\.[0-9]+(?:_[0-9]+)*)?(?:[eE][+-]?[0-9]+)?)")


class Lexer:
    """
    ZDL Lexer — metni token akışına dönüştürür.

    Özellikler:
    - Girinti (INDENT/DEDENT) Python gibi
    - Yorumlar: # ... satır sonuna kadar
    - Pipe continuation: satır |> ile başlıyorsa veya bitiyorsa devam eder
    - Parantez içi çok satırlı ifadeler desteklenir
    - Float vs range: 3.14 → FLOAT, 3..5 → INT DOTDOT INT
    """

    def __init__(self, source: str):
        self.source = source
        self.lines = source.split("\n")
        self.tokens: list[Token] = []
        self.indent_stack = [0]
        self.paren_depth = 0
        self.line = 1

    def tokenize(self) -> list[Token]:
        lines = self.lines
        i = -1
        while i + 1 < len(lines):
            i += 1
            line = lines[i]
            lineno = i + 1
            self.line = lineno

            # Bu satır bir öncekinin devamı mı?
            is_continuation = (
                self.paren_depth > 0
                or self._last_token_is_pipe()
                or line.lstrip(" \t").startswith("|>")
            )

            if not is_continuation:
                stripped = line.lstrip(" \t")

                # Boş veya yorum satırı: atla
                if stripped == "" or stripped.startswith("#"):
                    continue

                indent_str = line[: len(line) - len(stripped)]
                if "\t" in indent_str:
                    raise ZdlSyntaxError(
                        "Tabs are not allowed for indentation; use spaces",
                        lineno, indent_str.index("\t") + 1,
                    )
                self._handle_indent(len(indent_str), lineno)

            i = self._tokenize_line(line, lineno) - 1  # çok satırlı metin satır atlatır
            lineno, line = i + 1, lines[i]

            # NEWLINE: paren içinde değilsek, pipe devam etmiyorsa, sonraki kod satırı
            # pipe ile başlamıyorsa
            if (
                self.paren_depth == 0
                and not self._last_token_is_pipe()
                and not self._next_code_line_starts_with_pipe(lines, i)
            ):
                self.tokens.append(Token(TokenType.NEWLINE, "\n", lineno, len(line) + 1))

        # Kalan girintileri kapat
        while len(self.indent_stack) > 1:
            self.indent_stack.pop()
            self.tokens.append(Token(TokenType.DEDENT, None, self.line, 1))

        self.tokens.append(Token(TokenType.EOF, None, self.line, 1))
        return self.tokens

    # ---------- yardımcılar ----------

    def _handle_indent(self, indent: int, lineno: int):
        current = self.indent_stack[-1]
        if indent > current:
            self.indent_stack.append(indent)
            self.tokens.append(Token(TokenType.INDENT, indent, lineno, 1))
        elif indent < current:
            while len(self.indent_stack) > 1 and self.indent_stack[-1] > indent:
                self.indent_stack.pop()
                self.tokens.append(Token(TokenType.DEDENT, indent, lineno, 1))
            if self.indent_stack[-1] != indent:
                raise ZdlSyntaxError("Inconsistent indentation", lineno, indent + 1)

    def _last_token_is_pipe(self) -> bool:
        return bool(self.tokens) and self.tokens[-1].type == TokenType.PIPE

    def _next_code_line_starts_with_pipe(self, lines: list[str], i: int) -> bool:
        j = i + 1
        while j < len(lines):
            stripped = lines[j].lstrip(" \t")
            if stripped == "" or stripped.startswith("#"):
                j += 1
                continue
            return stripped.startswith("|>")
        return False

    # ---------- satır tokenizasyonu ----------

    def _tokenize_line(self, line: str, lineno: int) -> int:
        """Satırı token'lara ayırır; bittiği satırın numarasını döner."""
        i = 0
        n = len(line)

        while i < n:
            ch = line[i]
            col = i + 1

            # Boşluk
            if ch in " \t":
                i += 1
                continue

            # Yorum
            if ch == "#":
                break

            # Sayı
            if ch in "0123456789":
                i = self._read_number(line, i, lineno)
                continue

            # Ham metin: r"..."
            raw = ch == "r" and line[i + 1 : i + 2] in ("'", '"')
            if raw:
                i += 1
                ch = line[i]

            # String
            if line.startswith(ch * 3, i) and ch in "\"'":
                line, lineno, i = self._read_triple(line, i, lineno, raw)
                n = len(line)
                continue
            if ch in "\"'":
                i = self._read_string(line, i, lineno, raw)
                continue

            # Tanımlayıcı / anahtar kelime
            if ch.isalpha() or ch == "_":
                i = self._read_ident(line, i, lineno)
                continue

            # Çok karakterli operatörler (uzun → kısa)
            if ch == "." and line[i : i + 3] == "..=":
                self.tokens.append(Token(TokenType.DOTDOT_EQ, "..=", lineno, col))
                i += 3
                continue
            if ch == "." and line[i : i + 2] == "..":
                self.tokens.append(Token(TokenType.DOTDOT, "..", lineno, col))
                i += 2
                continue
            if ch == "|" and line[i : i + 2] == "|>":
                self.tokens.append(Token(TokenType.PIPE, "|>", lineno, col))
                i += 2
                continue
            if ch == "=" and line[i : i + 2] == "==":
                self.tokens.append(Token(TokenType.EQ, "==", lineno, col))
                i += 2
                continue
            if ch == "!" and line[i : i + 2] == "!=":
                self.tokens.append(Token(TokenType.NEQ, "!=", lineno, col))
                i += 2
                continue
            if line[i : i + 2] in ("<<", ">>"):
                kind = TokenType.LSHIFT if ch == "<" else TokenType.RSHIFT
                self.tokens.append(Token(kind, ch * 2, lineno, col))
                i += 2
                continue
            if ch == "<" and line[i : i + 2] == "<=":
                self.tokens.append(Token(TokenType.LE, "<=", lineno, col))
                i += 2
                continue
            if ch == ">" and line[i : i + 2] == ">=":
                self.tokens.append(Token(TokenType.GE, ">=", lineno, col))
                i += 2
                continue
            if ch == "/" and line[i : i + 2] == "//":
                self.tokens.append(Token(TokenType.FLOORDIV, "//", lineno, col))
                i += 2
                continue
            if ch == "*" and line[i : i + 2] == "**":
                self.tokens.append(Token(TokenType.POW, "**", lineno, col))
                i += 2
                continue
            if ch == "-" and line[i : i + 2] == "->":
                self.tokens.append(Token(TokenType.ARROW, "->", lineno, col))
                i += 2
                continue

            # Tek karakterli token'lar
            single = {
                "=": TokenType.ASSIGN,
                "+": TokenType.PLUS,
                "-": TokenType.MINUS,
                "*": TokenType.STAR,
                "/": TokenType.SLASH,
                "%": TokenType.MOD,
                "<": TokenType.LT,
                ">": TokenType.GT,
                "|": TokenType.BITOR,
                ".": TokenType.DOT,
                "(": TokenType.LPAREN,
                ")": TokenType.RPAREN,
                "[": TokenType.LBRACKET,
                "]": TokenType.RBRACKET,
                "{": TokenType.LBRACE,
                "}": TokenType.RBRACE,
                ":": TokenType.COLON,
                ",": TokenType.COMMA,
                "@": TokenType.AT,
                "&": TokenType.BITAND,
                "^": TokenType.BITXOR,
                "~": TokenType.TILDE,
            }
            if ch in single:
                self.tokens.append(Token(single[ch], ch, lineno, col))
                if ch in "([{":
                    self.paren_depth += 1
                elif ch in ")]}":
                    self.paren_depth -= 1
                    if self.paren_depth < 0:
                        raise ZdlSyntaxError(f"Unmatched '{ch}'", lineno, col)
                i += 1
                continue

            raise ZdlSyntaxError(f"Unexpected character {ch!r}", lineno, col)

        return lineno

    def _read_number(self, line: str, i: int, lineno: int) -> int:
        m = _NUMBER.match(line, i)
        end = m.end()
        if end < len(line) and (line[end].isalnum() or line[end] == "_"):
            raise ZdlSyntaxError("Invalid number literal", lineno, i + 1)
        text = m.group().replace("_", "")
        if m.group("float"):
            token = TokenType.FLOAT, float(text)
        else:
            try:
                base = {"x": 16, "b": 2, "o": 8}.get(text[1:2].lower(), 10)
                token = TokenType.INT, int(text, base)
            except ValueError:  # Python'un int basamak sınırı
                raise ZdlSyntaxError("Number literal is too long", lineno, i + 1)
        self.tokens.append(Token(*token, lineno, i + 1))
        return end

    def _read_triple(self, line: str, i: int, lineno: int, raw: bool):
        """Çok satırlı metni okur; kapandığı (satır metni, satır no, sütun) döner."""
        quote = line[i : i + 3]
        start, parts = lineno, []
        begin = j = i + 3
        while True:
            if j >= len(line):
                parts.append(line[begin:])
                if lineno >= len(self.lines):
                    raise ZdlSyntaxError("Unterminated string", start, i + 1)
                line = self.lines[lineno]
                lineno += 1
                begin = j = 0
            elif line.startswith(quote, j):
                parts.append(line[begin:j])
                self.tokens.append(Token(TokenType.STRING, "\n".join(parts), start, i + 1, 3, raw))
                return line, lineno, j + 3
            else:
                j += 2 if line[j] == "\\" else 1

    def _read_string(self, line: str, i: int, lineno: int, raw: bool) -> int:
        quote = line[i]
        col = i + 1
        i += 1
        n = len(line)
        start = i
        while i < n and line[i] != quote:
            if line[i] == "\\":
                i += 2
            else:
                i += 1
        if i >= n:
            raise ZdlSyntaxError("Unterminated string", lineno, col)
        content = line[start:i]
        i += 1
        self.tokens.append(Token(TokenType.STRING, content, lineno, col, raw=raw))
        return i

    def _read_ident(self, line: str, i: int, lineno: int) -> int:
        start = i
        col = i + 1
        n = len(line)
        while i < n and (line[i].isalnum() or line[i] == "_"):
            i += 1
        word = line[start:i]
        ttype = KEYWORDS.get(word, TokenType.IDENT)
        self.tokens.append(Token(ttype, word, lineno, col))
        return i