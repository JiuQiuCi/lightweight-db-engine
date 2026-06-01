"""AST 节点定义 — 轻量级 SQL 子集."""

from dataclasses import dataclass, field
from enum import Enum, auto


class Op(Enum):
    EQ = auto()
    NE = auto()
    LT = auto()
    LE = auto()
    GT = auto()
    GE = auto()


class AggFunc(Enum):
    COUNT = "COUNT"
    SUM = "SUM"
    AVG = "AVG"
    MAX = "MAX"
    MIN = "MIN"


class LogicOp(Enum):
    AND = auto()
    OR = auto()


@dataclass
class ColumnRef:
    name: str


@dataclass
class Literal:
    value: object  # int | float | str


@dataclass
class Star:
    """SELECT *"""
    pass


@dataclass
class AggCall:
    func: AggFunc
    arg: ColumnRef | Star


@dataclass
class Condition:
    left: ColumnRef
    op: Op
    right: Literal


@dataclass
class LogicExpr:
    op: LogicOp
    left: "Expr"
    right: "Expr"


Expr = Condition | LogicExpr


@dataclass
class OrderBy:
    col: ColumnRef
    asc: bool = True


@dataclass
class SelectStmt:
    columns: list[ColumnRef | AggCall | Star]
    table: str
    where: Expr | None = None
    order_by: list[OrderBy] = field(default_factory=list)
    limit: int | None = None


SHOW = """SHOW_TABLES_command"""
