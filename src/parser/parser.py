"""SQL 递归下降解析器.

支持的语法:
    SELECT col1, col2, ... | * | AGG(col)
    FROM table_name
    [WHERE condition [AND|OR condition ...]]
    [ORDER BY col [ASC|DESC] [, col [ASC|DESC]]]
    [LIMIT n]

    SHOW TABLES
"""

from .lexer import Lexer, TokenType
from .ast import (
    SelectStmt, ColumnRef, Literal, Star, AggCall, AggFunc,
    Condition, Op, LogicExpr, LogicOp, OrderBy, SHOW,
)


class Parser:
    def __init__(self, text: str):
        self.lex = Lexer(text)
        self.lex._tokens = self.lex.tokenize()

    def parse(self) -> SelectStmt | str:
        tok = self.lex.peek()
        if tok.type == TokenType.SHOW:
            self.lex.advance()
            self.lex.expect(TokenType.TABLES)
            self.lex.expect(TokenType.EOF)
            return SHOW
        if tok.type != TokenType.SELECT:
            raise ValueError(f"Expected SELECT or SHOW, got {tok.type}")
        return self._parse_select()

    def _parse_select(self) -> SelectStmt:
        self.lex.expect(TokenType.SELECT)
        columns = self._parse_select_list()
        self.lex.expect(TokenType.FROM)
        table_tok = self.lex.expect(TokenType.IDENT)
        table = table_tok.value

        where = None
        if self.lex.match(TokenType.WHERE):
            self.lex.advance()
            where = self._parse_expr()

        order_by: list[OrderBy] = []
        if self.lex.match(TokenType.ORDER):
            self.lex.advance()
            self.lex.expect(TokenType.BY)
            order_by = self._parse_order_list()

        limit = None
        if self.lex.match(TokenType.LIMIT):
            self.lex.advance()
            limit_tok = self.lex.expect(TokenType.NUMBER)
            limit = int(limit_tok.value)

        self.lex.expect(TokenType.EOF)
        return SelectStmt(columns=columns, table=table, where=where,
                          order_by=order_by, limit=limit)

    def _parse_select_list(self) -> list:
        items = [self._parse_select_item()]
        while self.lex.match(TokenType.COMMA):
            self.lex.advance()
            items.append(self._parse_select_item())
        return items

    def _parse_select_item(self):
        if self.lex.match(TokenType.STAR):
            self.lex.advance()
            return Star()
        if self.lex.match(TokenType.LPAREN):
            # This shouldn't happen for our simple grammar — AGG(col) not (col)
            raise ValueError("Unexpected '(' in SELECT list")
        if self.lex.peek().type in (TokenType.COUNT, TokenType.SUM, TokenType.AVG,
                                      TokenType.MAX, TokenType.MIN):
            func_tok = self.lex.advance()
            func = AggFunc[func_tok.value]
            self.lex.expect(TokenType.LPAREN)
            if self.lex.match(TokenType.STAR):
                self.lex.advance()
                arg: ColumnRef | Star = Star()
            else:
                arg = ColumnRef(self.lex.expect(TokenType.IDENT).value)
            self.lex.expect(TokenType.RPAREN)
            return AggCall(func=func, arg=arg)
        name = self.lex.expect(TokenType.IDENT).value
        return ColumnRef(name)

    def _parse_expr(self):
        left = self._parse_condition()
        while self.lex.peek().type in (TokenType.AND, TokenType.OR):
            op_tok = self.lex.advance()
            op = LogicOp.AND if op_tok.type == TokenType.AND else LogicOp.OR
            right = self._parse_condition()
            left = LogicExpr(op=op, left=left, right=right)
        return left

    def _parse_condition(self) -> Condition:
        col_tok = self.lex.expect(TokenType.IDENT)
        col = ColumnRef(col_tok.value)
        op_tok = self.lex.advance()
        op_map = {
            TokenType.EQ: Op.EQ, TokenType.NE: Op.NE,
            TokenType.LT: Op.LT, TokenType.LE: Op.LE,
            TokenType.GT: Op.GT, TokenType.GE: Op.GE,
        }
        if op_tok.type not in op_map:
            raise ValueError(f"Expected comparison operator, got {op_tok.type}")
        op = op_map[op_tok.type]
        val_tok = self.lex.advance()
        if val_tok.type == TokenType.NUMBER:
            val = float(val_tok.value) if "." in val_tok.value else int(val_tok.value)
        elif val_tok.type == TokenType.STRING:
            val = val_tok.value
        else:
            raise ValueError(f"Expected number or string, got {val_tok.type}")
        return Condition(left=col, op=op, right=Literal(val))

    def _parse_order_list(self) -> list[OrderBy]:
        items = [self._parse_order_item()]
        while self.lex.match(TokenType.COMMA):
            self.lex.advance()
            items.append(self._parse_order_item())
        return items

    def _parse_order_item(self) -> OrderBy:
        col_tok = self.lex.expect(TokenType.IDENT)
        asc = True
        if self.lex.match(TokenType.ASC):
            self.lex.advance()
        elif self.lex.match(TokenType.DESC):
            self.lex.advance()
            asc = False
        return OrderBy(col=ColumnRef(col_tok.value), asc=asc)
