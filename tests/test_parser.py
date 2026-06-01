"""测试 SQL 解析器."""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.parser.parser import Parser
from src.parser.ast import (
    SelectStmt, ColumnRef, Star, AggCall, AggFunc,
    Condition, Op, OrderBy, LogicExpr, LogicOp, Literal, SHOW,
)


def test_simple_select():
    ast = Parser("SELECT * FROM orders").parse()
    assert isinstance(ast, SelectStmt)
    assert any(isinstance(c, Star) for c in ast.columns)
    assert ast.table == "orders"
    assert ast.where is None
    print("  PASS test_simple_select")


def test_select_columns():
    ast = Parser("SELECT order_id, amount FROM orders").parse()
    assert isinstance(ast, SelectStmt)
    assert ast.columns == [ColumnRef("order_id"), ColumnRef("amount")]
    print("  PASS test_select_columns")


def test_where_eq():
    ast = Parser("SELECT * FROM orders WHERE status = 'delivered'").parse()
    assert ast.where == Condition(ColumnRef("status"), Op.EQ, Literal("delivered"))
    print("  PASS test_where_eq")


def test_where_and():
    ast = Parser("SELECT * FROM orders WHERE amount > 100 AND status = 'pending'").parse()
    assert isinstance(ast.where, LogicExpr)
    assert ast.where.op == LogicOp.AND
    print("  PASS test_where_and")


def test_where_or():
    ast = Parser("SELECT * FROM orders WHERE category = 'A' OR category = 'B'").parse()
    assert isinstance(ast.where, LogicExpr)
    assert ast.where.op == LogicOp.OR
    print("  PASS test_where_or")


def test_order_by():
    ast = Parser("SELECT * FROM orders ORDER BY amount DESC").parse()
    assert len(ast.order_by) == 1
    assert ast.order_by[0] == OrderBy(ColumnRef("amount"), asc=False)
    print("  PASS test_order_by")


def test_limit():
    ast = Parser("SELECT * FROM orders LIMIT 10").parse()
    assert ast.limit == 10
    print("  PASS test_limit")


def test_aggregates():
    ast = Parser("SELECT COUNT(*), SUM(amount), AVG(price) FROM orders").parse()
    assert len(ast.columns) == 3
    assert ast.columns[0] == AggCall(AggFunc.COUNT, Star())
    assert ast.columns[1] == AggCall(AggFunc.SUM, ColumnRef("amount"))
    assert ast.columns[2] == AggCall(AggFunc.AVG, ColumnRef("price"))
    print("  PASS test_aggregates")


def test_show_tables():
    ast = Parser("SHOW TABLES").parse()
    assert ast == SHOW
    print("  PASS test_show_tables")


def test_complex():
    sql = "SELECT order_id, amount FROM orders WHERE amount >= 500 AND status != 'cancelled' ORDER BY order_id ASC LIMIT 20"
    ast = Parser(sql).parse()
    assert isinstance(ast, SelectStmt)
    assert ast.columns == [ColumnRef("order_id"), ColumnRef("amount")]
    assert ast.where is not None
    assert ast.limit == 20
    print("  PASS test_complex")


if __name__ == "__main__":
    print("Running parser tests...")
    test_simple_select()
    test_select_columns()
    test_where_eq()
    test_where_and()
    test_where_or()
    test_order_by()
    test_limit()
    test_aggregates()
    test_show_tables()
    test_complex()
    print("\nAll parser tests passed!")
