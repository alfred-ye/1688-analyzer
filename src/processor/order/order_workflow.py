"""
订单数据处理工作流

功能：
1. 读取 data/downloads/orders 中的订单数据，导入 order_details 表
2. 读取 data/downloads/orders-manmade 中的人造订单数据，导入 orders_manmade 表并保存为 JSON
3. 匹配订单，更新 is_natural 字段
4. 输出差异项和统计信息
"""

import os
import sys
import json
import sqlite3
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Any, Tuple, Optional

# 添加项目根目录到路径
sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent))


# ==================== 配置 ====================

ORDERS_DIR = Path("data/downloads/orders")
MANMADE_DIR = Path("data/downloads/orders-manmade")
DATABASE_PATH = Path("data/database_1688.db")
MANMADE_JSON_DIR = Path("data/downloads/orders-manmade/json")


# ==================== 数据库操作 ====================

class WorkflowDatabase:
    """工作流数据库操作类"""

    def __init__(self, db_path: Path = DATABASE_PATH):
        self.db_path = db_path
        self.conn: sqlite3.Connection = None

    def connect(self):
        """连接数据库"""
        self.conn = sqlite3.connect(self.db_path)
        self.conn.row_factory = sqlite3.Row

    def close(self):
        """关闭数据库连接"""
        if self.conn:
            self.conn.close()

    def ensure_is_natural_field(self):
        """确保 order_details 表有 is_natural 字段"""
        cursor = self.conn.cursor()

        cursor.execute("PRAGMA table_info(order_details)")
        columns = [col[1] for col in cursor.fetchall()]

        if 'is_natural' not in columns:
            cursor.execute("ALTER TABLE order_details ADD COLUMN is_natural INTEGER DEFAULT 1")
            self.conn.commit()
            print("  [+] 已添加 is_natural 字段到 order_details 表")
        else:
            print("  [=] is_natural 字段已存在")

    def get_order_stats(self) -> Dict:
        """获取订单统计信息"""
        cursor = self.conn.cursor()

        cursor.execute("SELECT COUNT(*) FROM order_details")
        total = cursor.fetchone()[0]

        cursor.execute("SELECT COUNT(*) FROM order_details WHERE is_natural = 0")
        manmade = cursor.fetchone()[0]

        cursor.execute("SELECT COUNT(*) FROM order_details WHERE is_natural = 1")
        natural = cursor.fetchone()[0]

        cursor.execute("SELECT status, COUNT(*) FROM order_details GROUP BY status")
        status_count = dict(cursor.fetchall())

        return {
            'total': total,
            'manmade': manmade,
            'natural': natural,
            'status_count': status_count
        }

    def get_manmade_stats(self) -> Dict:
        """获取人造订单统计信息"""
        cursor = self.conn.cursor()

        cursor.execute("SELECT COUNT(*) FROM orders_manmade")
        total = cursor.fetchone()[0]

        cursor.execute("SELECT SUM(CAST(amount AS INTEGER)) FROM orders_manmade")
        total_amount = cursor.fetchone()[0] or 0

        return {
            'total': total,
            'total_amount': total_amount
        }


# ==================== 步骤1：导入订单数据 ====================

def import_orders() -> Tuple[int, int, int]:
    """
    步骤1：导入订单数据
    调用 order_processor.py 的功能
    """
    print("\n" + "="*60)
    print("步骤1：导入订单数据")
    print("="*60)

    from src.processor.order.order_processor import OrderDatabase, OrderRecord, scan_order_files, parse_order_file

    db = OrderDatabase()
    db.connect()
    db.create_table()

    files = scan_order_files()
    print(f"找到 {len(files)} 个订单文件")

    if not files:
        return 0, 0, 0

    total = 0
    inserted = 0
    updated = 0

    for file_path in files:
        print(f"  处理: {file_path.name}")
        try:
            orders = parse_order_file(file_path)
            for order_data in orders:
                try:
                    record = OrderRecord.from_api_data(order_data)
                    action = db.insert_or_update(record)
                    if action == 'insert':
                        inserted += 1
                    elif action == 'update':
                        updated += 1
                    total += 1
                except Exception as e:
                    print(f"    错误: {e}")
            db.conn.commit()
        except Exception as e:
            print(f"  错误: {e}")

    db.close()

    print(f"  总计: {total}, 新增: {inserted}, 更新: {updated}")
    return total, inserted, updated


