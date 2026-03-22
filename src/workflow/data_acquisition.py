"""数据采集工作流

统一处理下载、解析、存储、报告的完整流程
"""

import re
from pathlib import Path
from typing import Optional, List, Dict, Any
import pandas as pd

from src.downloader.sycm import download_1688_products
from src.parser import ExcelParser
from src.database import Database


def extract_month_from_date_range(date_range: str) -> str:
    """
    从 dateRange 提取月份

    Args:
        date_range: 日期范围，格式 "2026-01-01|2026-01-31"

    Returns:
        月份，格式 "2026-01"
    """
    # dateRange 格式: "2026-01-01|2026-01-31" 或 "2026-01-01%7C2026-01-31" (URL 编码)
    decoded = date_range.replace("%7C", "|")
    start_date = decoded.split("|")[0]
    # start_date 格式: "2026-01-01"，提取 "YYYY-MM"
    return "-".join(start_date.split("-")[:2])


def generate_filename_from_date_range(date_range: str, page: int) -> str:
    """
    从 dateRange 生成文件名

    Args:
        date_range: 日期范围，格式 "2026-01-01|2026-01-31"
        page: 页码

    Returns:
        文件名，格式 "product_details_20260101_20260131_page_1.xls"
    """
    # dateRange 格式: "2026-01-01|2026-01-31" 或 "2026-01-01%7C2026-01-31" (URL 编码)
    decoded = date_range.replace("%7C", "|")
    dates = decoded.split("|")

    # 转换日期格式: 2026-01-01 -> 20260101
    start_date = dates[0].replace("-", "")
    end_date = dates[1].replace("-", "")

    return f"product_details_{start_date}_{end_date}_page_{page}.xls"


def acquire_data(
    start_page: int,
    total_pages: int,
    date_range: str,
    cookie: str,
    db_path: str | Path = "data/database_1688.db",
    downloads_dir: str | Path = "data/downloads/products",
    order_by: str = "payByrCnt",
    url_spm: str = "a360g.21173732.0.0.4877410cMj1uRB"
) -> Dict[str, Any]:
    """
    完整数据采集流程

    流程:
    1. 下载 Excel 文件
    2. 解析数据
    3. 添加 dateRange 字段
    4. 自动归档当前数据（如果月份不同）
    5. 存储到数据库（带变更检测）

    Args:
        start_page: 起始页码
        total_pages: 总页数
        date_range: 日期范围，格式 "2026-01-01|2026-01-31"
        cookie: 1688 Cookie
        db_path: 数据库路径
        downloads_dir: 下载目录
        order_by: 排序字段，默认 payByrCnt
        url_spm: URL 中的 spm 参数

    Returns:
        采集报告字典
    """
    downloads_dir = Path(downloads_dir)
    downloads_dir.mkdir(parents=True, exist_ok=True)

    # 1. 下载数据
    print(f"[下载数据] 页码: {start_page}-{start_page + total_pages - 1}")

    # 构建 URL 模板
    url_template = (
        "https://sycm.1688.com/ms/item/excel/itemDetailAllEx.json"
        f"?spm={url_spm}"
        "&device=0"
        f"&dateRange={date_range}"
        "&dateType=month"
        "&page={page}"
        "&order=desc"
        f"&orderBy={order_by}"
        "&keyword="
        "&itemType=all"
        "&isShowMyConcert=false"
    )

    # 生成文件名模板（使用新的命名规则）
    # 生成示例文件名来提取模板
    sample_filename = generate_filename_from_date_range(date_range, 1)
    # 将页码替换为 {page} 占位符
    filename_template = sample_filename.replace('_page_1', '_page_{page}')

    files, failed = download_1688_products(
        cookie=cookie,
        total_pages=total_pages,
        date_range=date_range,
        start_page=start_page,
        order_by=order_by,
        url_template=url_template,
        save_dir=downloads_dir
    )

    if not files:
        return {
            "status": "error",
            "message": "下载失败，未获取到任何文件",
            "files": []
        }

    print(f"  已下载 {len(files)} 个文件")

    # 2. 解析数据
    print(f"[解析数据]")
    all_offers = []
    all_details = []

    for file_path in files:
        parser = ExcelParser(file_path)
        parser.parse()
        all_offers.append(parser.get_offers())
        all_details.append(parser.get_offer_details())

    offers_df = pd.concat(all_offers, ignore_index=True)
    details_df = pd.concat(all_details, ignore_index=True)

    print(f"  解析完成: {len(details_df)} 条数据")

    # 3. 添加 dateRange 字段
    details_df["dateRange"] = date_range

    # 4. 存储到数据库（带变更检测）
    print(f"[存储数据]")
    db = Database(db_path)

    # 确保表已初始化（首次运行）
    try:
        db.get_stats()
    except Exception:
        db.init_tables()

    # 自动归档：在更新数据前，先将当前数据归档到历史表
    current_month = extract_month_from_date_range(date_range)
    archived_months = db.get_history_months()

    # 检查是否需要归档（如果当前月份还没归档过）
    if current_month not in archived_months:
        # 检查数据库中是否有数据需要归档
        stats = db.get_stats()
        if stats['detail_count'] > 0:
            # 获取当前数据的 dateRange
            current_data = db.get_offer_details()
            if not current_data.empty:
                current_date_range = current_data['dateRange'].iloc[0]
                current_data_month = extract_month_from_date_range(current_date_range)

                # 只有当前数据的月份与要插入的数据不同时，才归档
                if current_data_month \!= current_month:
                    print(f"  [自动归档] 将 {current_data_month} 数据归档到历史表")
                    archive_result = db.archive_month(current_data_month)
                    print(f"  已归档 {archive_result['archived']} 条记录")

    report = db.upsert_with_report(offers_df, details_df)

    print(f"  新增: {report['new']} 个")
    print(f"  修改: {report['modified']} 个")
    print(f"  无变化: {report['unchanged']} 个")

    # 5. 数据库统计
    stats = db.get_stats()
    archived_months = db.get_history_months()

    return {
        "status": "success",
        "files": [str(f) for f in files],
        "data_count": len(details_df),
        "new": report["new"],
        "modified": report["modified"],
        "unchanged": report["unchanged"],
        "modifications": report["modifications"],
        "db_stats": stats,
        "archived_months": archived_months
    }


def print_acquisition_report(report: Dict[str, Any]):
    """
    打印数据采集报告

    Args:
        report: acquire_data 返回的报告字典
    """
    print("
" + "=" * 70)
    print("[数据采集报告]")
    print("=" * 70)

    if report["status"] == "error":
        print(f"  [错误] {report['message']}")
        return

    print(f"
[文件处理]")
    for f in report["files"]:
        print(f"  - {Path(f).name}")

    print(f"
[数据统计]")
    print(f"  处理数据: {report['data_count']} 条")
    print(f"  新增 offer: {report['new']} 个")
    print(f"  修改 offer: {report['modified']} 个")
    print(f"  无变化 offer: {report['unchanged']} 个")

    if report["modifications"]:
        print(f"
[修改明细]")
        for mod in report["modifications"]:
            print(f"  offerId: {mod['offerId']}")
            print(f"    旧标题: {mod['old_title']}")
            print(f"    新标题: {mod['new_title']}")

    if report.get("archived_months"):
        print(f"
[归档信息]")
        print(f"  已归档月份: {', '.join(report['archived_months'])}")

    print(f"
[数据库统计]")
    print(f"  offers 表: {report['db_stats']['offer_count']} 条")
    print(f"  offer_details 表: {report['db_stats']['detail_count']} 条")

    print("
" + "=" * 70)
