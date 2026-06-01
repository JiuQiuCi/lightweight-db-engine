"""CLI 入口 — 轻量级数据库引擎.

用法:
    db-engine                    # 交互式 REPL
    db-engine -f query.sql       # 执行 SQL 文件
    db-engine -g [N]             # 生成 N 行测试数据 (默认 100000)
"""

import sys
import os
import time
from src.parser.parser import Parser
from src.parser.ast import SelectStmt, SHOW
from src.storage.row_store import RowStore
from src.storage.col_store import ColStore
from src.engine.executor import Executor


def print_table(rows: list[dict]) -> None:
    if not rows:
        print("(empty)")
        return
    cols = list(rows[0].keys())
    # Calculate column widths
    widths = {c: len(c) for c in cols}
    for r in rows:
        for c in cols:
            widths[c] = max(widths[c], len(str(r.get(c, ""))))
    # Header
    sep = "+" + "+".join("-" * (w + 2) for w in widths.values()) + "+"
    header = "|" + "|".join(f" {c:{widths[c]}} " for c in cols) + "|"
    print(sep)
    print(header)
    print(sep)
    # Rows
    for r in rows:
        line = "|" + "|".join(f" {str(r.get(c, '')):{widths[c]}} " for c in cols) + "|"
        print(line)
    print(sep)
    print(f"({len(rows)} row{'s' if len(rows) != 1 else ''})")


class Session:
    def __init__(self):
        self.store = RowStore()
        self.col_store = ColStore()
        self.executor = Executor(self.store, self.col_store)

    def execute_sql(self, sql: str) -> list[dict] | str:
        ast = Parser(sql).parse()
        if ast == SHOW:
            tables = self.store.list_tables()
            col_tables = self.col_store.list_tables()
            all_tables = sorted(set(tables + col_tables))
            if all_tables:
                print("Tables:")
                for t in all_tables:
                    kind = "row" if t in tables else "col"
                    print(f"  {t} ({kind})")
            else:
                print("(no tables)")
            return []
        if not isinstance(ast, SelectStmt):
            raise ValueError("Expected SELECT statement")
        return self.executor.execute(ast)


def repl():
    session = Session()
    print("Lightweight DB Engine — 轻量级数据库引擎")
    print("Type SQL queries or :help for commands\n")

    while True:
        try:
            line = input("db> ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break
        if not line:
            continue
        if line.startswith(":"):
            cmd = line[1:].strip().lower()
            if cmd in ("q", "quit", "exit"):
                break
            elif cmd == "help":
                print("Commands:")
                print("  :help           Show this help")
                print("  :quit, :q       Exit")
                print("  :tables         List tables")
                print("  :index <col>    Build hash index on column")
                print("  :col <table>    Convert row table to columnar")
                print("  :info <table>   Show table info")
                print()
                print("SQL examples:")
                print("  SELECT * FROM orders")
                print("  SELECT order_id, amount FROM orders WHERE amount > 5000")
                print("  SELECT COUNT(*) FROM orders WHERE status = 'delivered'")
                print("  SELECT SUM(amount), AVG(amount) FROM orders")
                print("  SELECT * FROM orders ORDER BY amount DESC LIMIT 5")
                print("  SHOW TABLES")
                print()
            elif cmd == "tables":
                session.execute_sql("SHOW TABLES")
            elif cmd.startswith("index "):
                col = cmd[6:].strip()
                if not col:
                    print("Usage: :index <column_name>")
                    continue
                # Try on orders table by default
                table = "orders"
                t0 = time.perf_counter()
                idx = session.executor.create_index(table, col)
                elapsed = time.perf_counter() - t0
                print(f"Built hash index on {table}.{col}: {idx.size()} unique keys in {elapsed*1000:.2f}ms")
            elif cmd.startswith("col "):
                table = cmd[4:].strip()
                if not table:
                    print("Usage: :col <table_name>")
                    continue
                cols, rows = session.store.load_typed(table)
                t0 = time.perf_counter()
                session.col_store.write(table, cols, rows)
                elapsed = time.perf_counter() - t0
                print(f"Converted '{table}' to columnar storage ({len(rows)} rows) in {elapsed*1000:.2f}ms")
            elif cmd.startswith("info "):
                table = cmd[5:].strip()
                if not table:
                    print("Usage: :info <table_name>")
                    continue
                if session.store.exists(table):
                    cols, rows = session.store.load(table)
                    print(f"Table: {table} (row store)")
                    print(f"  Columns: {', '.join(cols)}")
                    print(f"  Rows: {len(rows)}")
                elif session.col_store.exists(table):
                    cols, rows = session.col_store.read_all(table)
                    print(f"Table: {table} (column store)")
                    print(f"  Columns: {', '.join(cols)}")
                    print(f"  Rows: {len(rows)}")
                else:
                    print(f"Table '{table}' not found")
            else:
                print(f"Unknown command: {line}")
        else:
            try:
                t0 = time.perf_counter()
                rows = session.execute_sql(line)
                elapsed = time.perf_counter() - t0
                if isinstance(rows, list):
                    print_table(rows)
                    print(f"({elapsed*1000:.2f}ms)")
            except Exception as e:
                print(f"Error: {e}")


def main():
    if len(sys.argv) > 1:
        if sys.argv[1] == "-g":
            n = int(sys.argv[2]) if len(sys.argv) > 2 else 100_000
            from src.utils.data_gen import generate_orders
            generate_orders("data/orders.csv", n)
            return
        if sys.argv[1] == "-f":
            if len(sys.argv) < 3:
                print("Usage: db-engine -f <file.sql>")
                return
            session = Session()
            with open(sys.argv[2], "r", encoding="utf-8") as f:
                sql = f.read()
            for stmt_text in _split_statements(sql):
                stmt_text = stmt_text.strip()
                if not stmt_text:
                    continue
                print(f"> {stmt_text}")
                rows = session.execute_sql(stmt_text)
                if isinstance(rows, list):
                    print_table(rows)
            return
        print("Usage: db-engine [-g [N]] [-f file.sql]")
        return

    repl()


def _split_statements(sql: str) -> list[str]:
    """Split multiple SQL statements by semicolons."""
    statements = []
    current = ""
    for ch in sql:
        if ch == ";":
            if current.strip():
                statements.append(current.strip())
            current = ""
        else:
            current += ch
    if current.strip():
        statements.append(current.strip())
    return statements


if __name__ == "__main__":
    main()