# ==================== 步骤2：导入人造订单并保存JSON ====================

def import_manmade_orders() -> Tuple[int, int, int]:
    """
    步骤2：导入人造订单数据并保存为JSON
    """
    print("\n" + "="*60)
    print("步骤2：导入人造订单数据")
    print("="*60)

    # 先整理文件（重命名不符合格式的文件）
    print("\n[整理文件名格式]")
    from src.processor.order.file_organizer import organize_manmade_files
    organize_manmade_files(dry_run=False)

    from src.processor.order.manmade_order_processor import ManmadeOrderDatabase, ManmadeOrder, scan_xlsx_files, parse_xlsx_file

    # 创建JSON输出目录
    MANMADE_JSON_DIR.mkdir(parents=True, exist_ok=True)

    db = ManmadeOrderDatabase()
    db.connect()
    db.create_table()

    files = scan_xlsx_files()
    print(f"找到 {len(files)} 个Excel文件")

    if not files:
        return 0, 0, 0

    total = 0
    inserted = 0
    updated = 0

    for file_path in files:
        print(f"  处理: {file_path.name}")
        try:
            orders = parse_xlsx_file(file_path)
            print(f"    解析到 {len(orders)} 个订单")

            # 存入数据库（使用原始订单号）
            for order in orders:
                action = db.insert_or_update(order)
                if action == 'insert':
                    inserted += 1
                elif action == 'update':
                    updated += 1
                total += 1

            db.conn.commit()

        except Exception as e:
            print(f"    错误: {e}")

    db.close()

    print(f"  总计: {total}, 新增: {inserted}, 更新: {updated}")
    return total, inserted, updated


# ==================== 步骤3：匹配订单 ====================

def match_orders() -> Dict:
    """
    步骤3：匹配订单，更新 is_natural 字段
    返回匹配结果和需要确认的订单
    """
    print("\n" + "="*60)
    print("步骤3：匹配订单")
    print("="*60)

    conn = sqlite3.connect(DATABASE_PATH)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

    # 获取所有人造订单
    cursor.execute("SELECT rowid, order_id, account_name, amount, source_file FROM orders_manmade")
    manmade_orders = cursor.fetchall()

    print(f"共 {len(manmade_orders)} 条人造订单需要匹配")

    matched = []
    not_found = []
    need_confirm = []
    confirmed_orders = []  # 记录用户确认的订单

    for manmade in manmade_orders:
        rowid, manmade_order_id, account, amount, source_file = manmade
        amount_yuan = int(amount) / 100

        print(f"\n检查: {manmade_order_id} | {account} | ¥{amount_yuan}")

        # 查找订单
        cursor.execute("""
            SELECT order_id, buyer_nick, sum_payment, product_name, status, gmt_create
            FROM order_details
            WHERE order_id = ?
        """, (manmade_order_id,))
        order = cursor.fetchone()

        if order:
            # 找到订单，检查账号和金额
            account_match = order['buyer_nick'] == account
            amount_match = order['sum_payment'] == amount

            if account_match and amount_match:
                # 三要素匹配
                cursor.execute("""
                    UPDATE order_details SET is_natural = 0 WHERE order_id = ?
                """, (manmade_order_id,))
                conn.commit()
                print(f"  ✓ 匹配成功")
                matched.append({
                    'rowid': rowid,
                    'manmade_order_id': manmade_order_id,
                    'actual_order_id': manmade_order_id,
                    'account': account,
                    'amount': amount
                })
            else:
                print(f"  ✗ 订单号匹配但信息不符")
                not_found.append({
                    'rowid': rowid,
                    'manmade_order_id': manmade_order_id,
                    'reason': 'info_mismatch',
                    'expected_account': account,
                    'actual_account': order['buyer_nick'],
                    'expected_amount': amount,
                    'actual_amount': order['sum_payment']
                })
        else:
            # 订单号不匹配，查找相同账号和金额的订单
            cursor.execute("""
                SELECT order_id, buyer_nick, sum_payment, product_name, status, gmt_create
                FROM order_details
                WHERE buyer_nick = ? AND sum_payment = ?
            """, (account, amount))
            candidates = cursor.fetchall()

            if candidates:
                print(f"  ! 找到 {len(candidates)} 个可能的匹配")
                for idx, cand in enumerate(candidates, 1):
                    cand_amount_yuan = int(cand['sum_payment']) / 100
                    print(f"    [{idx}] {cand['order_id']} - ¥{cand_amount_yuan} - {cand['product_name'][:40]}...")

                # 默认选择第一个匹配的订单
                if len(candidates) == 1:
                    confirmed_order_id = candidates[0]['order_id']
                    print(f"  → 自动确认: 使用订单号 {confirmed_order_id}")
                else:
                    # 多个匹配，选择第一个
                    confirmed_order_id = candidates[0]['order_id']
                    print(f"  → 使用第一个匹配: {confirmed_order_id}")

                # 更新manmade_orders表中的订单号
                # 先删除可能存在的重复记录（相同order_id和source_file）
                cursor.execute("""
                    DELETE FROM orders_manmade WHERE order_id = ? AND source_file = ?
                """, (confirmed_order_id, source_file))
                # 再删除当前错误的记录
                cursor.execute("""
                    DELETE FROM orders_manmade WHERE rowid = ?
                """, (rowid,))
                # 插入正确的记录
                cursor.execute("""
                    INSERT INTO orders_manmade (order_id, account_name, amount, source_file, created_at)
                    VALUES (?, ?, ?, ?, datetime('now'))
                """, (confirmed_order_id, account, amount, source_file))
                conn.commit()

                # 标记order_details为非自然订单
                cursor.execute("""
                    UPDATE order_details SET is_natural = 0 WHERE order_id = ?
                """, (confirmed_order_id,))
                conn.commit()

                print(f"  ✓ 已更新: {manmade_order_id} → {confirmed_order_id}")

                confirmed_orders.append({
                    'old_order_id': manmade_order_id,
                    'new_order_id': confirmed_order_id,
                    'account': account,
                    'amount': amount
                })

                matched.append({
                    'rowid': rowid,
                    'manmade_order_id': manmade_order_id,
                    'actual_order_id': confirmed_order_id,
                    'account': account,
                    'amount': amount
                })
            else:
                print(f"  ✗ 未找到匹配")
                not_found.append({
                    'rowid': rowid,
                    'manmade_order_id': manmade_order_id,
                    'reason': 'not_found',
                    'account': account,
                    'amount': amount
                })

    conn.close()

    return {
        'matched': matched,
        'not_found': not_found,
        'need_confirm': need_confirm,
        'confirmed_orders': confirmed_orders
    }


