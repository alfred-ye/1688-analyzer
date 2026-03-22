"""1688 商品数据批量下载脚本

使用方式:
    python scripts/download.py

输入参数:
    - 起始页码 (默认 1)
    - 总页数
    - 日期范围 (默认 2026-01-01|2026-01-31)
"""

import sys
from pathlib import Path

# 添加项目根目录到路径
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.downloader.sycm import download_1688_products


# 当前有效的 Cookie
COOKIE = """  # 请填入你的 Cookie


def print_progress(page: int, total: int, path: Path, error: str = None):
    """打印下载进度"""
    if error:
        print(f"  [{page}/{total}] [失败] {error}")
    else:
        file_size = path.stat().st_size
        print(f"  [{page}/{total}] [成功] {path.name} ({file_size:,} 字节)")


def main():
    print("=" * 70)
    print("1688 商品数据批量下载工具")
    print("=" * 70)

    if not COOKIE or COOKIE.strip() == '':
        print("[错误] 请先配置 COOKIE!")
        return 1

    print("
[配置信息]")
    print(f"  Cookie: {COOKIE[:50]}...")

    # 获取下载参数
    print("
[下载参数]")
    try:
        start_input = input("起始页码 (默认 1): ").strip()
        start_page = int(start_input) if start_input else 1

        total_input = input("总页数: ").strip()
        if not total_input:
            print("[错误] 必须输入总页数!")
            return 1
        total_pages = int(total_input)

        if total_pages <= 0:
            print("[错误] 总页数必须大于 0!")
            return 1

        date_range = input("日期范围 (默认 2026-01-01|2026-01-31): ").strip()
        if not date_range:
            date_range = "2026-01-01|2026-01-31"

    except ValueError:
        print("[错误] 输入必须是数字!")
        return 1
    except EOFError:
        print("[错误] 非交互模式无法运行!")
        return 1

    # 开始批量下载
    print("
" + "=" * 70)
    print(f"开始下载: 第 {start_page}-{start_page + total_pages - 1} 页 (共 {total_pages} 页)")
    print(f"日期范围: {date_range}")
    print("=" * 70 + "
")

    results, failed = download_1688_products(
        cookie=COOKIE,
        total_pages=total_pages,
        date_range=date_range,
        start_page=start_page,
        progress_callback=print_progress
    )

    # 输出结果统计
    print("
" + "=" * 70)
    print("下载完成!")
    print(f"  成功: {len(results)}/{total_pages} 页")
    if failed:
        print(f"  失败: {len(failed)} 页")
        for page, error in failed:
            print(f"    - 第 {page} 页: {error}")
    print(f"  保存位置: data/downloads/products/")
    print("=" * 70)

    return 0


if __name__ == "__main__":
    sys.exit(main())
