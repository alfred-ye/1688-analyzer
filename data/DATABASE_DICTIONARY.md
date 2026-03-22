# 1688 数据库字典

## 快速开始

如果您是第一次使用这个数据库，按以下步骤快速了解：

```sql
-- 步骤1：了解这是什么数据库
SELECT * FROM __metadata__ WHERE key = 'description';

-- 步骤2：查看有哪些表
SELECT name FROM sqlite_master WHERE type='table' ORDER BY name;

-- 步骤3：查看字段含义（中文说明）
SELECT field_name, chinese_name, description, example
FROM __field_descriptions__
WHERE table_name = 'offer_details'
ORDER BY field_name;

-- 步骤4：查看数据示例
SELECT * FROM offer_details LIMIT 1;
```

## 概述

本数据库存储从 1688 平台采集的商品数据，包含当前数据和历史快照。

### 数据库设计原则

- **offer_details**: 始终存储**最新一个月**的数据（当前是 2026-02）
- **offer_details_history**: 存储所有月份的历史快照（2025-12, 2026-01...）
- 自动归档：每次采集新月份数据时，自动将当前数据归档到历史表

## 特殊表

### __metadata__ 表

数据库级别的元数据说明。

| 字段名 | 说明 |
|--------|------|
| database_name | 数据库名称 |
| version | 数据库版本 |
| description | 数据库说明 |
| documentation | 文档位置提示 |

### __field_descriptions__ 表

字段级别的中文说明，帮助理解每个字段的含义。

| 字段名 | 说明 |
|--------|------|
| table_name | 表名 |
| field_name | 字段名 |
| chinese_name | 中文名称 |
| description | 字段说明 |
| example | 示例值 |

**使用示例**：
```sql
-- 查看某个字段的中文名称
SELECT chinese_name, description
FROM __field_descriptions__
WHERE table_name = 'offer_details' AND field_name = 'uv';
-- 结果：访客数 - 访问页面的唯一访客数量
```

## 表结构

### 1. offers 表

商品基础信息表。

| 字段名 | 类型 | 说明 | 示例 |
|--------|------|------|------|
| offerId | TEXT | 商品ID（主键） | 688127216029 |
| offerTitle | TEXT | 商品标题 | KK300A2000V平板式电抗器... |

### 2. offer_details 表

商品详细信息表（**仅存储最新数据**）。

| 字段名 | 类型 | 说明 | 示例 |
|--------|------|------|------|
| offerId | TEXT | 商品ID（主键） | 688127216029 |
| offerTitle | TEXT | 商品标题 | KK300A2000V平板式电抗器... |
| dateRange | TEXT | 日期范围 | 2026-02-01\|2026-02-28 |
| itemRevealCnt | TEXT | 展现次数 | 2172 |
| itemAdRevealCnt | TEXT | 广告展现次数 | 591 |
| uv | TEXT | 访客数 | 3 |
| pv | TEXT | 浏览量 | 4 |
| itemAdGuidPv | TEXT | 广告点击次数 | 1 |
| clickRate | TEXT | 点击转化率 | 0.18% |
| detailJumpRate | TEXT | 详情页跳失率 | 50.00% |
| remainTime | TEXT | 平均停留时长（秒） | 23 |
| placeOrderByrCnt | TEXT | 下单买家数 | 0 |
| crtOrdAmt | TEXT | 下单金额 | 0 |
| crtOrdItemQty | TEXT | 下单商品件数 | 0 |
| payByrCnt | TEXT | 支付买家数 | 0 |
| payAmt | TEXT | 支付金额 | 0 |
| payItemQty | TEXT | 支付商品件数 | 0 |
| payNewByrCnt | TEXT | 支付新买家数 | 0 |
| payOldByrCnt | TEXT | 支付老买家数 | - |
| payRate | TEXT | 支付转化率 | - |
| perByrAmt | TEXT | 客单价 | - |
| perPayCnt | TEXT | 人均购买件数 | 0 |
| itemAvgPayAmt | TEXT | 件单价 | 0 |
| cltByrCnt | TEXT | 收藏人数 | 0 |
| additionByrCnt | TEXT | 加购人数 | 0 |
| additionItemQty | TEXT | 加购件数 | 0 |
| shopCartByrCnt | TEXT | 通过购物车支付的买家数 | 0 |
| shopCartAmt | TEXT | 通过购物车支付的金额 | 0 |
| visitCartRate | TEXT | 加购转化率 | 0.00% |
| visitCltRate | TEXT | 收藏转化率 | 0.00% |

### 3. offer_details_history 表

商品历史快照表（**存储所有月份的历史数据**）。

在 offer_details 的所有字段基础上，额外增加：

| 字段名 | 类型 | 说明 | 示例 |
|--------|------|------|------|
| snapshot_date | TEXT | 快照日期 | 2026-03-01 |
| month | TEXT | 归属月份 | 2026-02 |
| offerId | TEXT | 商品ID（联合主键） | 688127216029 |
| ... | ... | (其他字段同 offer_details) | ... |

**主键**: (offerId, snapshot_date)

## 数据更新逻辑

1. **offer_details** 始终存储**最新一个月**的数据
2. 每次采集新月份数据时，自动将当前数据归档到 **offer_details_history**
3. 采集流程：下载 → 解析 → **自动归档旧数据** → 存储新数据

## 数据示例

```sql
-- 查询当前数据（2026-02）
SELECT * FROM offer_details WHERE offerId = '688127216029';

-- 查询历史数据
SELECT * FROM offer_details_history
WHERE offerId = '688127216029'
ORDER BY month;

-- 查询某个月的所有数据
SELECT * FROM offer_details_history WHERE month = '2026-01';

-- 对比两个月的数据变化
SELECT
    h1.offerId,
    h1.payAmt as jan_pay,
    h2.payAmt as feb_pay
FROM offer_details_history h1
JOIN offer_details_history h2 ON h1.offerId = h2.offerId
WHERE h1.month = '2026-01' AND h2.month = '2026-02';
```

## 字段说明

### 金额字段
- 所有金额字段存储为 TEXT，可能为空字符串 "-"
- 使用时需转换为数值类型

### 百分比字段
- clickRate, payRate, visitCartRate, visitCltRate 包含 "%" 符号
- 示例: "14.29%"

### 特殊值
- "-": 表示无数据或未定义
- 空字符串: 数据缺失

## 文件位置

- 数据库文件: `data/database_1688.db`
- 下载文件: `data/downloads/product_details_YYYYMMDD_YYYYMMDD_page_N.xls`

## 技术栈

- 数据库: SQLite 3
- Python 库: pandas, sqlite3