# ==================== 步骤4：保存JSON文件 ====================

def save_json_files(confirmed_orders: List[Dict]):
    """
    步骤4：保存JSON文件（使用确认后的正确订单号）
    """
    print("\n" + "="*60)
    print("步骤4：保存JSON文件")
    print("="*60)

    conn = sqlite3.connect(DATABASE_PATH)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

    # 获取所有确认后的订单
    cursor.execute("SELECT DISTINCT source_file FROM orders_manmade")
    source_files = cursor.fetchall()

    for source_file_row in source_files:
        source_file = source_file_row[0]

        # 检查文件是否仍在主目录中（不在 duplicates 文件夹中）
        file_path = MANMADE_DIR / source_file
        if not file_path.exists():
            # 文件不存在或已被移动到 duplicates 文件夹，跳过
            continue

        print(f"  处理: {source_file}")

        # 获取该文件的所有订单
        cursor.execute("""
            SELECT order_id, account_name, amount, source_file
            FROM orders_manmade
            WHERE source_file = ?
        """, (source_file,))
        orders = cursor.fetchall()

        orders_data = []
        for order in orders:
            orders_data.append({
                'order_id': order['order_id'],
                'account_name': order['account_name'],
                'amount': order['amount'],
                'source_file': order['source_file']
            })

        # 保存为JSON
        json_filename = Path(source_file).stem + ".json"
        json_path = MANMADE_JSON_DIR / json_filename

        with open(json_path, 'w', encoding='utf-8') as f:
            json.dump(orders_data, f, ensure_ascii=False, indent=2)

        print(f"    已保存: {json_path} ({len(orders_data)} 条订单)")

    conn.close()


# ==================== 步骤5：输出差异和统计 ====================

