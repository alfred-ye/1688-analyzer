# -*- coding: utf-8 -*-
"""
按顺序导入产品数据并自动归档

导入顺序：
1. 2025-12月数据 → 导入到 offer_details
2. 归档 2025-12月 → 移动到 offer_details_history
3. 2026-01月数据 → 导入到 offer_details
4. 归档 2026-01月 → 移动到 offer_details_history
5. 2026-02月数据 → 导入到 offer_details（最终保留）
"""

import sys
import io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

from pathlib import Path
from datetime import datetime

# 添加项目根目录到路径
sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent))

from product_processor import ProductProcessor


def get_month_from_filename(filename: str) -> str:
    """从文件名提取月份，格式 YYYY-MM"""
    import re
    # 文件名格式: product_details_20251201_20251231_page_1.xls
    match = re.search(r'(\d{4})(\d{2})\d{2}_', filename)
    if match:
        return f"{match.group(1)}-{match.group(2)}"
    return None


def import_monthly_data_with_archive():
    """按月份顺序导入数据并自动归档"""

    processor = ProductProcessor()
    processor.connect()

    # 定义要导入的月份顺序
    months = ['2025-12', '2026-01', '2026-02']

    products_dir = Path(__file__).parent.parent.parent.parent / "data/downloads/products"

    print("="*60)
    print("产品数据导入与归档流程")
    print("="*60)

    for i, month in enumerate(months):
        print(f"\n{'='*60}")
        print(f"处理月份: {month}")
        print(f"{'='*60}")

        # 如果不是第一个月，先归档当前数据
        if i > 0:
            prev_month = months[i-1]
            print(f"\n[归档 {prev_month} 数据到 history 表]")
            archive_result = processor.archive_month(prev_month)
            print(f"  已归档 {archive_result.get('archived', 0)} 条记录")

        # 查找该月份的文件
        # 2025-12 -> 202512
        month_pattern = month.replace('-', '')
        month_files = []
        for file_path in products_dir.glob('*.xls'):
            # 检查文件名中是否包含月份模式（例如 202512）
            if month_pattern in file_path.name:
                month_files.append(file_path)

        month_files = sorted(month_files)

        if not month_files:
            print(f"  未找到 {month} 的数据文件")
            continue

        print(f"\n[导入 {month} 数据]")
        print(f"  找到 {len(month_files)} 个文件")

        # 处理该月的所有文件
        for file_path in month_files:
            print(f"\n  处理: {file_path.name}")
            try:
                data = processor.parse_product_file(file_path)

                # 添加 dateRange 字段
                import re
                match = re.search(r'(\d{8})_(\d{8})', file_path.stem)
                if match:
                    date_range = f"{match.group(1)[:4]}-{match.group(1)[4:6]}-{match.group(1)[6:8]}|{match.group(2)[:4]}-{match.group(2)[4:6]}-{match.group(2)[6:8]}"
                    data['details']['dateRange'] = date_range

                # 存储到数据库
                report = processor.db.upsert_with_report(
                    data['offers'],
                    data['details']
                )

                print(f"    新增: {report['new']}, 修改: {report['modified']}, 无变化: {report['unchanged']}")

            except Exception as e:
                print(f"    错误: {e}")
                import traceback
                traceback.print_exc()

    # 获取最终统计
    print(f"\n{'='*60}")
    print("导入完成 - 最终统计")
    print(f"{'='*60}")

    stats = processor.get_stats()

    print(f"\n数据库统计:")
    print(f"  offers: {stats['offer_count']}")
    print(f"  offer_details: {stats['detail_count']}")
    print(f"  offer_details_history: {stats['history_count']}")

    # 查看 history 表的月份分布
    print(f"\nHistory 表月份分布:")
    conn = processor.db._get_connection().__enter__()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT month, COUNT(*) as count
        FROM offer_details_history
        GROUP BY month
        ORDER BY month
    ''')
    for row in cursor.fetchall():
        print(f"  {row[0]}: {row[1]} 条记录")
    conn.close()

    processor.close()

    print(f"\n{'='*60}")
    print("流程完成！")
    print(f"{'='*60}")


if __name__ == '__main__':
    import_monthly_data_with_archive()
