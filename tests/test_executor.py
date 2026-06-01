"""测试查询执行器."""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.parser.parser import Parser
from src.storage.row_store import RowStore
from src.engine.executor import Executor


def run_query(sql: str, executor: Executor) -> list[dict]:
    stmt = Parser(sql).parse()
    return executor.execute(stmt)


def test_filter_eq():
    rows = run_query("SELECT * FROM orders WHERE order_id = 1", executor)
    assert len(rows) == 1
    assert rows[0]["order_id"] == 1
    print("  PASS test_filter_eq")


def test_filter_gt():
    rows = run_query("SELECT * FROM orders WHERE amount > 90000", executor)
    for r in rows:
        assert r["amount"] > 90000
    print(f"  PASS test_filter_gt ({len(rows)} rows)")


def test_filter_and():
    sql = "SELECT * FROM orders WHERE amount > 50000 AND status = 'delivered'"
    rows = run_query(sql, executor)
    for r in rows:
        assert r["amount"] > 50000
        assert r["status"] == "delivered"
    print(f"  PASS test_filter_and ({len(rows)} rows)")


def test_filter_or():
    sql = "SELECT * FROM orders WHERE status = 'cancelled' OR status = 'pending'"
    rows = run_query(sql, executor)
    for r in rows:
        assert r["status"] in ("cancelled", "pending")
    print(f"  PASS test_filter_or ({len(rows)} rows)")


def test_count():
    rows = run_query("SELECT COUNT(*) FROM orders", executor)
    assert "COUNT(*)" in rows[0]
    assert rows[0]["COUNT(*)"] > 0
    print(f"  PASS test_count ({rows[0]['COUNT(*)']})")


def test_sum():
    rows = run_query("SELECT SUM(amount) FROM orders", executor)
    assert "SUM(amount)" in rows[0]
    total = rows[0]["SUM(amount)"]
    print(f"  PASS test_sum ({total:.2f})")


def test_avg():
    rows = run_query("SELECT AVG(amount) FROM orders", executor)
    assert "AVG(amount)" in rows[0]
    print(f"  PASS test_avg ({rows[0]['AVG(amount)']:.2f})")


def test_max_min():
    rows = run_query("SELECT MAX(amount), MIN(amount) FROM orders", executor)
    assert rows[0]["MAX(amount)"] >= rows[0]["MIN(amount)"]
    print(f"  PASS test_max_min (max={rows[0]['MAX(amount)']}, min={rows[0]['MIN(amount)']})")


def test_order_by():
    rows = run_query("SELECT order_id, amount FROM orders ORDER BY amount DESC LIMIT 5", executor)
    assert len(rows) == 5
    amounts = [r["amount"] for r in rows]
    assert amounts == sorted(amounts, reverse=True)
    print(f"  PASS test_order_by (top 5 amounts: {amounts})")


def test_projection():
    rows = run_query("SELECT order_id, amount, status FROM orders LIMIT 3", executor)
    assert len(rows) == 3
    for r in rows:
        assert set(r.keys()) == {"order_id", "amount", "status"}
    print("  PASS test_projection")


def test_hash_index():
    # Build index on customer_id
    idx = executor.create_index("orders", "customer_id")
    assert idx.size() > 0
    print(f"  PASS test_hash_index ({idx.size()} unique customer_ids)")

    # Test lookup
    sql = "SELECT * FROM orders WHERE customer_id = 100"
    rows_no_idx = executor.execute(Parser(sql).parse())
    # Verify results are correct
    for r in rows_no_idx:
        assert r["customer_id"] == 100
    print(f"  PASS test_hash_index_lookup (found {len(rows_no_idx)} rows)")


if __name__ == "__main__":
    print("Running executor tests...")
    store = RowStore()
    executor = Executor(store)

    test_filter_eq()
    test_filter_gt()
    test_filter_and()
    test_filter_or()
    test_count()
    test_sum()
    test_avg()
    test_max_min()
    test_order_by()
    test_projection()
    test_hash_index()
    print("\nAll executor tests passed!")
