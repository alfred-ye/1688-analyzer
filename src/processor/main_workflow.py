"""
1688 数据统一处理流程

功能：
1. 商品数据处理：扫描、解析、存储商品数据
2. 订单数据处理：导入订单、匹配人造订单、标记分类
3. 提供统一的入口点，可分别执行商品或订单处理流程
"""

import sys
from pathlib import Path
from datetime import datetime
from typing import Dict, Any, Optional

# 添加项目根目录到路径
sys.path.insert(0, str(Path(__file__).parent.parent.parent))


# ==================== 统一工作流 ====================

class MainWorkflow:
    """1688 数据统一处理工作流"""

    def __init__(self, db_path: Optional[Path] = None):
        """
        初始化工作流

        Args:
            db_path: 数据库路径，默认使用项目配置的路径
        """
        self.db_path = db_path or Path("data/database_1688.db")

    def run_products(self, files=None) -> Dict[str, Any]:
        """
        执行商品数据处理流程

        Args:
            files: 要处理的文件列表，如果为None则扫描所有文件

        Returns:
            处理报告
        """
        from src.processor.product.product_workflow import ProductWorkflow

        print("\n" + "="*60)
        print("执行商品数据处理流程")
        print("="*60)

        workflow = ProductWorkflow(self.db_path)
        return workflow.run(files)

    def run_orders(self) -> Dict[str, Any]:
        """
        执行订单数据处理流程

        Returns:
            处理报告
        """
        from src.processor.order.order_workflow import OrderWorkflow

        print("\n" + "="*60)
        print("执行订单数据处理流程")
        print("="*60)

        workflow = OrderWorkflow(self.db_path)
        return workflow.run()

    def run_all(self) -> Dict[str, Any]:
        """
        执行完整的数据处理流程（商品 + 订单）

        Returns:
            综合处理报告
        """
        print("="*60)
        print("1688 数据统一处理流程")
        print("="*60)
        print(f"开始时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

        results = {}

        # 执行商品数据处理
        try:
            results['products'] = self.run_products()
        except Exception as e:
            print(f"商品数据处理出错: {e}")
            results['products'] = {'status': 'error', 'error': str(e)}

        # 执行订单数据处理
        try:
            results['orders'] = self.run_orders()
        except Exception as e:
            print(f"订单数据处理出错: {e}")
            results['orders'] = {'status': 'error', 'error': str(e)}

        # 最终摘要
        print("\n" + "="*60)
        print("处理完成摘要")
        print("="*60)

        if results.get('products'):
            print("\n商品数据:")
            self._print_product_summary(results['products'])

        if results.get('orders'):
            print("\n订单数据:")
            self._print_order_summary(results['orders'])

        print(f"\n结束时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print("="*60)

        return results

    def _print_product_summary(self, report: Dict[str, Any]):
        """打印商品处理摘要"""
        if report.get('status') == 'error':
            print(f"  状态: 处理失败")
            return

        print(f"  处理文件数: {report.get('total_files', 0)}")
        print(f"  新增商品: {report.get('new', 0)}")
        print(f"  修改商品: {report.get('modified', 0)}")
        print(f"  无变化: {report.get('unchanged', 0)}")

    def _print_order_summary(self, report: Dict[str, Any]):
        """打印订单处理摘要"""
        if not report.get('after_stats'):
            print(f"  状态: 处理失败")
            return

        after_stats = report['after_stats']
        print(f"  总订单数: {after_stats['total']}")
        print(f"  自然订单: {after_stats['natural']}")
        print(f"  人造订单: {after_stats['manmade']}")

        if report.get('manmade_stats'):
            manmade_stats = report['manmade_stats']
            print(f"  人造订单金额: ¥{manmade_stats['total_amount'] / 100:.2f}")


# ==================== 命令行接口 ====================

def main():
    """命令行入口"""
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

    import argparse

    parser = argparse.ArgumentParser(description='1688 数据统一处理流程')
    parser.add_argument('--type', choices=['products', 'orders', 'all'],
                       default='all', help='处理类型: products=商品, orders=订单, all=全部')
    parser.add_argument('--files', nargs='*', help='指定要处理的文件（仅用于商品处理）')

    args = parser.parse_args()

    workflow = MainWorkflow()

    if args.type == 'products':
        workflow.run_products(args.files)
    elif args.type == 'orders':
        workflow.run_orders()
    else:  # all
        workflow.run_all()


if __name__ == '__main__':
    main()
