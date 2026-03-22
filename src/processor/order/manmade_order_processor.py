"""
人造订单（手动订单）数据处理器

功能：
1. 从 data/downloads/orders-manmade 目录扫描 xlsx 文件
2. 解析订单数据（订单号、用户名称、总金额）
3. 存储到 SQLite 数据库 orders_manmade 表
"""

import os
import sqlite3
import re
import pandas as pd
from pathlib import Path
from datetime import datetime
from typing import List, Dict, Any, Optional
from dataclasses import dataclass


# ==================== 配置 ====================

DOWNLOAD_DIR = Path("data/downloads/orders-manmade")
DATABASE_PATH = Path("data/database_1688.db")


# ==================== 数据类定义 ====================

@dataclass
class ManmadeOrder:
    """人造订单记录"""
    order_id: str           # 订单号（I列）
    account_name: str       # 用户名称（J列）
    amount: str             # 总金额（K列），单位：分
    source_file: str        # 来源文件名
    created_at: str         # 创建时间


# ==================== 数据库操作 ====================

class ManmadeOrderDatabase:
    """人造订单数据库操作类"""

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

    def create_table(self):
        """创建 orders_manmade 表"""
        cursor = self.conn.cursor()

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS orders_manmade (
                order_id TEXT,
                account_name TEXT,
                amount TEXT,
                source_file TEXT,
                created_at TEXT,
                PRIMARY KEY (order_id, source_file)
            )
        """)

        # 创建索引
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_manmade_account
            ON orders_manmade(account_name)
        """)

        self.conn.commit()

    def order_exists(self, order_id: str, source_file: str) -> bool:
        """检查订单是否已存在"""
        cursor = self.conn.cursor()
        cursor.execute(
            "SELECT 1 FROM orders_manmade WHERE order_id = ? AND source_file = ?",
            (order_id, source_file)
        )
        return cursor.fetchone() is not None

    def insert_or_update(self, order: ManmadeOrder):
        """插入或更新订单记录"""
        cursor = self.conn.cursor()

        # 检查是否已存在
        if self.order_exists(order.order_id, order.source_file):
            # 更新
            cursor.execute("""
                UPDATE orders_manmade SET
                    account_name = ?,
                    amount = ?,
                    created_at = ?
                WHERE order_id = ? AND source_file = ?
            """, (
                order.account_name, order.amount, order.created_at,
                order.order_id, order.source_file
            ))
            return 'update'
        else:
            # 插入
            cursor.execute("""
                INSERT INTO orders_manmade VALUES (?, ?, ?, ?, ?)
            """, (
                order.order_id, order.account_name, order.amount,
                order.source_file, order.created_at
            ))
            return 'insert'

    def get_stats(self) -> Dict[str, Any]:
        """获取统计信息"""
        cursor = self.conn.cursor()

        cursor.execute("SELECT COUNT(*) FROM orders_manmade")
        total = cursor.fetchone()[0]

        cursor.execute("SELECT SUM(CAST(amount AS INTEGER)) FROM orders_manmade")
        total_amount_fen = cursor.fetchone()[0] or 0

        cursor.execute("""
            SELECT source_file, COUNT(*) as count, SUM(CAST(amount AS INTEGER)) as amount
            FROM orders_manmade
            GROUP BY source_file
        """)
        by_file = {row[0]: {'count': row[1], 'amount': row[2]} for row in cursor.fetchall()}

        return {
            'total': total,
            'total_amount': total_amount_fen,
            'by_file': by_file
        }


# ==================== 文件扫描 ====================

def scan_xlsx_files(directory: Path = DOWNLOAD_DIR) -> List[Path]:
    """扫描目录中的所有 xlsx 文件"""
    if not directory.exists():
        print(f"目录不存在: {directory}")
        return []

    files = list(directory.glob('*.xlsx')) + list(directory.glob('*.xls'))
    return sorted(files)


# ==================== Excel 解析 ====================

