"""批量解析脚本

读取 data/downloads/ 目录中的所有 xls 文件，
解析并存储到 SQLite 数据库

使用方式:
    python scripts/parse_all.py
"""

import sys
from pathlib import Path

# 添加项目根目录到路径
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.parser import ExcelParser
from src.database import Database


def parse_and_save(file_path: Path, db: Database, date_range: str = "") -> dict:
    """
    解析单个文件并保存到数据库

    Args:
        file_path: xls 文件路径
        db: 数据库实例
        date_range: 日期范围（可选）

    Returns:
        处理结果统计
    """
    print(f"  正在处理: {file_path.name}")

    try:
        # 解析文件
        parser = ExcelParser(file_path)
        parser.parse()

        # 获取 offer 信息和详情
        offers = parser.get_offers()
        details = parser.get_offer_details()

        # 添加 dateRange 列（如果提供）
        if date_range:
            details["dateRange"] = date_range
        else:
            # 如果没有提供，使用空字符串
            details["dateRange"] = ""

        # 保存到数据库
        result = db.insert_data(offers, details)

        return {
            "file": file_path.name,
            "status": "success",
            "row_count": parser.row_count,
            "offers_inserted": result["offers_inserted"],
            "details_inserted": result["details_inserted"],
        }
    except Exception as e:
        return {
            "file": file_path.name,
            "status": "error",
            "error": str(e)
        }


def main():
    print("=" * 70)
    print("1688-analyzer - 批量解析并存储到数据库")
    print("=" * 70)

    # 下载目录
    downloads_dir = Path("data/downloads")

    # 查找所有 xls 文件
    xls_files = sorted(downloads_dir.glob("*.xls"))

    if not xls_files:
        print("\n[错误] 未找到任何 xls 文件")
        print(f"  请先运行下载脚本下载数据到 {downloads_dir}")
        return 1

    print(f"\n[找到文件] 共 {len(xls_files)} 个 xls 文件")
    for f in xls_files:
        print(f"  - {f.name}")

    # 初始化数据库
    db_path = "data/database.db"
    print(f"\n[初始化数据库] {db_path}")
    db = Database(db_path)
    db.init_tables()

    # 批量处理
    print(f"\n[开始处理]")
    print("=" * 70)

    results = []
    for file_path in xls_files:
        result = parse_and_save(file_path, db)
        results.append(result)

        if result["status"] == "success":
            print(f"    [成功] {result['row_count']} 行, "
                  f"插入 offer: {result['offers_inserted']}, "
                  f"插入详情: {result['details_inserted']}")
        else:
            print(f"    [失败] {result['error']}")

    # 统计结果
    print("\n" + "=" * 70)
    print("[处理结果汇总]")
    print("=" * 70)

    success_count = sum(1 for r in results if r["status"] == "success")
    error_count = sum(1 for r in results if r["status"] == "error")
    total_rows = sum(r.get("row_count", 0) for r in results if r["status"] == "success")

    print(f"  处理文件: {len(xls_files)} 个")
    print(f"  成功: {success_count} 个")
    print(f"  失败: {error_count} 个")
    print(f"  总数据行: {total_rows} 行")

    # 数据库统计
    stats = db.get_stats()
    print(f"\n[数据库统计]")
    print(f"  offers 表记录数: {stats['offer_count']}")
    print(f"  offer_details 表记录数: {stats['detail_count']}")

    print("\n" + "=" * 70)
    print("批量处理完成!")
    print("=" * 70)

    return 0


if __name__ == "__main__":
    sys.exit(main())
