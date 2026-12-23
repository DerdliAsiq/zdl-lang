from .tokens import TokenType
from . import ast_nodes as ast
from .errors import ZdlSyntaxError


class Parser:
    def __init__(self, tokens):
        self.tokens = tokens
        self.pos = 0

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

    def parse_program(self):
        stmts = []
        self.consume_newlines()
        while not self.check(TokenType.EOF):
            stmts.append(self.parse_stmt())
            self.consume_newlines()
        return ast.Program(stmts=stmts)

    def parse_stmt(self):
        tok = self.peek()
        if tok.type == TokenType.LET:
            return self.parse_let()
        if tok.type == TokenType.VAR:
            return self.parse_var()
        if tok.type == TokenType.FN and self.peek(1).type == TokenType.IDENT:
            return self.parse_fn_def()
        if tok.type == TokenType.RETURN:
            return self.parse_return()
        if tok.type == TokenType.IF:
            return self.parse_if()
        if tok.type == TokenType.WHILE:
            return self.parse_while()
        if tok.type == TokenType.FOR:
            return self.parse_for()
        if tok.type == TokenType.BREAK:
            self.advance()
            return ast.BreakStmt(line=tok.line, col=tok.col)
        if tok.type == TokenType.CONTINUE:
            self.advance()
            return ast.ContinueStmt(line=tok.line, col=tok.col)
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
        if tok.type == TokenType.IDENT and self.peek(1).type == TokenType.ASSIGN:
            return self.parse_assign()
        if (tok.type == TokenType.IDENT
                and self.peek(1).type in (TokenType.PLUS, TokenType.MINUS,
                                           TokenType.STAR, TokenType.SLASH,
                                           TokenType.FLOORDIV, TokenType.MOD,
                                           TokenType.POW)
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
            raise ZdlSyntaxError(
                "Invalid assignment target", assign_tok.line, assign_tok.col,
            )
        if (self.peek().type in (TokenType.PLUS, TokenType.MINUS,
                                  TokenType.STAR, TokenType.SLASH,
                                  TokenType.FLOORDIV, TokenType.MOD,
                                  TokenType.POW)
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

    def parse_let(self):
        tok = self.expect(TokenType.LET)
        name_tok = self.expect(TokenType.IDENT)
        self.expect(TokenType.ASSIGN)
        value = self.parse_expr()
        return ast.LetStmt(name=name_tok.value, value=value,
                           line=tok.line, col=tok.col)

    def parse_var(self):
        tok = self.expect(TokenType.VAR)
        name_tok = self.expect(TokenType.IDENT)
        self.expect(TokenType.ASSIGN)
        value = self.parse_expr()
        return ast.VarStmt(name=name_tok.value, value=value,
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
        body = self.parse_block()
        return ast.FnDef(name=name_tok.value, params=params, body=body,
                         line=tok.line, col=tok.col)

    def parse_return(self):
        tok = self.expect(TokenType.RETURN)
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
        body = self.parse_block()
        return ast.WhileStmt(cond=cond, body=body,
                             line=tok.line, col=tok.col)

    def parse_for(self):
        tok = self.expect(TokenType.FOR)
        var_tok = self.expect(TokenType.IDENT)
        self.expect(TokenType.IN)
        iterable = self.parse_expr()
        self.expect(TokenType.COLON)
        body = self.parse_block()
        return ast.ForStmt(var=var_tok.value, iterable=iterable, body=body,
                           line=tok.line, col=tok.col)

    def parse_params(self):
        params = []
        if self.check(TokenType.RPAREN):
            return params
        params.append(self.expect(TokenType.IDENT).value)
        while self.match(TokenType.COMMA):
            params.append(self.expect(TokenType.IDENT).value)
        return params

    def parse_block(self):
        self.expect(TokenType.NEWLINE)
        self.expect(TokenType.INDENT)
        stmts = []
        self.consume_newlines()
        while not self.check(TokenType.DEDENT) and not self.check(TokenType.EOF):
            stmts.append(self.parse_stmt())
            self.consume_newlines()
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
        left = self.parse_additive()
        while self.check(TokenType.PIPE):
            pipe_tok = self.advance()
            if self.check(TokenType.IDENT):
                name_tok = self.advance()
                if self.check(TokenType.LPAREN):
                    self.advance()
                    args = [left]
                    if not self.check(TokenType.RPAREN):
                        args.append(self.parse_expr())
                        while self.match(TokenType.COMMA):
                            args.append(self.parse_expr())
                    self.expect(TokenType.RPAREN)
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

    def parse_additive(self):
        left = self.parse_mult()
        while self.peek().type in (TokenType.PLUS, TokenType.MINUS):
            if self.peek(1).type == TokenType.ASSIGN:
                break
            op = self.advance()
            right = self.parse_mult()
            left = ast.BinOp(op=op.value, left=left, right=right,
                             line=op.line, col=op.col)
        return left

    def parse_mult(self):
        left = self.parse_unary()
        while self.peek().type in (
            TokenType.STAR, TokenType.SLASH,
            TokenType.FLOORDIV, TokenType.MOD,
        ):
            if self.peek(1).type == TokenType.ASSIGN:
                break
            op = self.advance()
            right = self.parse_unary()
            left = ast.BinOp(op=op.value, left=left, right=right,
                             line=op.line, col=op.col)
        return left

    def parse_unary(self):
        if self.peek().type in (TokenType.MINUS, TokenType.PLUS):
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

    def parse_postfix(self):
        expr = self.parse_primary()
        while True:
            if self.check(TokenType.LPAREN):
                tok = self.advance()
                args = []
                if not self.check(TokenType.RPAREN):
                    args.append(self.parse_expr())
                    while self.match(TokenType.COMMA):
                        args.append(self.parse_expr())
                self.expect(TokenType.RPAREN)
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
                name_tok = self.expect(TokenType.IDENT)
                if self.check(TokenType.LPAREN):
                    self.advance()
                    args = []
                    if not self.check(TokenType.RPAREN):
                        args.append(self.parse_expr())
                        while self.match(TokenType.COMMA):
                            args.append(self.parse_expr())
                    self.expect(TokenType.RPAREN)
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
            return self.parse_string_token(tok)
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

    def parse_list_literal(self):
        tok = self.expect(TokenType.LBRACKET)
        if self.check(TokenType.RBRACKET):
            self.advance()
            return ast.ListLit(elements=[], line=tok.line, col=tok.col)

        first = self.parse_expr()
        if self.check(TokenType.FOR):
            self.advance()
            var_tok = self.expect(TokenType.IDENT)
            self.expect(TokenType.IN)
            iterable = self.parse_or()
            cond = None
            if self.check(TokenType.IF):
                self.advance()
                cond = self.parse_expr()
            self.expect(TokenType.RBRACKET)
            return ast.ListComp(element=first, var=var_tok.value,
                                iterable=iterable, cond=cond,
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
        return ast.Lambda(params=params, body=body,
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

    def parse_string_token(self, tok):
        content = tok.value
        if "{" not in content:
            return ast.StrLit(value=content, line=tok.line, col=tok.col)
        parts = []
        i = 0
        n = len(content)
        buf = []
        while i < n:
            ch = content[i]
            if ch == "{":
                if i + 1 < n and content[i + 1] == "{":
                    buf.append("{")
                    i += 2
                    continue
                if buf:
                    parts.append(ast.StrLit(value="".join(buf),
                                            line=tok.line, col=tok.col))
                    buf = []
                depth = 1
                j = i + 1
                while j < n and depth > 0:
                    if content[j] == "{":
                        depth += 1
                    elif content[j] == "}":
                        depth -= 1
                    j += 1
                if depth != 0:
                    raise ZdlSyntaxError(
                        "Unclosed '{' in string", tok.line, tok.col,
                    )
                expr_src = self._unescape_for_expr(content[i + 1 : j - 1])
                from .lexer import Lexer
                sub_tokens = Lexer(expr_src).tokenize()
                sub_parser = Parser(sub_tokens)
                sub_parser.consume_newlines()
                expr = sub_parser.parse_expr()
                parts.append(expr)
                i = j
            elif ch == "}":
                if i + 1 < n and content[i + 1] == "}":
                    buf.append("}")
                    i += 2
                    continue
                raise ZdlSyntaxError(
                    "Unmatched '}' in string", tok.line, tok.col,
                )
            else:
                buf.append(ch)
                i += 1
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
        self.expect(TokenType.COLON)
        body = self.parse_block()
        return ast.ClassDef(name=name_tok.value, body=body,
                            line=tok.line, col=tok.col)

    def parse_try(self):
        tok = self.expect(TokenType.TRY)
        self.expect(TokenType.COLON)
        try_body = self.parse_block()

        catch_type = None
        catch_var = None
        catch_body = None
        if self.check(TokenType.CATCH):
            self.advance()
            if self.check(TokenType.COLON):
                self.advance()
            else:
                catch_type = self.expect(TokenType.IDENT).value
                if self.check(TokenType.AS):
                    self.advance()
                    catch_var = self.expect(TokenType.IDENT).value
                self.expect(TokenType.COLON)
            catch_body = self.parse_block()

        finally_body = None
        if self.check(TokenType.FINALLY):
            self.advance()
            self.expect(TokenType.COLON)
            finally_body = self.parse_block()

        if catch_body is None and finally_body is None:
            raise ZdlSyntaxError(
                "try requires catch or finally", tok.line, tok.col,
            )
        return ast.TryStmt(try_body=try_body, catch_type=catch_type,
                           catch_var=catch_var, catch_body=catch_body,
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

    def parse_basic_pattern(self):
        tok = self.peek()
        if tok.type == TokenType.INT:
            self.advance()
            if self.check(TokenType.DOTDOT) or self.check(TokenType.DOTDOT_EQ):
                inclusive = self.check(TokenType.DOTDOT_EQ)
                self.advance()
                stop_tok = self.expect(TokenType.INT)
                return ast.RangePattern(start=tok.value, stop=stop_tok.value,
                                        inclusive=inclusive,
                                        line=tok.line, col=tok.col)
            return ast.LiteralPattern(
                value=ast.IntLit(value=tok.value, line=tok.line, col=tok.col),
                line=tok.line, col=tok.col,
            )
        if tok.type == TokenType.FLOAT:
            self.advance()
            return ast.LiteralPattern(
                value=ast.FloatLit(value=tok.value, line=tok.line, col=tok.col),
                line=tok.line, col=tok.col,
            )
        if tok.type == TokenType.STRING:
            self.advance()
            return ast.LiteralPattern(
                value=ast.StrLit(value=tok.value, line=tok.line, col=tok.col),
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
