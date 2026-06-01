"""行式存储引擎 — 基于 CSV 文件."""

import csv
import os
from typing import Any


class RowStore:
    """CSV 行式存储：表名映射到 CSV 文件."""

    def __init__(self, data_dir: str = "data"):
        self.data_dir = data_dir
        os.makedirs(data_dir, exist_ok=True)

    def _path(self, table: str) -> str:
        return os.path.join(self.data_dir, f"{table}.csv")

    def exists(self, table: str) -> bool:
        return os.path.isfile(self._path(table))

    def load(self, table: str) -> tuple[list[str], list[dict[str, Any]]]:
        """加载 CSV 文件，返回 (列名列表, 行数据列表)."""
        path = self._path(table)
        if not os.path.isfile(path):
            raise FileNotFoundError(f"Table '{table}' not found at {path}")
        with open(path, "r", newline="", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            columns = reader.fieldnames or []
            rows = list(reader)
        return columns, rows

    def load_typed(self, table: str) -> tuple[list[str], list[dict[str, Any]]]:
        """加载并将数值字符串转为数字."""
        columns, rows = self.load(table)
        typed_rows = []
        for row in rows:
            typed = {}
            for col, val in row.items():
                typed[col] = _cast_value(val)
            typed_rows.append(typed)
        return columns, typed_rows

    def save(self, table: str, columns: list[str], rows: list[dict[str, Any]]) -> None:
        path = self._path(table)
        with open(path, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=columns)
            writer.writeheader()
            writer.writerows(rows)

    def list_tables(self) -> list[str]:
        tables = []
        for fname in os.listdir(self.data_dir):
            if fname.endswith(".csv"):
                tables.append(fname[:-4])
        return sorted(tables)

    def get_row_count(self, table: str) -> int:
        path = self._path(table)
        if not os.path.isfile(path):
            return 0
        with open(path, "r", encoding="utf-8") as f:
            return sum(1 for _ in f) - 1  # minus header


def _cast_value(val: str) -> Any:
    if val is None:
        return None
    val = val.strip()
    if val == "":
        return None
    try:
        return int(val)
    except ValueError:
        pass
    try:
        return float(val)
    except ValueError:
        pass
    return val
