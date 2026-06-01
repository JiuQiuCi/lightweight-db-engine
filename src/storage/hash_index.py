"""哈希索引 — 对指定列建立 value → [row_ids] 的映射."""

from typing import Any


class HashIndex:
    """基于 Python dict 的哈希索引."""

    def __init__(self):
        self._index: dict[Any, list[int]] = {}
        self._column: str = ""

    def build(self, column: str, rows: list[dict[str, Any]]) -> "HashIndex":
        """为给定列建立哈希索引."""
        self._column = column
        self._index.clear()
        for i, row in enumerate(rows):
            val = row.get(column)
            if val is not None:
                val = _make_hashable(val)
            self._index.setdefault(val, []).append(i)
        return self

    def lookup(self, value: Any) -> list[int]:
        """返回匹配 value 的所有 row_id 列表."""
        v = _make_hashable(value)
        return self._index.get(v, [])

    @property
    def column(self) -> str:
        return self._column

    def __contains__(self, value: Any) -> bool:
        return _make_hashable(value) in self._index

    def size(self) -> int:
        return len(self._index)


def _make_hashable(val: Any) -> Any:
    if isinstance(val, float) and val == int(val):
        return int(val)
    return val
