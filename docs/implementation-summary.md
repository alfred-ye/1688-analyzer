# 1688-analyzer 实现总结

## 已实现功能

### 1. 数据库增强 (src/database/sqlite_db.py)

#### 新增字段
- `dateRange`: 日期范围追踪字段，添加到 `offer_details` 表

#### 新增历史表
- `offer_details_history`: 月度快照历史表
  - 字段: snapshot_date, month, + 所有 offer_details 字段
  - 主键: (offerId, snapshot_date)
  - 索引: month, offerId

#### 新增方法

**Database 类方法:**
```python
# 单条数据查询
get_offer(offer_id) -> Optional[Dict]
get_offer_detail(offer_id) -> Optional[Dict]

# Upsert 带变更检测
upsert_with_report(offers_df, details_df) -> Dict:
  返回: {
    "new": int,           # 新增数量
    "modified": int,      # 修改数量
    "unchanged": int,     # 无变化数量
    "modifications": [    # 修改明细
      {
        "offerId": str,
        "old_title": str,
        "new_title": str
      }
    ]
  }

# 月度归档
archive_month(month, snapshot_date=None) -> Dict:
  参数:
    month: "YYYY-MM"
    snapshot_date: "YYYY-MM-DD" (可选)
  返回: {"archived": int}

# 历史数据查询
get_history(month=None, offer_id=None) -> pd.DataFrame
get_history_months() -> List[str]  # 返回已归档月份列表
```

### 2. 数据采集工作流 (src/workflow/data_acquisition.py)

#### 核心函数
```python
acquire_data(
    start_page: int,
    total_pages: int,
    date_range: str,        # "2026-01-01|2026-01-31"
    cookie: str,
    db_path: str = "data/database_1688.db",
    downloads_dir: str = "data/downloads",
    auto_archive: bool = False
) -> Dict[str, Any]
```

#### 流程
1. 下载 Excel 文件 (BatchDownloader)
2. 解析数据 (ExcelParser)
3. 添加 dateRange 字段
4. 存储到数据库 (带变更检测)
5. 可选: 自动归档上月数据

#### 辅助函数
```python
extract_month_from_date_range(date_range: str) -> str
  # "2026-01-01|2026-01-31" -> "2026-01"

print_acquisition_report(report: Dict)
  # 打印格式化的采集报告
```

### 3. 入口脚本

#### scripts/acquire.py - 数据采集脚本
```bash
# 基本用法
python scripts/acquire.py \
    --start-page 1 \
    --total-pages 10 \
    --date-range "2026-01-01|2026-01-31" \
    --cookie "your_cookie_here"

# 自动归档
python scripts/acquire.py \
    --start-page 1 \
    --total-pages 10 \
    --date-range "2026-01-01|2026-01-31" \
    --cookie "your_cookie_here" \
    --auto-archive
```

#### scripts/archive.py - 数据归档脚本
```bash
# 基本用法
python scripts/archive.py --month 2026-01

# 指定快照日期
python scripts/archive.py --month 2026-01 --snapshot-date 2026-01-31
```

#### scripts/parse_all.py - 批量解析脚本（已更新）
```bash
# 解析所有下载的 xls 文件
python scripts/parse_all.py
```

## 使用示例

### 1. 完整数据采集流程

```bash
# 下载并存储 2026 年 1 月数据
python scripts/acquire.py \
    --start-page 1 \
    --total-pages 5 \
    --date-range "2026-01-01|2026-01-31" \
    --cookie "your_cookie" \
    --auto-archive
```

**输出示例:**
```
[下载数据] 页码: 1-5
  已下载 5 个文件
[解析数据]
  解析完成: 100 条数据
[存储数据]
  新增: 100 个
  修改: 0 个
  无变化: 0 个
[归档数据] 月份: 2026-01
  已归档 100 条记录
```

### 2. 查询变更报告

