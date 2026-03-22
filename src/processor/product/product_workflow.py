# -*- coding: utf-8 -*-
"""
商品数据处理工作流
"""

import sys
from pathlib import Path
from datetime import datetime
from typing import Dict, Any, Optional

sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent))

from src.processor.product.product_processor import ProductProcessor, PRODUCTS_DIR


class ProductWorkflow:
    """商品数据处理工作流"""

    def __init__(self, db_path: Optional[Path] = None):
        if db_path is None:
            from src.processor.product.product_processor import DATABASE_PATH
            db_path = DATABASE_PATH
        self.processor = ProductProcessor(db_path)

    def run(self, files=None) -> Dict[str, Any]:
        print("=" * 60)
        print("商品数据处理工作流")
        print("=" * 60)
        print(f"开始时间: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}")

        self.processor.connect()

        try:
            before_stats = self._get_full_stats()
            print(f"
数据目录: {PRODUCTS_DIR}")
            report = self.processor.process_files(files)
            self._print_summary(report, before_stats)
            return report
        finally:
            print(f"
结束时间: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}")
            print("=" * 60)

    def _get_full_stats(self) -> Dict[str, Any]:
        import sqlite3
        stats = self.processor.get_stats()
        with sqlite3.connect(self.processor.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT COUNT(*) as count FROM offer_details_history")
            history_count = cursor.fetchone()[0]
            stats["history_count"] = history_count
        return stats

    def _print_summary(self, report: Dict[str, Any], before_stats: Dict[str, Any]):
        print("
" + "=" * 60)
        print("处理摘要")
        print("=" * 60)
        print(f"处理文件数: {report["total_files"]}")
        print(f"新增商品: {report["new"]}")
        print(f"修改商品: {report["modified"]}")
        print(f"无变化: {report["unchanged"]}")

        if report.get("db_stats"):
            after_stats = report["db_stats"]
            print(f"
数据库统计:")
            print(f"  offers: {before_stats.get("offer_count", 0)} → {after_stats["offer_count"]}")
            print(f"  offer_details: {before_stats.get("detail_count", 0)} → {after_stats["detail_count"]}")
            print(f"  offer_details_history: {before_stats.get("history_count", 0)} → {after_stats.get("history_count", 0)}")

    def archive_month(self, month: str) -> Dict[str, Any]:
        print(f"
归档 {month} 的数据...")
        self.processor.connect()
        try:
            report = self.processor.archive_month(month)
            print(f"  归档记录数: {report.get("archived_count", 0)}")
            return report
        finally:
            pass

    def list_history_months(self) -> list:
        self.processor.connect()
        try:
            months = self.processor.get_history_months()
            print(f"
已归档月份: {months}")
            return months
        finally:
            pass

    def get_stats(self) -> Dict[str, Any]:
        self.processor.connect()
        try:
            stats = self._get_full_stats()
            print("
数据库统计:")
            print(f"  offers: {stats["offer_count"]}")
            print(f"  offer_details: {stats["detail_count"]}")
            print(f"  offer_details_history: {stats["history_count"]}")
            return stats
        finally:
            pass


def main():
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
    workflow = ProductWorkflow()
    workflow.run()


if __name__ == "__main__":
    main()