def parse_xlsx_file(file_path: Path) -> List[ManmadeOrder]:
    """
    解析人造订单 Excel 文件

    格式说明：
    - 第一行是表头
    - 第二行开始是数据
    - 最后两行是附加信息（佣金、总计）
    - I列（索引8）：订单号
    - J列（索引9）：用户名称
    - K列（索引10）：总金额
    """
    orders = []

    try:
        # 读取 Excel 文件
        df = pd.read_excel(file_path, dtype=str)  # 强制所有列为字符串，避免大数字丢失精度

        if len(df) < 3:
            print(f"  警告: 文件数据行数不足 ({len(df)} 行)")
            return orders

        # 获取列索引（I=8, J=9, K=10）
        col_order = 8   # I列
        col_account = 9  # J列
        col_amount = 10  # K列

        # 数据从第一行开始（索引0），排除最后两行（附加信息）
        # 注意：如果第一行是真正的表头，可能需要手动调整
        data_rows = df.iloc[:-2]

        for idx, row in data_rows.iterrows():
            try:
                order_id = str(row.iloc[col_order]).strip()
                account_name = str(row.iloc[col_account]).strip()
                amount = row.iloc[col_amount]

                # 跳过空值或无效值
                if pd.isna(order_id) or order_id.lower() in ['nan', 'none', '']:
                    continue
                if pd.isna(account_name) or account_name.lower() in ['nan', 'none', '']:
                    continue
                if pd.isna(amount):
                    continue

                # 转换金额为分（单位：分）
                try:
                    amount_yuan = float(amount)
                    amount_fen = str(int(amount_yuan * 100))  # 元转分
                except (ValueError, TypeError):
                    continue

                order = ManmadeOrder(
                    order_id=order_id,
                    account_name=account_name,
                    amount=amount_fen,
                    source_file=file_path.name,
                    created_at=datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                )
                orders.append(order)

            except Exception as e:
                print(f"  警告: 解析行 {idx} 失败: {e}")
                continue

    except Exception as e:
        print(f"  错误: 读取文件失败: {e}")

    return orders


# ==================== 主处理流程 ====================

def process_manmade_orders():
    """
    主处理流程：
    1. 扫描 xlsx 文件
    2. 解析订单数据
    3. 去重存储
    4. 输出统计信息
    """
    db = ManmadeOrderDatabase()
    db.connect()
    db.create_table()

    # 扫描文件
    files = scan_xlsx_files()
    print(f"找到 {len(files)} 个 Excel 文件")

    if not files:
        print("没有找到 Excel 文件，退出")
        return

    # 统计
    total_orders = 0
    inserted_count = 0
    updated_count = 0
    error_count = 0

    for file_path in files:
        print(f"\n处理文件: {file_path.name}")

        try:
            # 解析文件
            orders = parse_xlsx_file(file_path)
            print(f"  解析到 {len(orders)} 个订单")

            for order in orders:
                try:
                    # 插入或更新
                    action = db.insert_or_update(order)

                    if action == 'insert':
                        inserted_count += 1
                    elif action == 'update':
                        updated_count += 1

                    total_orders += 1

                except Exception as e:
                    print(f"    处理订单失败: {order.order_id} - {e}")
                    error_count += 1

            # 每个文件处理后提交一次
            db.conn.commit()

        except Exception as e:
            print(f"  解析文件失败: {e}")
            error_count += 1

    # 输出统计
    print(f"\n{'='*60}")
    print("处理完成")
    print(f"{'='*60}")
    print(f"总订单数: {total_orders}")
    print(f"新增订单: {inserted_count}")
    print(f"更新订单: {updated_count}")
    print(f"错误数量: {error_count}")

    # 数据库统计
    stats = db.get_stats()
    print(f"\n数据库统计:")
    print(f"  总记录数: {stats['total']}")
    print(f"  总金额: ¥{stats['total_amount'] / 100:.2f}")
    print(f"  按文件分布:")
    for file_name, info in stats['by_file'].items():
        print(f"    {file_name}: {info['count']} 单, ¥{info['amount'] / 100:.2f}")

    db.close()


if __name__ == '__main__':
    import sys
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
    process_manmade_orders()