```python
from src.database import Database

db = Database("data/database_1688.db")
report = db.upsert_with_report(offers_df, details_df)

print(f"新增: {report['new']}")
print(f"修改: {report['modified']}")

for mod in report['modifications']:
    print(f"  {mod['offerId']}: {mod['old_title']} -> {mod['new_title']}")
```

### 3. 月度归档

```bash
# 手动归档当前数据到 2026-01
python scripts/archive.py --month 2026-01
```

```python
from src.database import Database

db = Database("data/database_1688.db")

# 归档到指定月份
result = db.archive_month("2026-01")
print(f"已归档 {result['archived']} 条记录")

# 查询已归档月份
months = db.get_history_months()
print(months)  # ['2026-01', '2026-02']

# 查询某月历史数据
history = db.get_history(month="2026-01")
print(f"2026-01 有 {len(history)} 条记录")

# 查询某个 offer 的历史
offer_history = db.get_history(offer_id="123456789")
```

### 4. 历史数据对比

```sql
-- 查询某个 offer 的月度趋势
SELECT month,
       payAmt,
       payByrCnt,
       payRate
FROM offer_details_history
WHERE offerId = '123456789'
ORDER BY month;

-- 对比两个月的数据变化
SELECT
    h1.offerId,
    h1.payAmt as old_payAmt,
    h2.payAmt as new_payAmt
FROM offer_details_history h1
JOIN offer_details_history h2
    ON h1.offerId = h2.offerId
WHERE h1.month = '2026-01'
  AND h2.month = '2026-02'
  AND h1.payAmt != h2.payAmt;
```

## 数据库表结构

### offers 表
```sql
CREATE TABLE offers (
    offerId TEXT PRIMARY KEY,
    offerTitle TEXT
);
```

### offer_details 表
```sql
CREATE TABLE offer_details (
    offerId TEXT PRIMARY KEY,
    offerTitle TEXT,
    dateRange TEXT,
    itemRevealCnt TEXT,
    -- ... 共 30 个字段
);
```

### offer_details_history 表
```sql
CREATE TABLE offer_details_history (
    snapshot_date TEXT,
    month TEXT,
    offerId TEXT,
    offerTitle TEXT,
    dateRange TEXT,
    -- ... 所有 offer_details 字段
    PRIMARY KEY (offerId, snapshot_date)
);

CREATE INDEX idx_history_month ON offer_details_history(month);
CREATE INDEX idx_history_offer ON offer_details_history(offerId);
```

## 导出的常量

```python
from src.database import (
    OFFER_COLUMNS,        # ["offerId", "offerTitle"]
    OFFER_DETAIL_COLUMNS, # 30 个字段列表
    HISTORY_COLUMNS       # 32 个字段列表（包含快照元数据）
)
```

## 测试结果

所有功能已测试通过:

```
=== Testing database schema ===
HISTORY_COLUMNS count: 32
Database initialized successfully

=== Testing upsert_with_report ===
New: 0, Modified: 0, Unchanged: 60

=== Testing modification detection ===
Modified: 1, Unchanged: 59
Modifications found: 1

=== Testing archive_month ===
Archived: 60 records
Archived months: ['2026-01', '2026-02']

=== All tests completed successfully! ===
```

## 文件清单

### 新增文件
- src/workflow/data_acquisition.py - 数据采集工作流
- scripts/acquire.py - 数据采集入口脚本
- scripts/archive.py - 数据归档入口脚本
- docs/archival-design.md - 归档系统设计文档
- docs/implementation-summary.md - 本文档

### 修改文件
- src/database/sqlite_db.py - 新增历史表、upsert、归档方法
- src/database/__init__.py - 导出新增常量
- src/workflow/__init__.py - 导出工作流函数
- scripts/parse_all.py - 支持 dateRange 字段

## 下一步建议

1. **数据分析模块**: 基于 history 数据实现趋势分析
2. **自动化任务**: 定时采集和归档（使用 cron 或 schedule）
3. **数据可视化**: 生成图表展示月度变化
4. **告警系统**: 检测异常数据变化（如支付金额骤降）
5. **导出功能**: 导出历史数据为 Excel 或 CSV
