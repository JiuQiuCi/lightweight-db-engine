"""测试数据生成器 — 生成 10万+ 行 CSV 文件."""

import csv
import os
import random
import sys


def generate_orders(path: str, nrows: int = 100_000):
    """生成订单测试数据.

    列:
        order_id    INT     订单ID (主键, 唯一)
        customer_id INT     客户ID (1-5000, 有重复, 适合建索引)
        product_id  INT     产品ID (1-500)
        quantity    INT     数量 (1-100)
        price       FLOAT   单价 (1.0-999.99)
        amount      FLOAT   金额 (quantity * price)
        category    STRING  产品类别 (A/B/C/D/E)
        order_date  STRING  订单日期 (YYYY-MM-DD)
        status      STRING  状态 (pending/shipped/delivered/cancelled)
    """
    categories = ["A", "B", "C", "D", "E"]
    statuses = ["pending", "shipped", "delivered", "cancelled"]
    status_weights = [0.1, 0.3, 0.5, 0.1]

    columns = [
        "order_id", "customer_id", "product_id", "quantity",
        "price", "amount", "category", "order_date", "status"
    ]

    os.makedirs(os.path.dirname(path), exist_ok=True)

    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=columns)
        writer.writeheader()
        for i in range(1, nrows + 1):
            qty = random.randint(1, 100)
            price = round(random.uniform(1.0, 999.99), 2)
            year = random.randint(2020, 2025)
            month = random.randint(1, 12)
            day = random.randint(1, 28)
            writer.writerow({
                "order_id": i,
                "customer_id": random.randint(1, 5000),
                "product_id": random.randint(1, 500),
                "quantity": qty,
                "price": price,
                "amount": round(qty * price, 2),
                "category": random.choice(categories),
                "order_date": f"{year:04d}-{month:02d}-{day:02d}",
                "status": random.choices(statuses, weights=status_weights, k=1)[0],
            })

    print(f"Generated {nrows} rows → {path}")


if __name__ == "__main__":
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 100_000
    generate_orders("data/orders.csv", n)
