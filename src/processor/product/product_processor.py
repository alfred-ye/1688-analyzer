"""
商品数据处理模块

功能：
1. 从 data/downloads/products 目录扫描商品 Excel 文件
2. 解析商品数据并存储到数据库
3. 支持数据归档
"""

import os
import sqlite3
import pandas as pd
from pathlib import Path
from datetime import datetime
from typing import List, Dict, Any
from dataclasses import dataclass

# 添加项目根目录到路径
import sys
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from parser.excel_parser import ExcelParser
from database.sqlite_db import Database


# ==================== 配置 ====================

PRODUCTS_DIR = Path("data/downloads/products")
DATABASE_PATH = Path("data/database_1688.db")


# ==================== 商品处理器 ====================

class ProductProcessor:
    """商品数据处理器"""

    def __init__(self, db_path: Path = DATABASE_PATH):
        self.db_path = db_path
        self.db: Database = None

    def connect(self):
        """连接数据库"""
        self.db = Database(self.db_path)
        # 确保表已初始化
        try:
            self.db.get_stats()
        except Exception:
            self.db.init_tables()

    def close(self):
        """关闭数据库连接（Database 使用上下文管理器，无需显式关闭）"""
        pass

    def scan_product_files(self) -> List[Path]:
        """
        扫描商品 Excel 文件

        文件名格式: product_details_YYYYMMDD_YYYYMMDD_page_N.xls
        """
        if not PRODUCTS_DIR.exists():
            print(f"目录不存在: {PRODUCTS_DIR}")
            return []

        files = list(PRODUCTS_DIR.glob('*.xls')) + list(PRODUCTS_DIR.glob('*.xlsx'))
        return sorted(files)

    def parse_product_file(self, file_path: Path) -> Dict[str, Any]:
        """
        解析商品 Excel 文件

        Returns:
            包含 offers_df 和 details_df 的字典
        """
        parser = ExcelParser(file_path)
        parser.parse()

        offers_df = parser.get_offers()
        details_df = parser.get_offer_details()

        return {
            'offers': offers_df,
            'details': details_df,
            'file_path': file_path
        }

    def process_files(self, files: List[Path] = None) -> Dict[str, Any]:
        """
        处理商品文件

        Args:
            files: 要处理的文件列表，如果为None则扫描所有文件

        Returns:
            处理报告
        """
        if files is None:
            files = self.scan_product_files()

        if not files:
            return {
                'status': 'error',
                'message': '未找到商品文件',
                'total_files': 0,
                'processed': 0
            }

        print(f"找到 {len(files)} 个商品文件")

        total_new = 0
        total_modified = 0
        total_unchanged = 0
        all_modifications = []

        for file_path in files:
            print(f"\n处理: {file_path.name}")
            try:
                # 解析文件
                data = self.parse_product_file(file_path)

                # 添加 dateRange 字段（从文件名提取）
                # 文件名格式: product_details_20260101_20260131_page_1.xls
                import re
                match = re.search(r'(\d{8})_(\d{8})', file_path.stem)
                if match:
                    date_range = f"{match.group(1)[:4]}-{match.group(1)[4:6]}-{match.group(1)[6:8]}|{match.group(2)[:4]}-{match.group(2)[4:6]}-{match.group(2)[6:8]}"
                    data['details']['dateRange'] = date_range
                    print(f"  日期范围: {date_range}")

                # 存储到数据库
                report = self.db.upsert_with_report(
                    data['offers'],
                    data['details']
                )

                print(f"  新增: {report['new']}, 修改: {report['modified']}, 无变化: {report['unchanged']}")

                total_new += report['new']
                total_modified += report['modified']
                total_unchanged += report['unchanged']
                all_modifications.extend(report.get('modifications', []))

            except Exception as e:
                print(f"  错误: {e}")

        # 获取数据库统计
        stats = self.db.get_stats()

        return {
            'status': 'success',
            'total_files': len(files),
            'processed': len(files),
            'new': total_new,
            'modified': total_modified,
            'unchanged': total_unchanged,
            'modifications': all_modifications,
            'db_stats': stats
        }

    def archive_month(self, month: str) -> Dict[str, Any]:
        """
        归档指定月份的数据

        Args:
            month: 月份，格式 "2026-01"

        Returns:
            归档报告
        """
        return self.db.archive_month(month)

    def get_history_months(self) -> List[str]:
        """获取已归档的月份列表"""
        return self.db.get_history_months()

    def get_stats(self) -> Dict[str, Any]:
        """获取数据库统计信息"""
        return self.db.get_stats()


# ==================== 工具函数 ====================

def process_products():
    """
    处理商品数据的主入口函数
    """
    processor = ProductProcessor()
    processor.connect()

    try:
        files = processor.scan_product_files()
        report = processor.process_files(files)

        # 打印报告
        print("\n" + "="*60)
        print("商品数据处理完成")
        print("="*60)
        print(f"处理文件数: {report['total_files']}")
        print(f"新增商品: {report['new']}")
        print(f"修改商品: {report['modified']}")
        print(f"无变化: {report['unchanged']}")

        if report.get('db_stats'):
            print(f"\n数据库统计:")
            print(f"  offers: {report['db_stats']['offer_count']}")
            print(f"  offer_details: {report['db_stats']['detail_count']}")
            if 'history_count' in report['db_stats']:
                print(f"  offer_details_history: {report['db_stats']['history_count']}")

        return report

    finally:
        processor.close()


if __name__ == '__main__':
    import sys
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
    process_products()
