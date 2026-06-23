# 轻量级数据库引擎

一个纯 Python 实现的三层架构 SQL 数据库引擎，支持手写递归下降解析器、可插拔存储引擎（行存/列存）、哈希索引加速和火山模型查询执行。**零外部依赖**，仅需 Python 标准库即可运行。

**GitHub 仓库**：https://github.com/JiuQiuCi/lightweight-db-engine

数据库课程项目：README 保留运行、测试、SQL 子集、示例和核心模块说明，便于复现实验与阅读代码。

---

## 目录

- [项目结构](#项目结构)
- [快速开始](#快速开始)
- [数据说明](#数据说明)
- [支持的 SQL 语法](#支持的-sql-语法)
- [查询示例](#查询示例)
- [架构详解](#架构详解)
- [核心模块](#核心模块)
- [PostgreSQL 数据部署](#postgresql-数据部署)
- [使用 LLM 辅助查询](#使用-llm-辅助查询)
- [引擎限制与注意事项](#引擎限制与注意事项)
- [扩展指南](#扩展指南)

---

## 项目结构

```
轻量数据库/
├── pyproject.toml              # 项目配置（hatchling 构建，零依赖）
├── README.md
├── .gitignore
├── src/
│   ├── __init__.py
│   ├── main.py                 # CLI 入口（REPL + 命令行参数）
│   ├── parser/                 # ① 解析层：SQL 文本 → AST
│   │   ├── __init__.py
│   │   ├── lexer.py            #   手写词法分析器（字符 → Token）
│   │   ├── parser.py           #   递归下降语法解析器（Token → AST）
│   │   └── ast.py              #   AST 节点定义（dataclass）
│   ├── engine/                 # ② 引擎层：查询计划 + 执行
│   │   ├── __init__.py
│   │   ├── planner.py          #   查询计划器（索引选择 / 优化）
│   │   └── executor.py         #   火山模型执行器（5 阶段流水线）
│   ├── storage/                # ③ 存储层：可插拔存储引擎
│   │   ├── __init__.py
│   │   ├── row_store.py        #   行式存储（CSV 文件）
│   │   ├── col_store.py        #   列式存储（.col 文件）
│   │   └── hash_index.py       #   哈希索引（内存 dict）
│   └── utils/
│       ├── __init__.py
│       └── data_gen.py         # 测试数据生成器（10万+行）
├── tests/
│   ├── test_parser.py          # 解析器单元测试（10 项）
│   └── test_executor.py        # 执行器集成测试（11 项）
└── data/
    └── orders.csv              # 测试数据（生成后）
```

---

## 快速开始

```bash
# 1. 安装（开发模式）
pip install -e .

# 2. 生成 1000 行测试数据
python -m src.main -g 1000

# 3. 启动交互式 REPL
python -m src.main

# 4. 运行全部测试
python -m pytest tests/ -v
```

启动后预期输出：

```
Lightweight DB Engine — 轻量级数据库引擎
Type SQL queries or :help for commands

db> SELECT COUNT(*) FROM orders
+----------+
| COUNT(*) |
+----------+
| 1000     |
+----------+
(1 row)
(0.52ms)
```

---

## 数据说明

### 表 1：`orders` — 模拟电商订单（行存 CSV）

**生成命令**：`python -m src.main -g N`（N 默认 100000）

| 列名 | 类型 | 说明 | 值域 |
|------|------|------|------|
| `order_id` | INT | 订单 ID，主键，自增唯一 | 1 ~ N |
| `customer_id` | INT | 客户 ID | 1 ~ 5000 |
| `product_id` | INT | 产品 ID | 1 ~ 500 |
| `quantity` | INT | 购买数量 | 1 ~ 100 |
| `price` | FLOAT | 单价 | 1.0 ~ 999.99 |
| `amount` | FLOAT | 订单金额 = quantity × price | 1.0 ~ 99999.0 |
| `category` | STRING | 产品类别 | A, B, C, D, E |
| `order_date` | STRING | 订单日期（YYYY-MM-DD） | 2020-01-01 ~ 2025-12-28 |
| `status` | STRING | 订单状态 | pending (10%), shipped (30%), delivered (50%), cancelled (10%) |

**前 3 行预览**：

| order_id | customer_id | product_id | quantity | price | amount | category | order_date | status |
|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|
| 1 | 3192 | 136 | 21 | 161.45 | 3390.45 | B | 2020-01-04 | pending |
| 2 | 2171 | 109 | 84 | 937.40 | 78741.60 | B | 2024-02-03 | shipped |
| 3 | 912 | 273 | 15 | 616.07 | 9241.05 | E | 2020-01-21 | pending |

### 表 2：`stock_daily` — A 股日交易数据（PostgreSQL）

部署于本地 PostgreSQL 数据库 `db_engine`，可通过 DataGrip 直接连接查询。

| 列名 | 类型 | 说明 | 示例值 |
|------|------|------|--------|
| `trade_date` | DATE | 交易日 | 2025-05-06 |
| `code` | VARCHAR(20) | 股票代码（sh=上交所, sz=深交所） | sh.000001 |
| `open` | NUMERIC(14,4) | 开盘价 | 3295.2504 |
| `high` | NUMERIC(14,4) | 最高价 | 3316.4476 |
| `low` | NUMERIC(14,4) | 最低价 | 3286.9886 |
| `close` | NUMERIC(14,4) | 收盘价 | 3316.1135 |
| `volume` | BIGINT | 成交量（股） | 47436961700 |
| `amount` | NUMERIC(20,4) | 成交额（元） | 551825065624.50 |
| `turn` | NUMERIC(14,6) | 换手率（%） | 1.014251 |
| `pct_chg` | NUMERIC(14,6) | 涨跌幅（%） | 1.130886 |
| `is_st` | INTEGER | 0=正常, 1=ST | 0 |
| `stock_name` | VARCHAR(50) | 股票名称 | 上证综合指数 |

| 维度 | 值 |
|------|-----|
| 总行数 | 1,320,197 |
| 股票数量 | 5,491 只 |
| 日期范围 | 2025-05-06 ~ 2026-04-30 |
| 数据源 | A 股日交易数据（初步清洗后） |
| 索引 | code, trade_date, code+trade_date, stock_name |

---

## 支持的 SQL 语法

本引擎的解析器支持一个经过精心剪裁的 SQL 子集：

```sql
-- ① 基本查询
SELECT * FROM orders
SELECT order_id, amount, status FROM orders

-- ② 条件过滤（6 种比较运算符）
SELECT * FROM orders WHERE amount > 1000
SELECT * FROM orders WHERE status = 'delivered'
SELECT * FROM orders WHERE amount >= 50000 AND amount <= 100000
SELECT * FROM orders WHERE category = 'A' OR category = 'B'
SELECT * FROM orders WHERE status != 'cancelled'

-- ③ 多列投影
SELECT order_id, customer_id, amount, status FROM orders

-- ④ 聚合函数（COUNT, SUM, AVG, MAX, MIN）
SELECT COUNT(*) FROM orders
SELECT COUNT(order_id) FROM orders
SELECT SUM(amount), AVG(amount), MAX(amount), MIN(amount) FROM orders
SELECT COUNT(*) FROM orders WHERE status = 'delivered'

-- ⑤ 排序（支持多列，逗号分隔）
SELECT * FROM orders ORDER BY amount DESC
SELECT * FROM orders ORDER BY order_date ASC, amount DESC

-- ⑥ 限制行数
SELECT * FROM orders ORDER BY amount DESC LIMIT 10

-- ⑦ 查看表列表
SHOW TABLES
```

**不支持的特性**：`GROUP BY`、`JOIN`、子查询、`HAVING`、`INSERT/UPDATE/DELETE`、`LIKE`、`IN`、`BETWEEN`、函数（`UPPER` 等）。

> 需要复杂查询（含 GROUP BY、子查询等）时，请使用 PostgreSQL 部署方案，见[下方章节](#postgresql-数据部署)。

---

## 查询示例

### 基础过滤

```sql
-- 金额超过 90000 的大额订单
SELECT order_id, customer_id, amount, status
FROM orders
WHERE amount > 90000
ORDER BY amount DESC
LIMIT 10;

-- 所有已取消的高额订单
SELECT order_id, amount, category
FROM orders
WHERE status = 'cancelled' AND amount > 50000;

-- 2024年之后的订单数量
SELECT COUNT(*) FROM orders
WHERE order_date >= '2024-01-01';
```

### 聚合分析

```sql
-- 平台总交易额
SELECT SUM(amount) FROM orders;

-- 已交付订单均价
SELECT AVG(amount) FROM orders WHERE status = 'delivered';

-- 某客户历史最高订单金额
SELECT MAX(amount) FROM orders WHERE customer_id = 42;
```

### 排序探索

```sql
-- 金额最低的 10 笔订单（排查异常数据）
SELECT * FROM orders ORDER BY amount ASC LIMIT 10;

-- B 类产品中金额前 5
SELECT order_id, customer_id, amount
FROM orders
WHERE category = 'B'
ORDER BY amount DESC
LIMIT 5;
```

### 哈希索引加速

```sql
-- REPL 内操作：
db> :index customer_id       -- 在 customer_id 上建哈希索引
db> :index status            -- 在 status 上建哈希索引

-- 等值查询将自动命中索引：
db> SELECT * FROM orders WHERE customer_id = 2500
-- 全表扫描: ~20ms → 索引查找: <0.1ms（10万行规模）
```

### stock_daily 表（PostgreSQL / DataGrip 中使用）

```sql
-- 上证指数最近 10 个交易日
SELECT trade_date, open, close, high, low, pct_chg
FROM stock_daily
WHERE code = 'sh.000001'
ORDER BY trade_date DESC
LIMIT 10;

-- 某日涨幅前 10（排除 ST）
SELECT code, stock_name, pct_chg, close
FROM stock_daily
WHERE trade_date = '2025-12-01' AND is_st = 0
ORDER BY pct_chg DESC
LIMIT 10;

-- 茅台全年涨跌统计
SELECT
    stock_name,
    SUM(CASE WHEN pct_chg > 0 THEN 1 ELSE 0 END) AS up_days,
    SUM(CASE WHEN pct_chg < 0 THEN 1 ELSE 0 END) AS down_days,
    SUM(CASE WHEN pct_chg = 0 THEN 1 ELSE 0 END) AS flat_days
FROM stock_daily
WHERE code = 'sh.600519'
GROUP BY stock_name;

-- 每日市场总成交额 Top 5 交易日
SELECT trade_date, SUM(amount) AS total_amount
FROM stock_daily
GROUP BY trade_date
ORDER BY total_amount DESC
LIMIT 5;
```

---

## 架构详解

### 总览

```
                            ┌─────────────┐
                            │  用户输入    │
                            │  SQL 文本    │
                            └──────┬──────┘
                                   │
    ┌──────────────────────────────┼──────────────────────────────┐
    │                      ① Parser 层                            │
    │  ┌──────────┐   Token流   ┌──────────┐        ┌─────────┐  │
    │  │  Lexer   │──────────▶ │  Parser  │──────▶ │   AST   │  │
    │  │ 字符→Token│  39种Token │ 递归下降  │  语法树 │ dataclass│  │
    │  └──────────┘            └──────────┘        └────┬────┘  │
    └───────────────────────────────────────────────────┼───────┘
                                                        │
    ┌───────────────────────────────────────────────────┼───────┐
    │                      ② Engine 层                   │       │
    │  ┌────────────────┐         ┌─────────────────────▼─────┐ │
    │  │  QueryPlanner  │───────▶ │       Executor            │ │
    │  │  分析 WHERE 条件 │ 索引策略 │  Scan → Filter → Project │ │
    │  │  决定索引使用    │         │    → Aggregate → Sort     │ │
    │  └────────────────┘         │       → Limit → Output    │ │
    │                             └──────────┬───────────────┘ │
    └────────────────────────────────────────┼─────────────────┘
                                             │
    ┌────────────────────────────────────────┼─────────────────┐
    │                      ③ Storage 层      │                  │
    │  ┌──────────┐  ┌──────────┐  ┌────────▼──────────────┐  │
    │  │ RowStore │  │ ColStore │  │     HashIndex         │  │
    │  │ CSV 文件  │  │ .col 文件 │  │  dict{val → [rowId]} │  │
    │  └──────────┘  └──────────┘  └───────────────────────┘  │
    └─────────────────────────────────────────────────────────┘
```

### 一次查询的完整生命周期

以 `SELECT * FROM orders WHERE status = 'delivered' ORDER BY amount DESC LIMIT 5` 为例：

```
1. Lexer 分词
   "SELECT * FROM orders WHERE ..."
     ↓ 逐字符扫描，51 个字符 → 12 个 Token
   [SELECT, STAR, FROM, IDENT("orders"), WHERE,
    IDENT("status"), EQ, STRING("delivered"),
    ORDER, BY, IDENT("amount"), DESC, LIMIT, NUMBER(5)]

2. Parser 解析
   Token 流 → 递归下降分析
     ↓ _parse_select() → _parse_select_list() → _parse_expr() ...
   SelectStmt(
     columns=[Star()],
     table="orders",
     where=Condition(ColumnRef("status"), Op.EQ, Literal("delivered")),
     order_by=[OrderBy(ColumnRef("amount"), asc=False)],
     limit=5
   )

3. QueryPlanner 优化
   遍历 WHERE 条件树，查找 `col = value` 模式
     ↓ "status = 'delivered'" 是等值查询
   status 列有索引? → 是 → 返回 ("status", "delivered")
   没有索引? → 返回 None，走全表扫描

4. Executor 执行（火山模型）
   Step 1 - Scan:    加载 CSV → 转换为 List[Dict]
   Step 2 - Filter:  有索引? HashIndex.lookup("delivered") → 直接定位行号
                     无索引? 逐行 eval_condition() → O(n)
   Step 3 - Project: SELECT * → 保留全部列（无需裁剪）
   Step 4 - Sort:    ORDER BY amount DESC → Python list.sort(key)
   Step 5 - Limit:   [:5] → 截取前 5 行

5. 输出
   print_table() → 格式化的 ASCII 表格
```

---

## 核心模块

### Lexer（词法分析器）— `src/parser/lexer.py`

手写状态机，不依赖正则或解析器生成器。

| 特性 | 实现 |
|------|------|
| Token 类型 | 39 种（`TokenType` 枚举） |
| 关键字识别 | `KEYWORDS` 字典：`{"SELECT": TokenType.SELECT, ...}` |
| 数字解析 | 整数 + 浮点数（`123.456`） |
| 字符串解析 | 单引号 + 双引号 |
| 注释支持 | `--` 行注释 |
| 操作符 | `=`, `!=`, `<>`, `>`, `>=`, `<`, `<=` |
| 核心方法 | `tokenize()` 生成 Token 流, `peek()`/`advance()`/`expect()` 辅助解析 |

### Parser（语法解析器）— `src/parser/parser.py`

递归下降解析器，每个非终结符对应一个 `_parse_*` 方法。

| 方法 | 职责 |
|------|------|
| `parse()` | 入口：检测 SHOW / SELECT，分发到对应解析器 |
| `_parse_select()` | 完整 SELECT 语句（列→表→WHERE→ORDER BY→LIMIT） |
| `_parse_select_list()` | 逗号分隔的列列表 |
| `_parse_select_item()` | 单个项：`*` / 列名 / 聚合函数 |
| `_parse_expr()` | WHERE 表达式：处理 AND/OR 左递归 |
| `_parse_condition()` | 基本条件：`列 运算符 值` |
| `_parse_order_list()` | ORDER BY 列列表 |
| `_parse_order_item()` | 单个排序列：`列名 [ASC|DESC]` |

### AST（抽象语法树）— `src/parser/ast.py`

不可变 dataclass 节点，`Expr = Condition | LogicExpr` 联合类型：

```
SelectStmt
├── columns:   list[ColumnRef | AggCall | Star]
├── table:     str
├── where:     Expr | None    ←─ Condition | LogicExpr (递归)
├── order_by:  list[OrderBy]
└── limit:     int | None

Condition(col, op, value)      例: amount > 5000
LogicExpr(AND|OR, left, right) 例: (a=1) AND (b=2)
AggCall(func, arg)             例: COUNT(*), SUM(amount)
```

### QueryPlanner（查询计划器）— `src/engine/planner.py`

| 方法 | 职责 |
|------|------|
| `find_usable_index()` | 遍历 WHERE 条件树，找 `col = value` 模式 |
| `add_index()` | 注册索引：`indexes[table][col] = HashIndex` |
| `has_only_aggregate()` | 判断是否纯聚合查询（无普通列） |

索引命中规则：
- ✅ `col = value` → 命中
- ✅ `col = value AND ...` → 命中（短路取第一个等值条件）
- ❌ `col > value` / `col < value` → 不命中（范围查询）
- ❌ `OR` 条件 → 不命中（无法利用单列索引）

### Executor（查询执行器）— `src/engine/executor.py`

经典火山模型（Volcano Model），5 阶段流水线：

```
       ┌──────────┐
  ①    │   Scan   │  RowStore.load_typed() 或 ColStore.read_all()
       └────┬─────┘  将 CSV/.col 文件加载为 List[Dict]
            │
       ┌────▼─────┐
  ②    │  Filter  │  有索引 → HashIndex.lookup()  O(1) 定位 + 残余条件过滤
       └────┬─────┘  无索引 → 逐行 _eval_expr()  O(n)  短路求值 AND/OR
            │
       ┌────▼─────┐
  ③    │ Project  │  SELECT * → 全列保留
       └────┬─────┘  SELECT col → 列裁剪
            │        AGG(col)   → 聚合计算（COUNT/SUM/AVG/MAX/MIN）
            │
       ┌────▼─────┐
  ④    │  Sort    │  ORDER BY → 多列稳定排序（从后往前依次排序）
       └────┬─────┘  NULL 值统一排到最后
            │
       ┌────▼─────┐
  ⑤    │  Limit   │  rows[:limit]  内存切片
       └──────────┘
```

### 存储引擎

| 引擎 | 文件 | 格式 | 优势 | 劣势 |
|------|------|------|------|------|
| **RowStore** | `row_store.py` | CSV，一行一条记录 | 全行读取快，结构简单 | 列投影需读取全部列 |
| **ColStore** | `col_store.py` | `.col` 文件，每列独立 | 列投影 I/O 极小，OLAP 友好 | 全行重构成本高 |
| **HashIndex** | `hash_index.py` | 内存 `dict[value → [row_ids]]` | 等值查询 O(1)，千倍加速 | 仅等值查询有效，占用内存 |

---

## CLI 命令

启动方式：

```bash
python -m src.main              # 交互式 REPL
python -m src.main -g 100000    # 生成 10 万行测试数据
python -m src.main -f test.sql  # 执行 SQL 文件
```

REPL 内建命令：

| 命令 | 说明 |
|------|------|
| `:help` | 显示帮助和 SQL 示例 |
| `:tables` | 列出所有表（含行存/列存类型） |
| `:index <col>` | 为 orders 表的指定列建立哈希索引 |
| `:col <table>` | 将行存表转换为列式存储 |
| `:info <table>` | 查看表名、列名、行数 |
| `:quit` / `:q` | 退出 |

---

## PostgreSQL 数据部署

本引擎的核心是 Python 文件存储，但对于需要 `GROUP BY`、`JOIN`、大数据量等场景，推荐将数据部署到本地 PostgreSQL。

### 部署步骤

**Step 1** — 确保 PostgreSQL 服务运行中（端口 5432）。

**Step 2** — 运行导入脚本：

```python
# 参考项目中 import_to_pg.py / import_stock_to_pg.py 的逻辑
# 或者直接使用 psql 的 \copy 命令
```

**Step 3** — DataGrip 连接：

| 字段 | 值 |
|------|-----|
| Host | `localhost` |
| Port | `5432` |
| Database | `db_engine` |
| Username | `postgres` |

### orders 表（PostgreSQL 建表语句）

```sql
CREATE TABLE orders (
    order_id    INTEGER PRIMARY KEY,
    customer_id INTEGER NOT NULL,
    product_id  INTEGER NOT NULL,
    quantity    INTEGER NOT NULL,
    price       NUMERIC(10,2) NOT NULL,
    amount      NUMERIC(12,2) NOT NULL,
    category    VARCHAR(5) NOT NULL,
    order_date  DATE NOT NULL,
    status      VARCHAR(20) NOT NULL
);
```

### stock_daily 表（PostgreSQL 建表语句）

```sql
CREATE TABLE stock_daily (
    id          BIGSERIAL PRIMARY KEY,
    trade_date  DATE NOT NULL,
    code        VARCHAR(20) NOT NULL,
    open        NUMERIC(14,4),
    high        NUMERIC(14,4),
    low         NUMERIC(14,4),
    close       NUMERIC(14,4),
    volume      BIGINT,
    amount      NUMERIC(20,4),
    adjustflag  INTEGER,
    turn        NUMERIC(14,6),
    pct_chg     NUMERIC(14,6),
    is_st       INTEGER,
    stock_name  VARCHAR(50)
);

-- 推荐索引
CREATE INDEX idx_sd_code ON stock_daily(code);
CREATE INDEX idx_sd_date ON stock_daily(trade_date);
CREATE INDEX idx_sd_code_date ON stock_daily(code, trade_date);
```

---

## 使用 LLM 辅助查询

将表结构喂给 ChatGPT / Claude 等 LLM，让它帮你写 SQL。

### orders 表 Prompt

```
你是一个 SQL 专家。以下是我的数据库信息：

【表名】orders
【存储】CSV 文件，通过 Python 自建引擎查询

【列定义】
- order_id (INT): 订单ID，主键
- customer_id (INT): 客户ID，范围 1-5000
- product_id (INT): 产品ID，范围 1-500
- quantity (INT): 购买数量，1-100
- price (FLOAT): 单价，1.0-999.99
- amount (FLOAT): 订单金额 (quantity*price)
- category (STRING): 产品类别 A/B/C/D/E
- order_date (STRING): 日期，格式 YYYY-MM-DD，范围 2020-2025
- status (STRING): 状态 pending/shipped/delivered/cancelled

【支持的语法】
SELECT、WHERE (AND/OR)、ORDER BY (ASC/DESC)、LIMIT、
聚合: COUNT/SUM/AVG/MAX/MIN、SHOW TABLES
❌ 不支持: GROUP BY、JOIN、子查询、INSERT/UPDATE/DELETE

请写一条查询：<在此输入你的问题>
```

### stock_daily 表 Prompt

```
你是一个 SQL 专家。以下是我的数据库信息：

【表名】stock_daily
【存储】PostgreSQL，在 DataGrip 中使用

【列定义】
- trade_date (DATE): 交易日
- code (VARCHAR): 股票代码 (sh.xxx / sz.xxx)
- open/high/low/close (NUMERIC): 开盘/最高/最低/收盘价
- volume (BIGINT): 成交量
- amount (NUMERIC): 成交额
- turn (NUMERIC): 换手率(%)
- pct_chg (NUMERIC): 涨跌幅(%)
- is_st (INT): 0=正常, 1=ST
- stock_name (VARCHAR): 股票名称

【数据量】132 万行，5491 只股票，2025-05-06 ~ 2026-04-30
【引擎】标准 PostgreSQL，支持完整 SQL 语法

请写一条查询：<在此输入你的问题>
```

### 示例对话

> **用户**：查一下哪个客户花钱最多
>
> **LLM**：
> ```sql
> -- 注意：引擎不支持 GROUP BY，但可以通过排序来近似
> -- 单笔金额最大的前 10 笔
> SELECT customer_id, order_id, amount
> FROM orders
> ORDER BY amount DESC
> LIMIT 10;
> ```

---

## 引擎限制与注意事项

| 限制项 | 说明 |
|--------|------|
| **内存加载** | 全表读入内存，百万级以上数据建议用 PostgreSQL |
| **无 GROUP BY** | 聚合函数仅支持纯聚合（全表聚合），不支持分组 |
| **无 JOIN** | 单表查询，不支持多表关联 |
| **无事务** | CSV 文件存储，无 ACID 保证 |
| **只读** | 不支持 INSERT / UPDATE / DELETE |
| **类型有限** | 仅 INT / FLOAT / STRING，不支持日期/布尔/JSON 等 |
| **大小写** | SQL 关键字大小写不敏感，列名大小写敏感（CSV 列头为准） |
| **双引号** | 不支持用双引号包裹标识符 |

---

## 扩展指南

### 新增聚合函数

编辑 `src/parser/ast.py` 和 `src/engine/executor.py`：

```python
# 1. ast.py — 添加枚举
class AggFunc(Enum):
    MEDIAN = "MEDIAN"  # 新增

# 2. executor.py — 添加实现
def _eval_agg(self, agg, rows):
    if func == AggFunc.MEDIAN:
        vals = sorted([r[col] for r in rows if r[col] is not None])
        n = len(vals)
        return vals[n // 2] if n else None

# 3. lexer.py — 添加关键字
KEYWORDS["MEDIAN"] = TokenType.MEDIAN
```

### 新增存储引擎

实现与 `RowStore` 相同的接口即可：

```python
class MyStore:
    def __init__(self, data_dir: str): ...
    def exists(self, table: str) -> bool: ...
    def load_typed(self, table: str) -> tuple[list[str], list[dict]]: ...
    def list_tables(self) -> list[str]: ...
```

然后在 `Executor` 的 `execute()` 方法中添加分支即可接入。

### 新增 AST 节点

1. `ast.py` — 新增 dataclass
2. `parser.py` — 新增 `_parse_*` 方法
3. `executor.py` — 新增 `_eval_*` 方法
