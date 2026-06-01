"""SQL 词法分析器."""

import re
from enum import Enum, auto
from dataclasses import dataclass


class TokenType(Enum):
    SELECT = auto()
    FROM = auto()
    WHERE = auto()
    AND = auto()
    OR = auto()
    ORDER = auto()
    BY = auto()
    ASC = auto()
    DESC = auto()
    LIMIT = auto()
    COUNT = auto()
    SUM = auto()
    AVG = auto()
    MAX = auto()
    MIN = auto()
    STAR = auto()
    COMMA = auto()
    LPAREN = auto()
    RPAREN = auto()
    EQ = auto()
    NE = auto()
    LT = auto()
    LE = auto()
    GT = auto()
    GE = auto()
    IDENT = auto()
    NUMBER = auto()
    STRING = auto()
    EOF = auto()
    SHOW = auto()
    TABLES = auto()
    AS = auto()


KEYWORDS = {
    "SELECT": TokenType.SELECT,
    "FROM": TokenType.FROM,
    "WHERE": TokenType.WHERE,
    "AND": TokenType.AND,
    "OR": TokenType.OR,
    "ORDER": TokenType.ORDER,
    "BY": TokenType.BY,
    "ASC": TokenType.ASC,
    "DESC": TokenType.DESC,
    "LIMIT": TokenType.LIMIT,
    "COUNT": TokenType.COUNT,
    "SUM": TokenType.SUM,
    "AVG": TokenType.AVG,
    "MAX": TokenType.MAX,
    "MIN": TokenType.MIN,
    "AS": TokenType.AS,
    "SHOW": TokenType.SHOW,
    "TABLES": TokenType.TABLES,
}


@dataclass
class Token:
    type: TokenType
    value: str
    pos: int


class Lexer:
    def __init__(self, text: str):
        self.text = text
        self.pos = 0
        self._tokens: list[Token] = []
        self._index = 0

    def tokenize(self) -> list[Token]:
        tokens = []
        while self.pos < len(self.text):
            ch = self.text[self.pos]
            if ch.isspace():
                self.pos += 1
                continue
            if ch == "--":
                while self.pos < len(self.text) and self.text[self.pos] != "\n":
                    self.pos += 1
                continue
            if ch == ",":
                tokens.append(Token(TokenType.COMMA, ",", self.pos))
                self.pos += 1
                continue
            if ch == "*":
                tokens.append(Token(TokenType.STAR, "*", self.pos))
                self.pos += 1
                continue
            if ch == "(":
                tokens.append(Token(TokenType.LPAREN, "(", self.pos))
                self.pos += 1
                continue
            if ch == ")":
                tokens.append(Token(TokenType.RPAREN, ")", self.pos))
                self.pos += 1
                continue
            if ch == "=":
                tokens.append(Token(TokenType.EQ, "=", self.pos))
                self.pos += 1
                continue
            if ch == "!":
                if self.pos + 1 < len(self.text) and self.text[self.pos + 1] == "=":
                    tokens.append(Token(TokenType.NE, "!=", self.pos))
                    self.pos += 2
                    continue
                raise ValueError(f"Unexpected '!' at {self.pos}")
            if ch == ">":
                if self.pos + 1 < len(self.text) and self.text[self.pos + 1] == "=":
                    tokens.append(Token(TokenType.GE, ">=", self.pos))
                    self.pos += 2
                else:
                    tokens.append(Token(TokenType.GT, ">", self.pos))
                    self.pos += 1
                continue
            if ch == "<":
                if self.pos + 1 < len(self.text) and self.text[self.pos + 1] == "=":
                    tokens.append(Token(TokenType.LE, "<=", self.pos))
                    self.pos += 2
                elif self.pos + 1 < len(self.text) and self.text[self.pos + 1] == ">":
                    tokens.append(Token(TokenType.NE, "<>", self.pos))
                    self.pos += 2
                else:
                    tokens.append(Token(TokenType.LT, "<", self.pos))
                    self.pos += 1
                continue
            if ch in ("'", '"'):
                quote = ch
                start = self.pos
                self.pos += 1
                val = ""
                while self.pos < len(self.text) and self.text[self.pos] != quote:
                    val += self.text[self.pos]
                    self.pos += 1
                if self.pos >= len(self.text):
                    raise ValueError(f"Unterminated string at {start}")
                self.pos += 1
                tokens.append(Token(TokenType.STRING, val, start))
                continue
            if ch.isdigit():
                start = self.pos
                val = ""
                while self.pos < len(self.text) and self.text[self.pos].isdigit():
                    val += self.text[self.pos]
                    self.pos += 1
                if self.pos < len(self.text) and self.text[self.pos] == ".":
                    val += "."
                    self.pos += 1
                    while self.pos < len(self.text) and self.text[self.pos].isdigit():
                        val += self.text[self.pos]
                        self.pos += 1
                tokens.append(Token(TokenType.NUMBER, val, start))
                continue
            if ch.isalpha() or ch == "_":
                start = self.pos
                val = ""
                while self.pos < len(self.text) and (self.text[self.pos].isalnum() or self.text[self.pos] == "_"):
                    val += self.text[self.pos]
                    self.pos += 1
                upper = val.upper()
                ttype = KEYWORDS.get(upper, TokenType.IDENT)
                tokens.append(Token(ttype, val if ttype == TokenType.IDENT else upper, start))
                continue
            raise ValueError(f"Unexpected character '{ch}' at {self.pos}")
        tokens.append(Token(TokenType.EOF, "", self.pos))
        return tokens

    def peek(self) -> Token:
        if self._index < len(self._tokens):
            return self._tokens[self._index]
        return Token(TokenType.EOF, "", self.pos)

    def advance(self) -> Token:
        tok = self.peek()
        self._index += 1
        return tok

    def expect(self, ttype: TokenType) -> Token:
        tok = self.advance()
        if tok.type != ttype:
            raise ValueError(f"Expected {ttype}, got {tok.type}('{tok.value}') at {tok.pos}")
        return tok

    def expect_peek(self, ttype: TokenType) -> Token:
        tok = self.peek()
        if tok.type != ttype:
            raise ValueError(f"Expected {ttype}, got {tok.type}('{tok.value}') at {tok.pos}")
        return tok

    def match(self, ttype: TokenType) -> bool:
        return self.peek().type == ttype
