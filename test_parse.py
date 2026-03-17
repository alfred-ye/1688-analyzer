"""测试 Excel 解析功能"""

import sys
from pathlib import Path

# 添加 src 到路径
sys.path.insert(0, str(Path(__file__).parent))

from src.parser import ExcelParser


def main():
    print("=" * 70)
    print("1688-analyzer - Excel 解析测试")
    print("=" * 70)

    file_path = "data/downloads/page_1.xls"

    print(f"\n[解析文件] {file_path}")

    # 创建解析器
    parser = ExcelParser(file_path)

    # 解析文件
    data = parser.parse()

    print(f"\n[文件信息]")
    print(f"  表头列数: {len(parser.header)}")
    print(f"  数据行数: {parser.row_count}")

    # 获取 offer 信息
    print(f"\n[Offer 信息]")
    offers = parser.get_offers()
    print(f"  共 {len(offers)} 条 offer")

    # 获取 offer 详情
    print(f"\n[Offer 详情信息]")
    details = parser.get_offer_details()
    print(f"  字段数: {len(details.columns)}")

    # 显示第一条完整数据
    print(f"\n[第一条数据完整输出]")
    print("=" * 70)
    first_row = details.iloc[0]
    for col in details.columns:
        value = first_row[col]
        print(f"  {col:25} : {value}")
    print("=" * 70)

    print("\n" + "=" * 70)
    print("解析完成!")
    print("=" * 70)

    return 0


if __name__ == "__main__":
    sys.exit(main())
