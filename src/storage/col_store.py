"""列式存储引擎 — 每列存储为独立文件.

列文件格式 (纯文本):
    <col_name>:<type>
    <value1>
    <value2>
    ...

类型: int | float | str | null
"""

import os
from typing import Any


class ColStore:
    """列式存储：每个表是一个目录，每个列是一个 .col 文件."""

    def __init__(self, data_dir: str = "coldata"):
        self.data_dir = data_dir
        os.makedirs(data_dir, exist_ok=True)

    def _table_dir(self, table: str) -> str:
        return os.path.join(self.data_dir, table)

    def _col_path(self, table: str, col: str) -> str:
        return os.path.join(self._table_dir(table), f"{col}.col")

    def exists(self, table: str) -> bool:
        return os.path.isdir(self._table_dir(table))

    def write(self, table: str, columns: list[str], rows: list[dict[str, Any]]) -> None:
        """将行数据写入列式存储."""
        tdir = self._table_dir(table)
        os.makedirs(tdir, exist_ok=True)
        col_data: dict[str, list[Any]] = {c: [] for c in columns}
        for row in rows:
            for c in columns:
                col_data[c].append(row.get(c))

        for c in columns:
            with open(self._col_path(table, c), "w", encoding="utf-8") as f:
                f.write(f"{c}:{_infer_type(col_data[c])}\n")
                for val in col_data[c]:
                    f.write(f"{_serialize(val)}\n")

    def read_columns(self, table: str, cols: list[str]) -> dict[str, list[Any]]:
        """读取指定列的数据."""
        result: dict[str, list[Any]] = {}
        for c in cols:
            result[c] = self._read_column(table, c)
        return result

    def read_all(self, table: str) -> tuple[list[str], list[dict[str, Any]]]:
        """读取整表，转为行式格式."""
        tdir = self._table_dir(table)
        if not os.path.isdir(tdir):
            raise FileNotFoundError(f"Column table '{table}' not found")
        col_data: dict[str, list[Any]] = {}
        col_order: list[str] = []
        for fname in sorted(os.listdir(tdir)):
            if fname.endswith(".col"):
                col = fname[:-4]
                col_order.append(col)
                col_data[col] = self._read_column(table, col)

        nrows = len(col_data[col_order[0]]) if col_order else 0
        rows = []
        for i in range(nrows):
            row = {c: col_data[c][i] for c in col_order}
            rows.append(row)
        return col_order, rows

    def _read_column(self, table: str, col: str) -> list[Any]:
        path = self._col_path(table, col)
        with open(path, "r", encoding="utf-8") as f:
            header = f.readline().rstrip("\n")
            # header: "col_name:type"
            _, dtype = header.split(":", 1)
            values = []
            for line in f:
                val = line.rstrip("\n")
                if val == "__NULL__":
                    values.append(None)
                elif dtype == "int":
                    values.append(int(val))
                elif dtype == "float":
                    values.append(float(val))
                else:
                    values.append(val)
            return values

    def list_tables(self) -> list[str]:
        if not os.path.isdir(self.data_dir):
            return []
        return sorted(d for d in os.listdir(self.data_dir)
                      if os.path.isdir(os.path.join(self.data_dir, d)))


def _infer_type(values: list[Any]) -> str:
    for v in values:
        if v is None:
            continue
        if isinstance(v, bool):
            return "str"
        if isinstance(v, int):
            # check if all numbers are int
            continue
        if isinstance(v, float):
            return "float"
        return "str"
    # all int or all None
    for v in values:
        if v is not None and not isinstance(v, int):
            return "float"
    return "int"


def _serialize(val: Any) -> str:
    if val is None:
        return "__NULL__"
    return str(val)
