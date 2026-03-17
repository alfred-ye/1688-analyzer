"""数据采集脚本

完整数据采集流程：下载 → 解析 → 存储 → 报告

使用方式:
    python scripts/acquire.py --start-page 1 --total-pages 10 --date-range "2026-01-01|2026-01-31"
"""

import sys
import argparse
from pathlib import Path

# 添加项目根目录到路径
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.workflow import acquire_data, print_acquisition_report


# 默认 Cookie（请替换为实际值）
DEFAULT_COOKIE = ""


def main():
    parser = argparse.ArgumentParser(description="1688 数据采集工具")

    parser.add_argument(
        "--start-page",
        type=int,
        required=True,
        help="起始页码"
    )

    parser.add_argument(
        "--total-pages",
        type=int,
        required=True,
        help="总页数"
    )

    parser.add_argument(
        "--date-range",
        type=str,
        required=True,
        help='日期范围，格式 "YYYY-MM-DD|YYYY-MM-DD"'
    )

    parser.add_argument(
        "--cookie",
        type=str,
        default=DEFAULT_COOKIE,
        help="1688 Cookie（默认使用脚本中的默认值）"
    )

    parser.add_argument(
        "--db-path",
        type=str,
        default="data/database.db",
        help="数据库路径（默认: data/database.db）"
    )

    parser.add_argument(
        "--downloads-dir",
        type=str,
        default="data/downloads",
        help="下载目录（默认: data/downloads）"
    )

    parser.add_argument(
        "--auto-archive",
        action="store_true",
        help="自动归档上月数据"
    )

    args = parser.parse_args()

    print("=" * 70)
    print("1688-analyzer - 数据采集")
    print("=" * 70)

    print(f"\n[配置信息]")
    print(f"  起始页码: {args.start_page}")
    print(f"  总页数: {args.total_pages}")
    print(f"  日期范围: {args.date_range}")
    print(f"  数据库: {args.db_path}")
    print(f"  下载目录: {args.downloads_dir}")
    print(f"  自动归档: {'是' if args.auto_archive else '否'}")

    # 执行数据采集
    report = acquire_data(
        start_page=args.start_page,
        total_pages=args.total_pages,
        date_range=args.date_range,
        cookie=args.cookie,
        db_path=args.db_path,
        downloads_dir=args.downloads_dir,
        auto_archive=args.auto_archive
    )

    # 打印报告
    print_acquisition_report(report)

    return 0 if report["status"] == "success" else 1


if __name__ == "__main__":
    sys.exit(main())
