from .tokens import KEYWORDS, Token, TokenType
from . import ast_nodes as ast
from .errors import ZdlSyntaxError


# Soldan birleşen iki operandlı işleçler; büyük sayı daha sıkı bağlanır
_PRECEDENCE = {
    TokenType.BITOR: 1, TokenType.BITXOR: 2, TokenType.BITAND: 3,
    TokenType.LSHIFT: 4, TokenType.RSHIFT: 4, TokenType.PLUS: 5, TokenType.MINUS: 5,
    TokenType.STAR: 6, TokenType.SLASH: 6, TokenType.FLOORDIV: 6, TokenType.MOD: 6,
}
_AUGMENTED = (*_PRECEDENCE, TokenType.POW)  # `x += 1` gibi
_COMPOUND = (TokenType.IF, TokenType.WHILE, TokenType.FOR, TokenType.MATCH, TokenType.TRY,
             TokenType.CLASS, TokenType.WITH, TokenType.AT)


def _split_format(text):
    """`ifade:biçim` metnini ayırır; parantez ve tırnak içindeki `:` ayırmaz."""
    depth, quote, i = 0, None, 0
    while i < len(text):
        ch = text[i]
        if quote:
            if ch == "\\":
                i += 1
            elif ch == quote:
                quote = None
        elif ch in "\"'":
            quote = ch
        elif ch in "([{":
            depth += 1
        elif ch in ")]}":
            depth -= 1
        elif ch == ":" and depth == 0:
            return text[:i], text[i + 1:]
        i += 1
    return text, None


def _literal_text(tok):
    """Derleyici kaçışları çözer; ham metnin ters bölüleri buna karşı korunur."""
    return tok.value.replace("\\", "\\\\") if tok.raw else tok.value


