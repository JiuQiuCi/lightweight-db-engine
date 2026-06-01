"""查询执行器 — 火山模型.

执行流程:
    Scan → Filter → Project/Aggregate → Sort → Limit → Output
"""

from typing import Any, Iterator

from src.parser.ast import (
    SelectStmt, Condition, LogicExpr, AggCall, AggFunc,
    ColumnRef, Star, Op, LogicOp, OrderBy,
)
from src.storage.row_store import RowStore
from src.storage.col_store import ColStore
from src.storage.hash_index import HashIndex
from .planner import QueryPlanner


class Executor:
    def __init__(self, row_store: RowStore, col_store: ColStore | None = None):
        self.row_store = row_store
        self.col_store = col_store
        self.planner = QueryPlanner()
        self._cache: dict[str, tuple[list[str], list[dict]]] = {}

    def preload(self, table: str) -> None:
        self._cache[table] = self.row_store.load_typed(table)

    def create_index(self, table: str, col: str) -> HashIndex:
        columns, rows = self.row_store.load_typed(table)
        idx = HashIndex().build(col, rows)
        self.planner.add_index(table, col, idx)
        return idx

    def create_index_on_loaded(self, table: str, col: str, rows: list[dict]) -> HashIndex:
        idx = HashIndex().build(col, rows)
        self.planner.add_index(table, col, idx)
        return idx

    def execute(self, stmt: SelectStmt, use_col_store: bool = False,
                data: tuple[list[str], list[dict]] | None = None) -> list[dict[str, Any]]:
        if data is not None:
            all_cols, rows = data
        elif stmt.table in self._cache:
            all_cols, rows = self._cache[stmt.table]
        elif use_col_store and self.col_store and self.col_store.exists(stmt.table):
            all_cols, rows = self.col_store.read_all(stmt.table)
        else:
            all_cols, rows = self.row_store.load_typed(stmt.table)

        # Step 1: Scan (already done — rows are in memory)
        # Step 2: Filter
        if stmt.where is not None:
            # Check if we can use hash index
            idx_info = self.planner.find_usable_index(stmt)
            if idx_info:
                col, val = idx_info
                idx = self.planner.get_index(stmt.table, col)
                if idx:
                    row_ids = idx.lookup(val)
                    filtered = [rows[i] for i in row_ids if i < len(rows)]
                    # Still apply remaining conditions
                    rows = [r for r in filtered if self._eval_expr(stmt.where, r)]
                else:
                    rows = [r for r in rows if self._eval_expr(stmt.where, r)]
            else:
                rows = [r for r in rows if self._eval_expr(stmt.where, r)]

        # Step 3: Project / Aggregate
        has_agg = any(isinstance(c, AggCall) for c in stmt.columns)
        has_star = any(isinstance(c, Star) for c in stmt.columns)
        has_plain = any(isinstance(c, ColumnRef) for c in stmt.columns)

        if has_agg and not has_plain and not has_star:
            # Pure aggregate: single output row
            result = [self._eval_aggregates(stmt.columns, rows)]
        elif has_agg and (has_plain or has_star):
            # GROUP BY not supported — raise
            raise ValueError("Mixed aggregate and plain columns without GROUP BY not supported")
        else:
            # Pure projection
            if has_star:
                result = rows
            else:
                col_names = [c.name for c in stmt.columns if isinstance(c, ColumnRef)]
                result = [{c: r.get(c) for c in col_names} for r in rows]

        # Step 4: Sort
        if stmt.order_by:
            result = self._sort(result, stmt.order_by)

        # Step 5: Limit
        if stmt.limit is not None:
            result = result[:stmt.limit]

        return result

    def _sort(self, rows: list[dict], order_by: list[OrderBy]) -> list[dict]:
        for ob in reversed(order_by):
            rows.sort(key=lambda r, c=ob.col.name: _sort_key(r.get(c)), reverse=not ob.asc)
        return rows

    def _eval_expr(self, expr, row: dict[str, Any]) -> bool:
        if isinstance(expr, Condition):
            return self._eval_condition(expr, row)
        if isinstance(expr, LogicExpr):
            left = self._eval_expr(expr.left, row)
            if expr.op == LogicOp.AND:
                if not left:
                    return False
                return self._eval_expr(expr.right, row)
            else:  # OR
                if left:
                    return True
                return self._eval_expr(expr.right, row)
        return True

    def _eval_condition(self, cond: Condition, row: dict[str, Any]) -> bool:
        lhs = row.get(cond.left.name)
        rhs = cond.right.value
        if lhs is None:
            return cond.op == Op.NE  # NULL != x is true, anything else with NULL is false-ish
        try:
            op = cond.op
            if op == Op.EQ:
                return lhs == rhs
            if op == Op.NE:
                return lhs != rhs
            if op == Op.LT:
                return lhs < rhs
            if op == Op.LE:
                return lhs <= rhs
            if op == Op.GT:
                return lhs > rhs
            if op == Op.GE:
                return lhs >= rhs
        except TypeError:
            return False
        return False

    def _eval_aggregates(self, aggs: list[AggCall | ColumnRef | Star], rows: list[dict]) -> dict[str, Any]:
        result: dict[str, Any] = {}
        for agg in aggs:
            if not isinstance(agg, AggCall):
                continue
            label = f"{agg.func.value}({_agg_arg_name(agg)})"
            result[label] = self._eval_agg(agg, rows)
        return result

    def _eval_agg(self, agg: AggCall, rows: list[dict]) -> Any:
        func = agg.func
        if func == AggFunc.COUNT:
            if isinstance(agg.arg, Star):
                return len(rows)
            col = agg.arg.name
            return sum(1 for r in rows if r.get(col) is not None)

        col = agg.arg.name
        vals = [r.get(col) for r in rows if r.get(col) is not None]
        if not vals:
            return None

        if func == AggFunc.SUM:
            return sum(vals)
        if func == AggFunc.AVG:
            return sum(vals) / len(vals)
        if func == AggFunc.MAX:
            return max(vals)
        if func == AggFunc.MIN:
            return min(vals)
        raise ValueError(f"Unknown aggregate: {func}")


def _agg_arg_name(agg: AggCall) -> str:
    if isinstance(agg.arg, Star):
        return "*"
    return agg.arg.name


def _sort_key(val: Any):
    if val is None:
        return (1, "")
    return (0, val)
