# 月度归档系统设计方案

## 一、需求回顾

1. **日期范围追踪**: 从 URL 提取 `dateRange` 参数并存储
2. **Upsert 报告**: 识别新增 vs 修改的 offer（offerTitle 变化）
3. **月度快照**: 保存 offer_details 的历史快照

## 二、dateRange 追踪设计

### URL 格式分析
当前 URL 模板:
```
https://s.1688.com/youlan/pagelist.htm?dateRange=2026-01-01|2026-01-31&page=1
```

### 数据库修改
**在 `offer_details` 表添加字段**:
```sql
ALTER TABLE offer_details ADD COLUMN dateRange TEXT;
```

### 提取逻辑
```python
# src/utils/url_builder.py
def get_date_range(url: str) -> str:
    """从 URL 提取 dateRange 参数"""
    return UrlTemplate.from_string(url).get_param("dateRange")  # "2026-01-01|2026-01-31"
```

## 三、Upsert 报告设计

### 变更检测逻辑
```python
# 检测 offerId 是否已存在
existing = db.get_offer(offer_id)
if existing:
    if existing["offerTitle"] != new_title:
        return "modified"  # 标题变更
    else:
        return "unchanged"  # 无变化
else:
    return "new"  # 新增
```

### 报告输出格式
```
[数据采集报告]
  新增 offer: 15 个
  修改 offer: 3 个
  无变化 offer: 42 个
  总计: 60 个

[修改明细]
  offerId: 123456789
    旧标题: 原商品名称
    新标题: 新商品名称
```

### offers 表同步
当检测到 `offerTitle` 变化时，同步更新 `offers` 表:
```sql
UPDATE offers SET offerTitle = ? WHERE offerId = ?
```

## 四、月度归档设计（核心）

### 方案对比

| 方案 | 优点 | 缺点 | 推荐度 |
|------|------|------|--------|
| **A. 独立月度表** | 查询性能好，表结构简单 | 表数量增长，跨月查询复杂 | ⭐⭐⭐ |
| **B. 单表 + month 列** | 跨月查询简单，统一管理 | 数据量大时性能下降 | ⭐⭐⭐⭐⭐ |
| **C. 混合方案** | 兼顾性能和灵活性 | 实现复杂度高 | ⭐⭐⭐⭐ |

### **推荐方案：单表 + month 列（方案B）**

#### 表结构设计
```sql
CREATE TABLE offer_details_history (
    -- 主键字段
    offerId TEXT,
    snapshot_date TEXT,              -- 快照日期，格式: YYYY-MM-DD
    month TEXT,                      -- 归属月份，格式: YYYY-MM

    -- 数据字段（与 offer_details 相同）
    offerTitle TEXT,
    itemRevealCnt TEXT,
    itemAdRevealCnt TEXT,
    uv TEXT,
    pv TEXT,
    itemAdGuidPv TEXT,
    clickRate TEXT,
    detailJumpRate TEXT,
    remainTime TEXT,
    placeOrderByrCnt TEXT,
    crtOrdAmt TEXT,
    crtOrdItemQty TEXT,
    payByrCnt TEXT,
    payAmt TEXT,
    payItemQty TEXT,
    payNewByrCnt TEXT,
    payOldByrCnt TEXT,
    payRate TEXT,
    perByrAmt TEXT,
    perPayCnt TEXT,
    itemAvgPayAmt TEXT,
    cltByrCnt TEXT,
    additionByrCnt TEXT,
    additionItemQty TEXT,
    shopCartByrCnt TEXT,
    shopCartAmt TEXT,
    visitCartRate TEXT,
    visitCltRate TEXT,
    dateRange TEXT,

    PRIMARY KEY (offerId, snapshot_date)
);

-- 索引优化
CREATE INDEX idx_history_month ON offer_details_history(month);
CREATE INDEX idx_history_offer ON offer_details_history(offerId);
```

#### 归档触发时机
```python
# 选项1: 手动触发
python scripts/archive_month.py --month 2026-01

# 选项2: 自动触发（数据采集时检测新月份）
if current_month != last_archived_month:
    archive_previous_month()
```

#### 归档流程
```python
def archive_month(month: str):
    """
    归档指定月份的数据

    Args:
        month: 月份，格式 "2026-01"
    """
    # 1. 从 offer_details 读取当前数据
    current_data = db.get_offer_details()

    # 2. 添加快照元数据
    current_data["snapshot_date"] = last_day_of_month(month)
    current_data["month"] = month

    # 3. 插入 offer_details_history
    db.insert_history(current_data)

    # 4. 报告
    print(f"已归档 {len(current_data)} 条记录到 {month}")
```

#### 查询示例
```sql
-- 查询某个 offer 的历史数据
SELECT * FROM offer_details_history
WHERE offerId = '123456789'
ORDER BY snapshot_date;

-- 查询某个月的所有数据
SELECT * FROM offer_details_history
WHERE month = '2026-01';

-- 对比两个月的数据变化
SELECT
    h1.offerId,
    h1.payAmt as old_payAmt,
    h2.payAmt as new_payAmt,
    h2.payAmt - h1.payAmt as delta
FROM offer_details_history h1
JOIN offer_details_history h2
    ON h1.offerId = h2.offerId
WHERE h1.month = '2026-01' AND h2.month = '2026-02';
```

## 五、数据采集工作流设计

### 统一入口
```
src/workflow/
  ├── __init__.py
  └── data_acquisition.py
```

### 核心函数
```python
def acquire_data(
    start_page: int,
    total_pages: int,
    date_range: str,  # "2026-01-01|2026-01-31"
    auto_archive: bool = False
) -> dict:
    """
    完整数据采集流程

    1. 下载 → 2. 解析 → 3. 存储 → 4. 报告
    """
    # 1. 下载
    downloader = BatchDownloader(cookie=COOKIE)
    files = downloader.download_1688(start_page, total_pages)

    # 2. 解析
    all_offers = []
    all_details = []
    for file_path in files:
        parser = ExcelParser(file_path)
        parser.parse()
        all_offers.append(parser.get_offers())
        all_details.append(parser.get_offer_details())

    offers_df = pd.concat(all_offers)
    details_df = pd.concat(all_details)

    # 3. 添加 dateRange
    details_df["dateRange"] = date_range

    # 4. 存储 + 变更检测
    report = db.upsert_with_report(offers_df, details_df)

    # 5. 可选：自动归档
    if auto_archive:
        db.archive_month(extract_month_from_date_range(date_range))

    return report
```

## 六、使用示例

```bash
# 1. 下载 2026年1月数据
python scripts/acquire.py \
    --start-page 1 \
    --total-pages 10 \
    --date-range "2026-01-01|2026-01-31"

# 2. 归档上月数据
python scripts/archive.py --month 2026-01

# 3. 查看历史趋势
python scripts/analyze.py --offer-id 123456789 --months 3
```

## 七、待确认问题

1. **归档频率**: 每月自动归档，还是手动触发？
2. **保留策略**: 历史数据是否需要保留期限（如1年后删除）？
3. **快照时间**: 月初、月未，还是采集时作为快照时间？
4. **冲突处理**: 同一 offerId 在同一个月多次采集，是否保留最新或全部？

---

请确认以上设计方案，我将基于此进行完整实现。