class Parser:
    def __init__(self, tokens):
        self.tokens = tokens
        self.pos = 0
        self._in_interpolation = False
        self._in_fn = False
        self._in_loop = False

    def peek(self, offset=0):
        i = self.pos + offset
        if i >= len(self.tokens):
            return self.tokens[-1]
        return self.tokens[i]

    def advance(self):
        tok = self.tokens[self.pos]
        if tok.type != TokenType.EOF:
            self.pos += 1
        return tok

    def check(self, ttype):
        return self.peek().type == ttype

    def match(self, ttype):
        if self.check(ttype):
            return self.advance()
        return None

    def expect(self, ttype):
        if self.check(ttype):
            return self.advance()
        tok = self.peek()
        raise ZdlSyntaxError(
            f"Expected {ttype.name}, got {tok.type.name} ({tok.value!r})",
            tok.line, tok.col,
        )

    def consume_newlines(self):
        while self.check(TokenType.NEWLINE):
            self.advance()

    def _end_stmt(self):
        """Deyim satır sonuyla biter; bloklu deyimler zaten DEDENT ile bitmiştir."""
        if (self.tokens[self.pos - 1].type not in (TokenType.DEDENT, TokenType.NEWLINE)
                and not self.check(TokenType.DEDENT)
                and not self.check(TokenType.EOF)):
            self.expect(TokenType.NEWLINE)
        self.consume_newlines()

    def parse_program(self):
        stmts = []
        self.consume_newlines()
        try:
            while not self.check(TokenType.EOF):
                stmts.append(self.parse_stmt())
                self._end_stmt()
        except RecursionError:
            tok = self.peek()
            raise ZdlSyntaxError("Code is nested too deeply",
                                 tok.line, tok.col) from None
        return ast.Program(stmts=stmts)

    def parse_stmt(self):
        tok = self.peek()
        if tok.type == TokenType.LET:
            return self.parse_let_or_var("let")
        if tok.type == TokenType.VAR:
            return self.parse_let_or_var("var")
        if tok.type == TokenType.ASSERT:
            return self.parse_assert()
        if tok.type == TokenType.IMPORT:
            return self.parse_import()
        if tok.type == TokenType.FROM:
            return self.parse_from_import()
        if tok.type == TokenType.FN and self.peek(1).type == TokenType.IDENT:
            return self.parse_fn_def()
        if tok.type == TokenType.RETURN:
            return self.parse_return()
        if tok.type == TokenType.IF:
            return self.parse_if()
        if tok.type == TokenType.WHILE:
            return self.parse_while()
        if tok.type == TokenType.WITH:
            return self.parse_with()
        if tok.type == TokenType.AT:
            return self.parse_decorated(self.parse_stmt)
        if tok.type == TokenType.FOR:
            return self.parse_for()
        if (tok.type in (TokenType.BREAK, TokenType.CONTINUE)
                and not self._in_loop):
            raise ZdlSyntaxError(f"'{tok.value}' outside loop", tok.line, tok.col)
        if tok.type == TokenType.BREAK:
            self.advance()
            return ast.BreakStmt(line=tok.line, col=tok.col)
        if tok.type == TokenType.CONTINUE:
            self.advance()
            return ast.ContinueStmt(line=tok.line, col=tok.col)
        if tok.type == TokenType.PASS:
            self.advance()
            return ast.PassStmt(line=tok.line, col=tok.col)
        if tok.type == TokenType.MATCH:
            return self.parse_match()
        if tok.type == TokenType.TRY:
            return self.parse_try()
        if tok.type == TokenType.THROW:
            return self.parse_throw()
        if tok.type == TokenType.CLASS:
            return self.parse_class()
        if tok.type == TokenType.DEL:
            return self.parse_del()
        if tok.type == TokenType.IDENT and self._looks_like_multi_assign():
            return self.parse_multi_assign()
        if tok.type == TokenType.IDENT and self.peek(1).type == TokenType.ASSIGN:
            return self.parse_assign()
        if (tok.type == TokenType.IDENT
                and self.peek(1).type in _AUGMENTED
                and self.peek(2).type == TokenType.ASSIGN):
            return self.parse_aug_assign_ident()
        expr = self.parse_expr()
        if self.check(TokenType.ASSIGN):
            assign_tok = self.advance()
            value = self.parse_expr()
            if isinstance(expr, ast.Index):
                return ast.IndexAssignStmt(
                    target=expr.target, index=expr.index,
                    value=value, line=assign_tok.line, col=assign_tok.col,
                )
            if isinstance(expr, ast.Attr):
                return ast.AttrAssignStmt(
                    target=expr.target, name=expr.name,
                    value=value, line=assign_tok.line, col=assign_tok.col,
                )
            if isinstance(expr, (ast.TupleLit, ast.ListLit)):
                targets = []
                for e in expr.elements:
                    if isinstance(e, ast.Ident):
                        targets.append(ast.BindPattern(name=e.name,
                                                       line=e.line, col=e.col))
                    else:
                        raise ZdlSyntaxError(
                            "Invalid assignment target",
                            assign_tok.line, assign_tok.col,
                        )
                return ast.MultiAssignStmt(
                    targets=targets, value=value, kind="assign",
                    line=assign_tok.line, col=assign_tok.col,
                )
            raise ZdlSyntaxError(
                "Invalid assignment target", assign_tok.line, assign_tok.col,
            )
        if (self.peek().type in _AUGMENTED
                and self.peek(1).type == TokenType.ASSIGN):
            op_tok = self.advance()
            self.advance()
            value = self.parse_expr()
            op = op_tok.value + "="
            if isinstance(expr, ast.Index):
                return ast.AugIndexAssignStmt(
                    target=expr.target, index=expr.index,
                    op=op, value=value,
                    line=op_tok.line, col=op_tok.col,
                )
            if isinstance(expr, ast.Attr):
                return ast.AugAttrAssignStmt(
                    target=expr.target, name=expr.name,
                    op=op, value=value,
                    line=op_tok.line, col=op_tok.col,
                )
            raise ZdlSyntaxError(
                "Invalid augmented assignment target",
                op_tok.line, op_tok.col,
            )
        return ast.ExprStmt(expr=expr, line=tok.line, col=tok.col)

    def _looks_like_multi_assign(self):
        j = 1
        while True:
            t = self.peek(j)
            if t.type == TokenType.ASSIGN:
                return True
            if t.type != TokenType.COMMA:
                return False
            j += 1
            if self.peek(j).type in (TokenType.LPAREN, TokenType.LBRACKET):
                depth = 1
                j += 1
                while depth > 0 and self.peek(j).type != TokenType.EOF:
                    if self.peek(j).type in (TokenType.LPAREN, TokenType.LBRACKET):
                        depth += 1
                    elif self.peek(j).type in (TokenType.RPAREN, TokenType.RBRACKET):
                        depth -= 1
                    j += 1
            else:
                j += 1

    def _parse_assign_targets(self):
        targets = [self.parse_pattern()]
        while self.match(TokenType.COMMA):
            targets.append(self.parse_pattern())
        return targets

    def _parse_assign_rhs(self):
        first = self.parse_expr()
        if not self.check(TokenType.COMMA):
            return first
        elements = [first]
        while self.match(TokenType.COMMA):
            if (self.check(TokenType.NEWLINE) or self.check(TokenType.EOF)
                    or self.check(TokenType.DEDENT)):
                break
            elements.append(self.parse_expr())
        return ast.TupleLit(elements=elements, line=first.line, col=first.col)

    def parse_let_or_var(self, kind):
        tok = self.expect(TokenType.LET if kind == "let" else TokenType.VAR)
        targets = self._parse_assign_targets()
        self.expect(TokenType.ASSIGN)
        value = self._parse_assign_rhs()
        if len(targets) == 1 and isinstance(targets[0], ast.BindPattern):
            stmt_cls = ast.LetStmt if kind == "let" else ast.VarStmt
            return stmt_cls(name=targets[0].name, value=value,
                            line=tok.line, col=tok.col)
        return ast.MultiAssignStmt(targets=targets, value=value, kind=kind,
                                   line=tok.line, col=tok.col)

    def parse_multi_assign(self):
        tok = self.peek()
        targets = self._parse_assign_targets()
        self.expect(TokenType.ASSIGN)
        value = self._parse_assign_rhs()
        return ast.MultiAssignStmt(targets=targets, value=value, kind="assign",
                                   line=tok.line, col=tok.col)

    def parse_assert(self):
        tok = self.expect(TokenType.ASSERT)
        cond = self.parse_expr()
        message = None
        if self.match(TokenType.COMMA):
            message = self.parse_expr()
        return ast.AssertStmt(cond=cond, message=message,
                              line=tok.line, col=tok.col)

    def _parse_module_path(self):
        parts = [self.expect(TokenType.IDENT).value]
        while self.match(TokenType.DOT):
            parts.append(self.expect(TokenType.IDENT).value)
        return ".".join(parts)

    def parse_import(self):
        tok = self.expect(TokenType.IMPORT)
        path = self._parse_module_path()
        alias = None
        if self.match(TokenType.AS):
            alias = self.expect(TokenType.IDENT).value
        return ast.ImportStmt(module_path=path, alias=alias,
                              line=tok.line, col=tok.col)

    def parse_from_import(self):
        tok = self.expect(TokenType.FROM)
        path = self._parse_module_path()
        self.expect(TokenType.IMPORT)
        items = []
        while True:
            name = self.expect(TokenType.IDENT).value
            alias = None
            if self.match(TokenType.AS):
                alias = self.expect(TokenType.IDENT).value
            items.append((name, alias))
            if not self.match(TokenType.COMMA):
                break
        return ast.FromImportStmt(module_path=path, items=items,
                                  line=tok.line, col=tok.col)

    def parse_assign(self):
        name_tok = self.expect(TokenType.IDENT)
        self.expect(TokenType.ASSIGN)
        value = self.parse_expr()
        return ast.AssignStmt(name=name_tok.value, value=value,
                              line=name_tok.line, col=name_tok.col)

    def parse_aug_assign_ident(self):
        name_tok = self.expect(TokenType.IDENT)
        op_tok = self.advance()
        self.expect(TokenType.ASSIGN)
        value = self.parse_expr()
        return ast.AugAssignStmt(name=name_tok.value,
                                 op=op_tok.value + "=",
                                 value=value,
                                 line=name_tok.line, col=name_tok.col)

    def parse_del(self):
        tok = self.expect(TokenType.DEL)
        targets = [self.parse_expr()]
        while self.match(TokenType.COMMA):
            if self.check(TokenType.NEWLINE) or self.check(TokenType.EOF):
                break
            targets.append(self.parse_expr())
        return ast.DelStmt(targets=targets, line=tok.line, col=tok.col)

    def parse_fn_def(self):
        tok = self.expect(TokenType.FN)
        name_tok = self.expect(TokenType.IDENT)
        self.expect(TokenType.LPAREN)
        params = self.parse_params()
        self.expect(TokenType.RPAREN)
        self.expect(TokenType.COLON)
        body = self._parse_fn_block()
        return ast.FnDef(name=name_tok.value, **params, body=body,
                         line=tok.line, col=tok.col)

    def parse_return(self):
        tok = self.expect(TokenType.RETURN)
        if not self._in_fn:
            raise ZdlSyntaxError("'return' outside function", tok.line, tok.col)
        if (self.check(TokenType.NEWLINE)
                or self.check(TokenType.DEDENT)
                or self.check(TokenType.EOF)):
            return ast.ReturnStmt(value=None, line=tok.line, col=tok.col)
        value = self.parse_expr()
        return ast.ReturnStmt(value=value, line=tok.line, col=tok.col)

    def parse_if(self):
        tok = self.expect(TokenType.IF)
        cond = self.parse_expr()
        self.expect(TokenType.COLON)
        body = self.parse_block()
        elifs = []
        while self.check(TokenType.ELIF):
            self.advance()
            elif_cond = self.parse_expr()
            self.expect(TokenType.COLON)
            elif_body = self.parse_block()
            elifs.append((elif_cond, elif_body))
        else_body = None
        if self.check(TokenType.ELSE):
            self.advance()
            self.expect(TokenType.COLON)
            else_body = self.parse_block()
        return ast.IfStmt(cond=cond, body=body, elifs=elifs,
                          else_body=else_body, line=tok.line, col=tok.col)

    def parse_while(self):
        tok = self.expect(TokenType.WHILE)
        cond = self.parse_expr()
        self.expect(TokenType.COLON)
        body = self._parse_loop_block()
        return ast.WhileStmt(cond=cond, body=body,
                             line=tok.line, col=tok.col)

    def parse_with(self):
        tok = self.expect(TokenType.WITH)
        expr = self.parse_expr()
        name = self.expect(TokenType.IDENT).value if self.match(TokenType.AS) else None
        self.expect(TokenType.COLON)
        body = self.parse_block()
        return ast.WithStmt(expr=expr, name=name, body=body,
                            line=tok.line, col=tok.col)

    def parse_decorated(self, parse_target):
        decorators = []
        while self.check(TokenType.AT):
            tok = self.advance()
            expr = self.parse_postfix()
            if not isinstance(expr, (ast.Ident, ast.Attr, ast.Call, ast.MethodCall)):
                raise ZdlSyntaxError("Decorator must be a name or a call",
                                     tok.line, tok.col)
            decorators.append(expr)
            self.expect(TokenType.NEWLINE)
        target = parse_target()
        if not isinstance(target, (ast.FnDef, ast.ClassDef)):
            raise ZdlSyntaxError("Decorator must be followed by 'fn' or 'class'",
                                 tok.line, tok.col)
        target.decorators = decorators
        return target

    def parse_for(self):
        tok = self.expect(TokenType.FOR)
        vars_ = [self.expect(TokenType.IDENT).value]
        while self.match(TokenType.COMMA):
            vars_.append(self.expect(TokenType.IDENT).value)
        self.expect(TokenType.IN)
        iterable = self.parse_expr()
        self.expect(TokenType.COLON)
        body = self._parse_loop_block()
        return ast.ForStmt(var=vars_[0], vars=vars_, iterable=iterable,
                           body=body, line=tok.line, col=tok.col)

    def parse_params(self):
        """Parametreleri FnDef / Lambda alanları olarak döner; sıra: a, b=1, *args, **kwargs."""
        params, defaults, stars = [], {}, {}
        while not (self.check(TokenType.RPAREN) and not params):
            star = self.match(TokenType.POW) or self.match(TokenType.STAR)
            tok = self.expect(TokenType.IDENT)
            if tok.value in params or tok.value in stars.values():
                raise ZdlSyntaxError(f"Duplicate parameter '{tok.value}'", tok.line, tok.col)
            if star:
                stars["rest" if star.type == TokenType.STAR else "kwrest"] = tok.value
                if star.type == TokenType.STAR and self.check(TokenType.COMMA) \
                        and self.peek(1).type == TokenType.POW:
                    self.advance()
                    continue
                break
            params.append(tok.value)
            if self.match(TokenType.ASSIGN):
                defaults[tok.value] = self.parse_expr()
            elif defaults:
                raise ZdlSyntaxError(
                    f"Parameter '{tok.value}' without a default follows one with a default",
                    tok.line, tok.col)
            if not self.match(TokenType.COMMA):
                break
        return {"params": params, "defaults": defaults, **stars}

    def _parse_fn_block(self):
        saved = self._in_fn, self._in_loop
        self._in_fn, self._in_loop = True, False
        body = self.parse_block()
        self._in_fn, self._in_loop = saved
        return body

    def _parse_loop_block(self):
        saved, self._in_loop = self._in_loop, True
        body = self.parse_block()
        self._in_loop = saved
        return body

    def _parse_inline(self, parse):
        """`if x: print(x)`: iki noktadan sonra aynı satırdaki tek basit deyim."""
        tok = self.peek()
        if tok.type in _COMPOUND or (
                tok.type == TokenType.FN and self.peek(1).type == TokenType.IDENT):
            raise ZdlSyntaxError("A block statement must start on its own line",
                                 tok.line, tok.col)
        stmt = parse()
        self.expect(TokenType.NEWLINE)
        return [stmt]

    def parse_block(self):
        if not self.check(TokenType.NEWLINE):
            return self._parse_inline(self.parse_stmt)
        self.expect(TokenType.NEWLINE)
        self.expect(TokenType.INDENT)
        stmts = []
        self.consume_newlines()
        while not self.check(TokenType.DEDENT) and not self.check(TokenType.EOF):
            stmts.append(self.parse_stmt())
            self._end_stmt()
        self.expect(TokenType.DEDENT)
        return stmts

    def parse_expr(self):
        return self.parse_ternary()

    def parse_ternary(self):
        expr = self.parse_or()
        if self.check(TokenType.IF):
            tok = self.advance()
            cond = self.parse_or()
            self.expect(TokenType.ELSE)
            else_expr = self.parse_ternary()
            return ast.Ternary(cond=cond, then=expr, else_=else_expr,
                               line=tok.line, col=tok.col)
        return expr

    def parse_or(self):
        left = self.parse_and()
        while self.check(TokenType.OR):
            op = self.advance()
            right = self.parse_and()
            left = ast.BinOp(op="or", left=left, right=right,
                             line=op.line, col=op.col)
        return left

    def parse_and(self):
        left = self.parse_not()
        while self.check(TokenType.AND):
            op = self.advance()
            right = self.parse_not()
            left = ast.BinOp(op="and", left=left, right=right,
                             line=op.line, col=op.col)
        return left

    def parse_not(self):
        if self.check(TokenType.NOT):
            op = self.advance()
            operand = self.parse_not()
            return ast.UnaryOp(op="not", operand=operand,
                               line=op.line, col=op.col)
        return self.parse_comparison()

    def parse_comparison(self):
        left = self.parse_range()
        ops = []
        comparators = []
        first_op_tok = None
        while True:
            tok = self.peek()
            if tok.type in (TokenType.EQ, TokenType.NEQ,
                            TokenType.LT, TokenType.GT,
                            TokenType.LE, TokenType.GE):
                self.advance()
                if first_op_tok is None:
                    first_op_tok = tok
                ops.append(tok.value)
                comparators.append(self.parse_range())
            elif tok.type == TokenType.IN:
                self.advance()
                if first_op_tok is None:
                    first_op_tok = tok
                ops.append("in")
                comparators.append(self.parse_range())
            elif tok.type == TokenType.IS:
                self.advance()
                if first_op_tok is None:
                    first_op_tok = tok
                ops.append("is not" if self.match(TokenType.NOT) else "is")
                comparators.append(self.parse_range())
            elif tok.type == TokenType.NOT and self.peek(1).type == TokenType.IN:
                self.advance()
                self.advance()
                if first_op_tok is None:
                    first_op_tok = tok
                ops.append("not in")
                comparators.append(self.parse_range())
            else:
                break
        if not ops:
            return left
        if len(ops) == 1:
            return ast.BinOp(op=ops[0], left=left, right=comparators[0],
                             line=first_op_tok.line, col=first_op_tok.col)
        return ast.Compare(left=left, ops=ops, comparators=comparators,
                           line=first_op_tok.line, col=first_op_tok.col)

    def parse_range(self):
        left = self.parse_pipe()
        if self.check(TokenType.DOTDOT):
            op = self.advance()
            right = self.parse_pipe()
            return ast.BinOp(op="..", left=left, right=right,
                             line=op.line, col=op.col)
        if self.check(TokenType.DOTDOT_EQ):
            op = self.advance()
            right = self.parse_pipe()
            return ast.BinOp(op="..=", left=left, right=right,
                             line=op.line, col=op.col)
        return left

    def parse_pipe(self):
        left = self.parse_binary()
        while self.check(TokenType.PIPE):
            pipe_tok = self.advance()
            if self.check(TokenType.IDENT):
                name_tok = self.advance()
                if self.check(TokenType.LPAREN):
                    self.advance()
                    args = [left] + self._parse_args()
                    left = ast.Call(
                        callee=ast.Ident(name=name_tok.value,
                                         line=name_tok.line, col=name_tok.col),
                        args=args,
                        line=pipe_tok.line, col=pipe_tok.col,
                    )
                else:
                    left = ast.Call(
                        callee=ast.Ident(name=name_tok.value,
                                         line=name_tok.line, col=name_tok.col),
                        args=[left],
                        line=pipe_tok.line, col=pipe_tok.col,
                    )
            else:
                raise ZdlSyntaxError(
                    "Pipe RHS must be a function call or name",
                    pipe_tok.line, pipe_tok.col,
                )
        return left

    def parse_binary(self, least=1):
        left = self.parse_unary()
        while True:
            op = self.peek()
            level = _PRECEDENCE.get(op.type, 0)
            if level < least or self.peek(1).type == TokenType.ASSIGN:
                return left
            self.advance()
            left = ast.BinOp(op=op.value, left=left, right=self.parse_binary(level + 1),
                             line=op.line, col=op.col)

    def parse_unary(self):
        if self.peek().type in (TokenType.MINUS, TokenType.PLUS, TokenType.TILDE):
            op = self.advance()
            operand = self.parse_unary()
            return ast.UnaryOp(op=op.value, operand=operand,
                               line=op.line, col=op.col)
        return self.parse_power()

    def parse_power(self):
        base = self.parse_postfix()
        if self.check(TokenType.POW) and self.peek(1).type != TokenType.ASSIGN:
            op = self.advance()
            exp = self.parse_unary()
            return ast.BinOp(op="**", left=base, right=exp,
                             line=op.line, col=op.col)
        return base

    def _parse_args(self):
        """`(` sonrasındaki çağrı argümanlarını `)` dahil okur."""
        args = []
        named = set()
        while not (self.check(TokenType.RPAREN) and not args):
            tok = self.peek()
            at = {"line": tok.line, "col": tok.col}
            if self.match(TokenType.POW):
                named.add("**")
                args.append(ast.SpreadNamed(value=self.parse_expr(), **at))
            elif tok.type == TokenType.IDENT and self.peek(1).type == TokenType.ASSIGN:
                if tok.value in named:
                    raise ZdlSyntaxError(f"Repeated named argument '{tok.value}'", **at)
                named.add(tok.value)
                self.advance()
                self.advance()
                args.append(ast.NamedArg(name=tok.value, value=self.parse_expr(), **at))
            elif named:
                raise ZdlSyntaxError("Positional argument follows named argument", **at)
            elif self.match(TokenType.STAR):
                args.append(ast.Spread(value=self.parse_expr(), **at))
            else:
                args.append(self.parse_expr())
            if not self.match(TokenType.COMMA):
                break
        self.expect(TokenType.RPAREN)
        return args

    def parse_postfix(self):
        expr = self.parse_primary()
        while True:
            if self.check(TokenType.LPAREN):
                tok = self.advance()
                args = self._parse_args()
                expr = ast.Call(callee=expr, args=args,
                                line=tok.line, col=tok.col)
            elif self.check(TokenType.LBRACKET):
                tok = self.advance()
                if self.check(TokenType.COLON):
                    start = None
                    self.advance()
                    if self.check(TokenType.COLON) or self.check(TokenType.RBRACKET):
                        stop = None
                    else:
                        stop = self.parse_expr()
                    if self.check(TokenType.COLON):
                        self.advance()
                        if self.check(TokenType.RBRACKET):
                            step = None
                        else:
                            step = self.parse_expr()
                    else:
                        step = None
                    self.expect(TokenType.RBRACKET)
                    index = ast.Slice(start=start, stop=stop, step=step,
                                      line=tok.line, col=tok.col)
                else:
                    first = self.parse_expr()
                    if self.check(TokenType.COLON):
                        self.advance()
                        start = first
                        if self.check(TokenType.COLON) or self.check(TokenType.RBRACKET):
                            stop = None
                        else:
                            stop = self.parse_expr()
                        if self.check(TokenType.COLON):
                            self.advance()
                            if self.check(TokenType.RBRACKET):
                                step = None
                            else:
                                step = self.parse_expr()
                        else:
                            step = None
                        self.expect(TokenType.RBRACKET)
                        index = ast.Slice(start=start, stop=stop, step=step,
                                          line=tok.line, col=tok.col)
                    else:
                        self.expect(TokenType.RBRACKET)
                        index = first
                expr = ast.Index(target=expr, index=index,
                                 line=tok.line, col=tok.col)
            elif self.check(TokenType.DOT):
                dot = self.advance()
                # Noktadan sonra anahtar kelime de isimdir: `regex.match(...)`
                name_tok = (self.advance() if self.peek().value in KEYWORDS
                            and not self.check(TokenType.STRING) else self.expect(TokenType.IDENT))
                if self.check(TokenType.LPAREN):
                    self.advance()
                    args = self._parse_args()
                    expr = ast.MethodCall(target=expr, name=name_tok.value,
                                          args=args, line=dot.line, col=dot.col)
                else:
                    expr = ast.Attr(target=expr, name=name_tok.value,
                                    line=dot.line, col=dot.col)
            else:
                break
        return expr

    def parse_primary(self):
        tok = self.peek()
        if tok.type == TokenType.INT:
            self.advance()
            return ast.IntLit(value=tok.value, line=tok.line, col=tok.col)
        if tok.type == TokenType.FLOAT:
            self.advance()
            return ast.FloatLit(value=tok.value, line=tok.line, col=tok.col)
        if tok.type == TokenType.STRING:
            self.advance()
            return self.parse_string_token(
                tok, allow_interpolation=not self._in_interpolation,
            )
        if tok.type == TokenType.TRUE:
            self.advance()
            return ast.BoolLit(value=True, line=tok.line, col=tok.col)
        if tok.type == TokenType.FALSE:
            self.advance()
            return ast.BoolLit(value=False, line=tok.line, col=tok.col)
        if tok.type == TokenType.NONE:
            self.advance()
            return ast.NoneLit(line=tok.line, col=tok.col)
        if tok.type == TokenType.IDENT:
            if tok.value == "super" and self.peek(1).type == TokenType.LPAREN:
                self.advance()
                self.expect(TokenType.LPAREN)
                self.expect(TokenType.RPAREN)
                return ast.SuperExpr(line=tok.line, col=tok.col)
            self.advance()
            return ast.Ident(name=tok.value, line=tok.line, col=tok.col)
        if tok.type == TokenType.LPAREN:
            self.advance()
            if self.check(TokenType.RPAREN):
                self.advance()
                return ast.TupleLit(elements=[], line=tok.line, col=tok.col)
            first = self.parse_expr()
            if self.check(TokenType.COMMA):
                elements = [first]
                while self.match(TokenType.COMMA):
                    if self.check(TokenType.RPAREN):
                        break
                    elements.append(self.parse_expr())
                self.expect(TokenType.RPAREN)
                return ast.TupleLit(elements=elements, line=tok.line, col=tok.col)
            self.expect(TokenType.RPAREN)
            return first
        if tok.type == TokenType.LBRACKET:
            return self.parse_list_literal()
        if tok.type == TokenType.LBRACE:
            return self.parse_dict_literal()
        if tok.type == TokenType.FN:
            return self.parse_lambda()
        raise ZdlSyntaxError(
            f"Unexpected token {tok.type.name} ({tok.value!r})",
            tok.line, tok.col,
        )

    def _parse_comprehension_clauses(self):
        generators = []
        while self.match(TokenType.FOR):
            vars_ = [self.expect(TokenType.IDENT).value]
            while self.match(TokenType.COMMA):
                vars_.append(self.expect(TokenType.IDENT).value)
            self.expect(TokenType.IN)
            iterable = self.parse_or()
            generators.append((vars_[0] if len(vars_) == 1 else vars_, iterable))
        cond = None
        if self.match(TokenType.IF):
            cond = self.parse_expr()
        return generators, cond

    def parse_list_literal(self):
        tok = self.expect(TokenType.LBRACKET)
        if self.check(TokenType.RBRACKET):
            self.advance()
            return ast.ListLit(elements=[], line=tok.line, col=tok.col)

        first = self.parse_expr()
        if self.check(TokenType.FOR):
            generators, cond = self._parse_comprehension_clauses()
            self.expect(TokenType.RBRACKET)
            return ast.ListComp(element=first, var=generators[0][0],
                                iterable=generators[0][1], cond=cond,
                                generators=generators,
                                line=tok.line, col=tok.col)

        elements = [first]
        while self.match(TokenType.COMMA):
            if self.check(TokenType.RBRACKET):
                break
            elements.append(self.parse_expr())
        self.expect(TokenType.RBRACKET)
        return ast.ListLit(elements=elements, line=tok.line, col=tok.col)

    def parse_dict_literal(self):
        tok = self.expect(TokenType.LBRACE)
        entries = []
        if not self.check(TokenType.RBRACE):
            key = self.parse_expr()
            self.expect(TokenType.COLON)
            val = self.parse_expr()
            if self.check(TokenType.FOR):
                generators, cond = self._parse_comprehension_clauses()
                self.expect(TokenType.RBRACE)
                return ast.DictComp(key=key, value=val, generators=generators,
                                    cond=cond, line=tok.line, col=tok.col)
            entries.append((key, val))
            while self.match(TokenType.COMMA):
                if self.check(TokenType.RBRACE):
                    break
                key = self.parse_expr()
                self.expect(TokenType.COLON)
                val = self.parse_expr()
                entries.append((key, val))
        self.expect(TokenType.RBRACE)
        return ast.DictLit(entries=entries, line=tok.line, col=tok.col)

    def parse_lambda(self):
        tok = self.expect(TokenType.FN)
        self.expect(TokenType.LPAREN)
        params = self.parse_params()
        self.expect(TokenType.RPAREN)
        self.expect(TokenType.COLON)
        body = self.parse_expr()
        return ast.Lambda(**params, body=body,
                          line=tok.line, col=tok.col)

    def _unescape_for_expr(self, s):
        out = []
        i = 0
        while i < len(s):
            if s[i] == "\\" and i + 1 < len(s):
                nxt = s[i + 1]
                if nxt == "n":
                    out.append("\n")
                elif nxt == "t":
                    out.append("\t")
                elif nxt in ('"', "'", "\\"):
                    out.append(nxt)
                else:
                    out.append("\\" + nxt)
                i += 2
            else:
                out.append(s[i])
                i += 1
        return "".join(out)

    @staticmethod
    def _string_position(tok, index):
        """String içeriğindeki karakterin dosyadaki (satır, sütun) konumu."""
        before = tok.value[:index]
        if "\n" not in before:
            return tok.line, tok.col + tok.quote + index
        return tok.line + before.count("\n"), index - before.rfind("\n")

    def parse_string_token(self, tok, allow_interpolation=True):
        content = _literal_text(tok)
        if tok.raw or not allow_interpolation or "{" not in content:
            return ast.StrLit(value=content, line=tok.line, col=tok.col)
        parts = []
        buf = []
        i = 0
        n = len(content)
        in_expr = False
        depth = 0
        quote = None
        expr_start = 0

        while i < n:
            ch = content[i]
            if not in_expr:
                if ch == "{" and i + 1 < n and content[i + 1] == "{":
                    buf.append("{")
                    i += 2
                    continue
                if ch == "}" and i + 1 < n and content[i + 1] == "}":
                    buf.append("}")
                    i += 2
                    continue
                if ch == "{":
                    if buf:
                        parts.append(ast.StrLit(value="".join(buf),
                                                line=tok.line, col=tok.col))
                        buf = []
                    in_expr = True
                    depth = 1
                    quote = None
                    expr_start = i + 1
                    i += 1
                    continue
                if ch == "}":
                    raise ZdlSyntaxError(
                        "Unmatched '}' in string", tok.line, tok.col,
                    )
                buf.append(ch)
                i += 1
                continue

            # İçinde bulunulan interpolasyon ifadesi
            if ch == "\\" and i + 1 < n:
                nxt = content[i + 1]
                if quote is None and nxt in ("'", '"'):
                    quote = nxt
                elif quote == nxt:
                    quote = None
                i += 2
                continue
            if quote is not None:
                if ch == quote:
                    quote = None
                i += 1
                continue
            if ch in ("'", '"'):
                quote = ch
                i += 1
                continue
            if ch == "{":
                depth += 1
                i += 1
                continue
            if ch == "}":
                depth -= 1
                if depth == 0:
                    expr_src = self._unescape_for_expr(content[expr_start:i])
                    from .lexer import Lexer
                    expr_src, spec = _split_format(expr_src)
                    line, col = self._string_position(tok, expr_start)
                    # Boşluk dolgusu, token'lara dosyadaki gerçek sütunu verir
                    sub_lexer = Lexer("")
                    sub_lexer._tokenize_line(" " * (col - 1) + expr_src, line)
                    sub_parser = Parser(sub_lexer.tokens + [
                        Token(TokenType.EOF, None, line, col + len(expr_src))])
                    sub_parser._in_interpolation = True
                    expr = sub_parser.parse_expr()
                    sub_parser.expect(TokenType.EOF)
                    if spec is not None:
                        expr = ast.FormattedValue(expr=expr, spec=spec, line=line, col=col)
                    parts.append(expr)
                    in_expr = False
                    i += 1
                    continue
                i += 1
                continue
            i += 1

        if in_expr:
            raise ZdlSyntaxError("Unclosed '{' in string", tok.line, tok.col)
        if buf:
            parts.append(ast.StrLit(value="".join(buf),
                                    line=tok.line, col=tok.col))
        if len(parts) == 1 and isinstance(parts[0], ast.StrLit):
            return parts[0]
        return ast.InterpolatedStr(parts=parts, line=tok.line, col=tok.col)

    def parse_throw(self):
        tok = self.expect(TokenType.THROW)
        value = self.parse_expr()
        return ast.ThrowStmt(value=value, line=tok.line, col=tok.col)

    def parse_class(self):
        tok = self.expect(TokenType.CLASS)
        name_tok = self.expect(TokenType.IDENT)
        bases = []
        if self.match(TokenType.LPAREN):
            if not self.check(TokenType.RPAREN):
                bases.append(self.expect(TokenType.IDENT).value)
                while self.match(TokenType.COMMA):
                    bases.append(self.expect(TokenType.IDENT).value)
            self.expect(TokenType.RPAREN)
        self.expect(TokenType.COLON)
        body = self.parse_class_block()
        return ast.ClassDef(name=name_tok.value, bases=bases, body=body,
                            line=tok.line, col=tok.col)

    def parse_class_block(self):
        if not self.check(TokenType.NEWLINE):
            return self._parse_inline(self.parse_class_stmt)
        self.expect(TokenType.NEWLINE)
        self.expect(TokenType.INDENT)
        stmts = []
        self.consume_newlines()
        while not self.check(TokenType.DEDENT) and not self.check(TokenType.EOF):
            stmts.append(self.parse_class_stmt())
            self._end_stmt()
        self.expect(TokenType.DEDENT)
        return stmts

    def parse_class_stmt(self):
        if self.check(TokenType.AT):
            return self.parse_decorated(self.parse_class_stmt)
        self.match(TokenType.PUB)  # opsiyonel görünürlük (semantik yok)
        if self.check(TokenType.STATIC) and self.peek(1).type == TokenType.FN:
            self.advance()
            fn = self.parse_fn_def()
            fn.is_static = True
            return fn
        if self.check(TokenType.CLASS) and self.peek(1).type == TokenType.FN:
            self.advance()
            fn = self.parse_fn_def()
            fn.is_classmethod = True
            return fn
        if self.check(TokenType.PROPERTY):
            return self.parse_property()
        return self.parse_stmt()

    def parse_property(self):
        tok = self.expect(TokenType.PROPERTY)
        name_tok = self.expect(TokenType.IDENT)
        self.expect(TokenType.COLON)
        self.expect(TokenType.NEWLINE)
        self.expect(TokenType.INDENT)
        getter = None
        setter = None
        setter_params = []
        self.consume_newlines()
        while not self.check(TokenType.DEDENT) and not self.check(TokenType.EOF):
            cur = self.peek()
            if cur.type == TokenType.IDENT and cur.value == "get" and self.peek(1).type == TokenType.COLON:
                self.advance()
                self.advance()
                getter = self._parse_fn_block()
            elif cur.type == TokenType.IDENT and cur.value == "set" and self.peek(1).type == TokenType.LPAREN:
                self.advance()
                self.expect(TokenType.LPAREN)
                setter_params = [self.expect(TokenType.IDENT).value]
                self.expect(TokenType.RPAREN)
                self.expect(TokenType.COLON)
                setter = self._parse_fn_block()
            else:
                raise ZdlSyntaxError(
                    "Expected 'get:' or 'set(...):' in property",
                    cur.line, cur.col,
                )
            self.consume_newlines()
        self.expect(TokenType.DEDENT)
        return ast.PropertyDef(name=name_tok.value, getter=getter,
                               setter=setter, setter_params=setter_params,
                               line=tok.line, col=tok.col)

    def parse_try(self):
        tok = self.expect(TokenType.TRY)
        self.expect(TokenType.COLON)
        try_body = self.parse_block()

        catches = []
        while self.check(TokenType.CATCH):
            catch_tok = self.advance()
            if catches and catches[-1].type is None:
                raise ZdlSyntaxError("'catch' without a type must be last",
                                     catch_tok.line, catch_tok.col)
            name = self.match(TokenType.IDENT)
            var = self.expect(TokenType.IDENT) if self.match(TokenType.AS) else None
            self.expect(TokenType.COLON)
            catches.append(ast.CatchClause(
                type=name and name.value, var=var and var.value, body=self.parse_block(),
                line=catch_tok.line, col=catch_tok.col))

        finally_body = None
        if self.check(TokenType.FINALLY):
            self.advance()
            self.expect(TokenType.COLON)
            finally_body = self.parse_block()

        if not catches and finally_body is None:
            raise ZdlSyntaxError(
                "try requires catch or finally", tok.line, tok.col,
            )
        return ast.TryStmt(try_body=try_body, catches=catches,
                           finally_body=finally_body,
                           line=tok.line, col=tok.col)


    def parse_match(self):
        tok = self.expect(TokenType.MATCH)
        value = self.parse_expr()
        self.expect(TokenType.COLON)
        self.expect(TokenType.NEWLINE)
        self.expect(TokenType.INDENT)
        cases = []
        self.consume_newlines()
        while not self.check(TokenType.DEDENT) and not self.check(TokenType.EOF):
            cases.append(self.parse_case())
            self.consume_newlines()
        self.expect(TokenType.DEDENT)
        return ast.MatchStmt(value=value, cases=cases, line=tok.line, col=tok.col)

    def parse_case(self):
        tok = self.expect(TokenType.CASE)
        pattern = self.parse_pattern()
        guard = None
        if self.check(TokenType.IF):
            self.advance()
            guard = self.parse_expr()
        self.expect(TokenType.COLON)
        body = self.parse_block()
        return ast.MatchCase(pattern=pattern, guard=guard, body=body,
                             line=tok.line, col=tok.col)

    def parse_pattern(self):
        return self.parse_or_pattern()

    def parse_or_pattern(self):
        first = self.parse_basic_pattern()
        patterns = [first]
        while self.check(TokenType.BITOR):
            self.advance()
            patterns.append(self.parse_basic_pattern())
        if len(patterns) == 1:
            return first
        return ast.OrPattern(patterns=patterns, line=first.line, col=first.col)

    def _pattern_number(self):
        sign = -1 if self.match(TokenType.MINUS) else 1
        if self.check(TokenType.FLOAT):
            return sign * self.advance().value
        return sign * self.expect(TokenType.INT).value

    def parse_basic_pattern(self):
        tok = self.peek()
        if tok.type in (TokenType.INT, TokenType.FLOAT, TokenType.MINUS):
            start = self._pattern_number()
            if isinstance(start, int) and self.peek().type in (TokenType.DOTDOT,
                                                               TokenType.DOTDOT_EQ):
                inclusive = self.advance().type == TokenType.DOTDOT_EQ
                stop_tok = self.peek()
                stop = self._pattern_number()
                if not isinstance(stop, int):
                    raise ZdlSyntaxError("Range pattern needs integers",
                                         stop_tok.line, stop_tok.col)
                return ast.RangePattern(start=start, stop=stop, inclusive=inclusive,
                                        line=tok.line, col=tok.col)
            return ast.LiteralPattern(
                value=ast.FloatLit(value=start, line=tok.line, col=tok.col),
                line=tok.line, col=tok.col,
            )
        if tok.type == TokenType.STRING:
            self.advance()
            return ast.LiteralPattern(
                value=ast.StrLit(value=_literal_text(tok), line=tok.line, col=tok.col),
                line=tok.line, col=tok.col,
            )
        if tok.type == TokenType.TRUE:
            self.advance()
            return ast.LiteralPattern(
                value=ast.BoolLit(value=True, line=tok.line, col=tok.col),
                line=tok.line, col=tok.col,
            )
        if tok.type == TokenType.FALSE:
            self.advance()
            return ast.LiteralPattern(
                value=ast.BoolLit(value=False, line=tok.line, col=tok.col),
                line=tok.line, col=tok.col,
            )
        if tok.type == TokenType.NONE:
            self.advance()
            return ast.LiteralPattern(
                value=ast.NoneLit(line=tok.line, col=tok.col),
                line=tok.line, col=tok.col,
            )
        if tok.type == TokenType.IDENT:
            self.advance()
            if tok.value == "_":
                return ast.WildcardPattern(line=tok.line, col=tok.col)
            if self.match(TokenType.LPAREN):
                self.expect(TokenType.RPAREN)
                return ast.ClassPattern(name=tok.value, line=tok.line, col=tok.col)
            return ast.BindPattern(name=tok.value, line=tok.line, col=tok.col)
        if tok.type == TokenType.LBRACKET:
            return self.parse_list_pattern()
        if tok.type == TokenType.LPAREN:
            return self.parse_tuple_pattern()
        if tok.type == TokenType.LBRACE:
            return self.parse_dict_pattern()
        raise ZdlSyntaxError(
            f"Unexpected pattern token {tok.type.name} ({tok.value!r})",
            tok.line, tok.col,
        )

    def parse_list_pattern(self):
        tok = self.expect(TokenType.LBRACKET)
        elements = []
        rest_name = None
        while not self.check(TokenType.RBRACKET) and not self.check(TokenType.EOF):
            if self.check(TokenType.STAR):
                self.advance()
                name_tok = self.expect(TokenType.IDENT)
                rest_name = name_tok.value
                self.match(TokenType.COMMA)
                break
            elements.append(self.parse_pattern())
            if not self.match(TokenType.COMMA):
                break
        self.expect(TokenType.RBRACKET)
        return ast.ListPattern(elements=elements, rest_name=rest_name,
                               line=tok.line, col=tok.col)

    def parse_tuple_pattern(self):
        tok = self.expect(TokenType.LPAREN)
        if self.check(TokenType.RPAREN):
            self.advance()
            return ast.ListPattern(elements=[], rest_name=None,
                                   line=tok.line, col=tok.col)
        first = self.parse_pattern()
        if self.check(TokenType.COMMA):
            elements = [first]
            rest_name = None
            while self.match(TokenType.COMMA):
                if self.check(TokenType.RPAREN):
                    break
                if self.check(TokenType.STAR):
                    self.advance()
                    name_tok = self.expect(TokenType.IDENT)
                    rest_name = name_tok.value
                    break
                elements.append(self.parse_pattern())
            self.expect(TokenType.RPAREN)
            return ast.ListPattern(elements=elements, rest_name=rest_name,
                                   line=tok.line, col=tok.col)
        else:
            self.expect(TokenType.RPAREN)
            return first

    def parse_dict_pattern(self):
        tok = self.expect(TokenType.LBRACE)
        entries = []
        while not self.check(TokenType.RBRACE) and not self.check(TokenType.EOF):
            key_tok = self.expect(TokenType.STRING)
            self.expect(TokenType.COLON)
            val_pattern = self.parse_pattern()
            entries.append((key_tok.value, val_pattern))
            if not self.match(TokenType.COMMA):
                break
        self.expect(TokenType.RBRACE)
        return ast.DictPattern(entries=entries, line=tok.line, col=tok.col)