def report_differences(before_stats: Dict, after_stats: Dict, match_result: Dict):
    """
    步骤5：输出差异和统计
    """
    print("\n" + "="*60)
    print("步骤5：差异报告")
    print("="*60)

    # 订单差异
    print("\n【订单数量变化】")
    print(f"  处理前: {before_stats['total']} 单")
    print(f"  处理后: {after_stats['total']} 单")
    print(f"  变化: {after_stats['total'] - before_stats['total']} 单")

    # 人造订单差异
    print("\n【人造订单标记】")
    print(f"  处理前: {before_stats['manmade']} 单")
    print(f"  处理后: {after_stats['manmade']} 单")
    print(f"  新增标记: {after_stats['manmade'] - before_stats['manmade']} 单")

    # 匹配结果
    print("\n【匹配结果】")
    print(f"  成功匹配: {len(match_result['matched'])} 单")
    print(f"  未匹配: {len(match_result['not_found'])} 单")

    # 确认的订单
    if match_result.get('confirmed_orders'):
        print(f"  自动确认: {len(match_result['confirmed_orders'])} 单")
        print("\n【自动确认的订单】")
        for item in match_result['confirmed_orders']:
            old_id = item['old_order_id']
            new_id = item['new_order_id']
            amount_yuan = int(item['amount']) / 100
            print(f"  {old_id} → {new_id} ({item['account']}, ¥{amount_yuan})")

    # 未匹配详情
    if match_result['not_found']:
        print("\n【未匹配订单详情】")
        for item in match_result['not_found']:
            if item['reason'] == 'info_mismatch':
                print(f"  订单 {item['manmade_order_id']}:")
                print(f"    账号不符: 期望={item['expected_account']}, 实际={item['actual_account']}")
                exp_amt = int(item['expected_amount']) / 100
                act_amt = int(item['actual_amount']) / 100
                print(f"    金额不符: 期望=¥{exp_amt}, 实际=¥{act_amt}")
            else:
                amt = int(item['amount']) / 100
                print(f"  订单 {item['manmade_order_id']}: 未找到 (账号={item['account']}, 金额=¥{amt})")

    # 状态分布
    print("\n【订单状态分布】")
    for status, count in sorted(after_stats['status_count'].items()):
        print(f"  {status}: {count}")


# ==================== 订单工作流类 ====================

class OrderWorkflow:
    """订单数据处理工作流"""

    def __init__(self, db_path: Optional[Path] = None):
        """
        初始化工作流

        Args:
            db_path: 数据库路径，默认使用项目配置的路径
        """
        self.db_path = db_path or DATABASE_PATH

    def run(self) -> Dict[str, Any]:
        """
        执行完整的订单数据处理流程

        Returns:
            处理报告
        """
        print("="*60)
        print("订单数据处理工作流")
        print("="*60)
        print(f"开始时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

        # 步骤1：导入订单数据
        import_orders()

        # 步骤2：导入人造订单数据
        import_manmade_orders()

        # 确保 is_natural 字段存在（在导入订单后）
        db = WorkflowDatabase(self.db_path)
        db.connect()
        db.ensure_is_natural_field()
        before_stats = db.get_order_stats()
        db.close()

        # 步骤3：匹配订单
        match_result = match_orders()

        # 步骤4：保存JSON文件（使用确认后的订单号）
        if match_result.get('confirmed_orders'):
            save_json_files(match_result['confirmed_orders'])

        # 记录处理后状态
        db = WorkflowDatabase(self.db_path)
        db.connect()
        after_stats = db.get_order_stats()
        manmade_stats = db.get_manmade_stats()
        db.close()

        # 步骤5：输出差异报告
        report_differences(before_stats, after_stats, match_result)

        # 最终统计
        print("\n" + "="*60)
        print("最终统计")
        print("="*60)
        print(f"order_details 表:")
        print(f"  总订单数: {after_stats['total']}")
        print(f"  自然订单: {after_stats['natural']}")
        print(f"  人造订单: {after_stats['manmade']}")
        print(f"\norders_manmade 表:")
        print(f"  总记录数: {manmade_stats['total']}")
        print(f"  总金额: ¥{manmade_stats['total_amount'] / 100:.2f}")

        return {
            'before_stats': before_stats,
            'after_stats': after_stats,
            'manmade_stats': manmade_stats,
            'match_result': match_result
        }


# ==================== 命令行接口 ====================

def main():
    """命令行入口"""
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

    workflow = OrderWorkflow()
    workflow.run()
    print(f"\n结束时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("="*60)


if __name__ == '__main__':
    main()
