"""查询计划器 — 决定是否使用哈希索引."""

from src.parser.ast import SelectStmt, Condition, LogicExpr, Op, LogicOp, AggCall, Star
from src.storage.hash_index import HashIndex
from typing import Any


class QueryPlanner:
    """分析查询，决定索引使用策略."""

    def __init__(self):
        self.indexes: dict[str, dict[str, HashIndex]] = {}  # table -> col -> index

    def add_index(self, table: str, col: str, index: HashIndex) -> None:
        self.indexes.setdefault(table, {})[col] = index

    def get_index(self, table: str, col: str) -> HashIndex | None:
        return self.indexes.get(table, {}).get(col)

    def find_usable_index(self, stmt: SelectStmt) -> tuple[str, Any] | None:
        """查找可用于等值查询的索引. 返回 (col_name, value) 或 None."""
        if stmt.where is None:
            return None

        def _extract_eq(expr) -> tuple[str, Any] | None:
            if isinstance(expr, Condition):
                if expr.op == Op.EQ:
                    return (expr.left.name, expr.right.value)
                return None
            # 对于 AND，只要有一边能用索引就用
            if isinstance(expr, LogicExpr) and expr.op == LogicOp.AND:
                left = _extract_eq(expr.left)
                if left:
                    return left
                return _extract_eq(expr.right)
            return None

        candidate = _extract_eq(stmt.where)
        if candidate:
            col, val = candidate
            if col in self.indexes.get(stmt.table, {}):
                return (col, val)
        return None

    def has_only_aggregate(self, stmt: SelectStmt) -> bool:
        """检查是否只有聚合函数（无普通列投影）."""
        return len(stmt.columns) > 0 and all(isinstance(c, AggCall) for c in stmt.columns)
