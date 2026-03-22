"""
订单匹配脚本

功能：
1. 为 order_details 表添加 is_natural 字段（默认为1）
2. 遍历 orders_manmade 表，与 order_details 表匹配
3. 三要素（订单号、账号、金额）都匹配时，设置 is_natural = 0
4. 订单号不匹配但账号和金额匹配时，输出候选订单供确认
"""

import sqlite3
from pathlib import Path
from typing import List, Tuple, Optional


# ==================== 配置 ====================

DATABASE_PATH = Path("data/database_1688.db")


# ==================== 数据库操作 ====================

class OrderMatcher:
    """订单匹配器"""

    def __init__(self, db_path: Path = DATABASE_PATH):
        self.db_path = db_path
        self.conn: Optional[sqlite3.Connection] = None

    def connect(self):
        """连接数据库"""
        self.conn = sqlite3.connect(self.db_path)
        self.conn.row_factory = sqlite3.Row

    def close(self):
        """关闭数据库连接"""
        if self.conn:
            self.conn.close()

    def add_is_natural_field(self):
        """为 order_details 表添加 is_natural 字段"""
        cursor = self.conn.cursor()

        # 检查字段是否已存在
        cursor.execute("PRAGMA table_info(order_details)")
        columns = [col[1] for col in cursor.fetchall()]

        if 'is_natural' not in columns:
            cursor.execute("ALTER TABLE order_details ADD COLUMN is_natural INTEGER DEFAULT 1")
            print("已添加 is_natural 字段到 order_details 表")
            self.conn.commit()
        else:
            print("is_natural 字段已存在")

    def get_manmade_orders(self) -> List[Tuple]:
        """获取所有人造订单"""
        cursor = self.conn.cursor()
        cursor.execute("SELECT order_id, account_name, amount FROM orders_manmade")
        return cursor.fetchall()

    def get_order_details(self, order_id: str) -> Optional[sqlite3.Row]:
        """根据订单号获取订单详情"""
        cursor = self.conn.cursor()
        cursor.execute("""
            SELECT order_id, buyer_nick, sum_payment, product_name, status, gmt_create
            FROM order_details
            WHERE order_id = ?
        """, (order_id,))
        return cursor.fetchone()

    def find_orders_by_account_and_amount(self, account: str, amount: str) -> List[sqlite3.Row]:
        """根据账号和金额查找订单（amount单位：分）"""
        cursor = self.conn.cursor()
        cursor.execute("""
            SELECT order_id, buyer_nick, sum_payment, product_name, status, gmt_create
            FROM order_details
            WHERE buyer_nick = ? AND sum_payment = ?
        """, (account, amount))
        return cursor.fetchall()

    def mark_as_manmade(self, order_id: str):
        """标记订单为人造订单"""
        cursor = self.conn.cursor()
        cursor.execute("""
            UPDATE order_details
            SET is_natural = 0
            WHERE order_id = ?
        """, (order_id,))
        self.conn.commit()

    def match_orders(self):
        """执行订单匹配"""
        self.add_is_natural_field()

        manmade_orders = self.get_manmade_orders()
        print(f"\n共 {len(manmade_orders)} 条人造订单需要匹配\n")

        matched_count = 0
        not_found_count = 0
        potential_matches = []

        for manmade in manmade_orders:
            manmade_order_id, account, amount = manmade

            amount_yuan = int(amount) / 100
            print(f"检查人造订单: {manmade_order_id} | {account} | ¥{amount_yuan}")

            # 查找匹配的订单
            order = self.get_order_details(manmade_order_id)

            if order:
                # 找到订单，检查账号和金额是否匹配
                account_match = order['buyer_nick'] == account
                amount_match = order['sum_payment'] == amount

                if account_match and amount_match:
                    # 三要素匹配
                    print(f"  ✓ 匹配成功: 订单 {order['order_id']}")
                    self.mark_as_manmade(manmade_order_id)
                    matched_count += 1
                else:
                    print(f"  ✗ 订单号匹配但其他信息不匹配:")
                    print(f"    数据库账号: {order['buyer_nick']} (人造订单: {account})")
                    order_amount_yuan = int(order['sum_payment']) / 100
                    manmade_amount_yuan = int(amount) / 100
                    print(f"    数据库金额: ¥{order_amount_yuan} (人造订单: ¥{manmade_amount_yuan})")
                    not_found_count += 1
            else:
                # 订单号不匹配，查找是否有相同账号和金额的订单
                print(f"  ✗ 订单号未找到，查找相同账号和金额的订单...")
                candidates = self.find_orders_by_account_and_amount(account, amount)

                if candidates:
                    print(f"  ! 找到 {len(candidates)} 个可能的匹配:")
                    for idx, cand in enumerate(candidates, 1):
                        cand_amount_yuan = int(cand['sum_payment']) / 100
                        print(f"    [{idx}] 订单号: {cand['order_id']}")
                        print(f"        账号: {cand['buyer_nick']}")
                        print(f"        金额: ¥{cand_amount_yuan}")
                        print(f"        商品: {cand['product_name'][:50]}...")
                        print(f"        状态: {cand['status']}")
                        print(f"        时间: {cand['gmt_create']}")

                    potential_matches.append({
                        'manmade_order_id': manmade_order_id,
                        'account': account,
                        'amount': amount,
                        'candidates': candidates
                    })
                else:
                    print(f"  ✗ 未找到匹配的订单")
                    not_found_count += 1

            print()

        # 输出统计
        print(f"{'='*60}")
        print("匹配完成")
        print(f"{'='*60}")
        print(f"成功匹配: {matched_count}")
        print(f"未匹配: {not_found_count}")
        print(f"需要人工确认: {len(potential_matches)}")

        # 输出需要人工确认的订单
        if potential_matches:
            print(f"\n{'='*60}")
            print("以下订单需要人工确认订单号是否正确:")
            print(f"{'='*60}")

            for pm in potential_matches:
                amount_yuan = int(pm['amount']) / 100
                print(f"\n人造订单: {pm['manmade_order_id']} | {pm['account']} | ¥{amount_yuan}")
                print(f"可能的匹配:")
                for idx, cand in enumerate(pm['candidates'], 1):
                    print(f"  [{idx}] {cand['order_id']} - {cand['product_name'][:40]}...")

        return potential_matches

    def confirm_order_match(self, manmade_order_id: str, actual_order_id: str):
        """确认订单匹配（订单号写错的情况）"""
        print(f"\n更新人造订单号: {manmade_order_id} -> {actual_order_id}")

        # 更新 orders_manmade 表
        cursor = self.conn.cursor()
        cursor.execute("""
            UPDATE orders_manmade
            SET order_id = ?
            WHERE order_id = ?
        """, (actual_order_id, manmade_order_id))

        # 标记订单为人造订单
        self.mark_as_manmade(actual_order_id)

        self.conn.commit()
        print(f"✓ 已更新")


def main():
    """主函数"""
    matcher = OrderMatcher()
    matcher.connect()

    try:
        potential_matches = matcher.match_orders()

        # 如果有需要确认的订单，可以在这里添加交互逻辑
        # 例如：询问用户是否确认某个订单号

    finally:
        matcher.close()


if __name__ == '__main__':
    import sys
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
    main()
