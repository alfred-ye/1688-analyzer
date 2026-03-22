"""数据归档脚本

将当前 offer_details 数据归档到历史快照表

使用方式:
    python scripts/archive.py --month 2026-01
"""

import sys
import argparse
from pathlib import Path
from datetime import datetime

# 添加项目根目录到路径
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.database import Database


def main():
    parser = argparse.ArgumentParser(description="1688 数据归档工具")

    parser.add_argument(
        "--month",
        type=str,
        required=True,
        help='归档月份，格式 "YYYY-MM"'
    )

    parser.add_argument(
        "--snapshot-date",
        type=str,
        default=None,
        help='快照日期，格式 "YYYY-MM-DD"（默认为月份最后一天）'
    )

    parser.add_argument(
        "--db-path",
        type=str,
        default="data/database_1688.db",
        help="数据库路径（默认: data/database_1688.db）"
    )

    args = parser.parse_args()

    print("=" * 70)
    print("1688-analyzer - 数据归档")
    print("=" * 70)

    # 验证月份格式
    try:
        datetime.strptime(args.month, "%Y-%m")
    except ValueError:
        print(f"\n[错误] 月份格式错误: {args.month}")
        print("  正确格式: YYYY-MM (例如: 2026-01)")
        return 1

    # 验证快照日期格式
    if args.snapshot_date:
        try:
            datetime.strptime(args.snapshot_date, "%Y-%m-%d")
        except ValueError:
            print(f"\n[错误] 日期格式错误: {args.snapshot_date}")
            print("  正确格式: YYYY-MM-DD (例如: 2026-01-31)")
            return 1

    print(f"\n[配置信息]")
    print(f"  归档月份: {args.month}")
    print(f"  快照日期: {args.snapshot_date or '自动（月份最后一天）'}")
    print(f"  数据库: {args.db_path}")

    # 初始化数据库
    db = Database(args.db_path)

    # 检查数据库是否有数据
    stats = db.get_stats()
    print(f"\n[当前数据]")
    print(f"  offer_details 记录数: {stats['detail_count']}")

    if stats['detail_count'] == 0:
        print("\n[错误] offer_details 表为空，无法归档")
        return 1

    # 检查是否已归档
    archived_months = db.get_history_months()
    if args.month in archived_months:
        print(f"\n[警告] 月份 {args.month} 已存在归档数据")
        response = input("  是否覆盖？(y/N): ")
        if response.lower() != 'y':
            print("  已取消")
            return 0

    # 执行归档
    print(f"\n[开始归档]")
    result = db.archive_month(args.month, args.snapshot_date)

    print(f"\n[归档完成]")
    print(f"  已归档: {result['archived']} 条记录")

    # 更新后的归档列表
    archived_months = db.get_history_months()
    print(f"\n[已归档月份]")
    for m in archived_months:
        print(f"  - {m}")

    print("\n" + "=" * 70)
    print("归档完成!")
    print("=" * 70)

    return 0


if __name__ == "__main__":
    sys.exit(main())
