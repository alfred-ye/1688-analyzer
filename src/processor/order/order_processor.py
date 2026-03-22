"""
1688订单数据处理器

功能：
1. 从 data/downloads/orders 目录扫描订单文件
2. 按时间顺序解析订单数据
3. 去除卖家信息，保留其他字段
4. 去重检查，新数据覆盖旧数据
5. 存储到 SQLite 数据库 order_details 表
"""

import os
import json
import sqlite3
import re
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Any, Optional
from dataclasses import dataclass, asdict


# ==================== 配置 ====================

DOWNLOAD_DIR = Path("data/downloads/orders")
DATABASE_PATH = Path("data/database_1688.db")


# ==================== 数据类定义 ====================

@dataclass
class OrderRecord:
    """订单记录（不含卖家信息）"""
    # 基础信息
    order_id: str
    status: str
    gmt_create: str

    # 买家信息
    buyer_nick: str  # buyer_loginId 和 buyer_nick 相同，只保留一个
    buyer_user_id: str
    buyer_level: str
    buyer_company_name: str

    # 金额信息（单位：分）
    sum_payment: str  # 总金额
    carriage: str  # 运费

    # 第一个商品信息（快捷查询）
    product_name: str  # 商品名称
    product_source_id: str  # 商品ID
    product_price: str  # 商品单价（分）
    product_quantity: str  # 商品数量
    product_amount: str  # 商品小计（分）
    product_spec: str  # 商品规格（JSON数组）

    # 完整订单详情（JSON存储）
    order_entries: str  # JSON数组（完整商品列表）
    new_step_orders: str  # JSON数组
    service_order_list: str  # JSON数组
    order_extension: str  # JSON对象

    # 其他
    created_at: str
    updated_at: str

    @classmethod
    def from_api_data(cls, data: Dict[str, Any]) -> 'OrderRecord':
        """从API数据创建订单记录（去除卖家信息）"""
        buyer_info = data.get('buyerInfo', {})
        order_entries = data.get('orderEntries', [])

        # 获取第一个商品信息
        first_entry = order_entries[0] if order_entries else {}
        spec_info = first_entry.get('specInfo', {})
        spec_items = spec_info.get('specItems', [])

        return cls(
            # 基础信息
            order_id=data.get('id', ''),
            status=data.get('status', ''),
            gmt_create=data.get('gmtCreate', ''),

            # 买家信息
            buyer_nick=buyer_info.get('nick', ''),
            buyer_user_id=buyer_info.get('userId', ''),
            buyer_level=buyer_info.get('level', ''),
            buyer_company_name=buyer_info.get('companyName', ''),

            # 金额信息
            sum_payment=data.get('sumPayment', '0'),
            carriage=data.get('carriage', '0'),

            # 第一个商品信息
            product_name=first_entry.get('productName', ''),
            product_source_id=first_entry.get('sourceId', ''),
            product_price=first_entry.get('price', '0'),
            product_quantity=str(first_entry.get('quantity', {}).get('realAmount', 0)),
            product_amount=first_entry.get('amount', '0'),
            product_spec=json.dumps(spec_items, ensure_ascii=False),

            # 完整订单详情（JSON存储）
            order_entries=json.dumps(order_entries, ensure_ascii=False),
            new_step_orders=json.dumps(data.get('newStepOrders', []), ensure_ascii=False),
            service_order_list=json.dumps(data.get('serviceOrderList', []), ensure_ascii=False),
            order_extension=json.dumps(data.get('orderExtension', {}), ensure_ascii=False),

            # 其他
            created_at=datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            updated_at=datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
        )


# ==================== 数据库操作 ====================

class OrderDatabase:
    """订单数据库操作类"""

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
        """创建 order_details 表"""
        cursor = self.conn.cursor()

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS order_details (
                order_id TEXT PRIMARY KEY,
                status TEXT,
                gmt_create TEXT,

                -- 买家信息
                buyer_nick TEXT,
                buyer_user_id TEXT,
                buyer_level TEXT,
                buyer_company_name TEXT,

                -- 金额信息（单位：分）
                sum_payment TEXT,
                carriage TEXT,

                -- 第一个商品信息
                product_name TEXT,
                product_source_id TEXT,
                product_price TEXT,
                product_quantity TEXT,
                product_amount TEXT,
                product_spec TEXT,

                -- 完整订单详情（JSON存储）
                order_entries TEXT,
                new_step_orders TEXT,
                service_order_list TEXT,
                order_extension TEXT,

                -- 元数据
                created_at TEXT,
                updated_at TEXT
            )
        """)

        # 创建索引
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_order_status
            ON order_details(status)
        """)
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_order_buyer
            ON order_details(buyer_user_id)
        """)
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_order_gmt_create
            ON order_details(gmt_create)
        """)

        self.conn.commit()

    def order_exists(self, order_id: str) -> bool:
        """检查订单是否已存在"""
        cursor = self.conn.cursor()
        cursor.execute("SELECT 1 FROM order_details WHERE order_id = ?", (order_id,))
        return cursor.fetchone() is not None

    def insert_or_update(self, record: OrderRecord):
        """插入或更新订单记录"""
        cursor = self.conn.cursor()

        # 检查是否已存在
        if self.order_exists(record.order_id):
            # 更新
            cursor.execute("""
                UPDATE order_details SET
                    status = ?,
                    gmt_create = ?,
                    buyer_nick = ?,
                    buyer_user_id = ?,
                    buyer_level = ?,
                    buyer_company_name = ?,
                    sum_payment = ?,
                    carriage = ?,
                    product_name = ?,
                    product_source_id = ?,
                    product_price = ?,
                    product_quantity = ?,
                    product_amount = ?,
                    product_spec = ?,
                    order_entries = ?,
                    new_step_orders = ?,
                    service_order_list = ?,
                    order_extension = ?,
                    updated_at = ?
                WHERE order_id = ?
            """, (
                record.status, record.gmt_create,
                record.buyer_nick, record.buyer_user_id, record.buyer_level, record.buyer_company_name,
                record.sum_payment, record.carriage,
                record.product_name, record.product_source_id, record.product_price,
                record.product_quantity, record.product_amount, record.product_spec,
                record.order_entries, record.new_step_orders, record.service_order_list, record.order_extension,
                record.updated_at,
                record.order_id
            ))
            return 'update'
        else:
            # 插入
            cursor.execute("""
                INSERT INTO order_details VALUES (
                    ?, ?, ?,
                    ?, ?, ?, ?,
                    ?, ?,
                    ?, ?, ?,
                    ?, ?, ?,
                    ?, ?, ?, ?,
                    ?, ?
                )
            """, (
                record.order_id, record.status, record.gmt_create,
                record.buyer_nick, record.buyer_user_id, record.buyer_level, record.buyer_company_name,
                record.sum_payment, record.carriage,
                record.product_name, record.product_source_id, record.product_price,
                record.product_quantity, record.product_amount, record.product_spec,
                record.order_entries, record.new_step_orders, record.service_order_list, record.order_extension,
                record.created_at, record.updated_at
            ))
            return 'insert'

    def get_stats(self) -> Dict[str, Any]:
        """获取统计信息"""
        cursor = self.conn.cursor()

        cursor.execute("SELECT COUNT(*) FROM order_details")
        total = cursor.fetchone()[0]

        cursor.execute("""
            SELECT status, COUNT(*) as count
            FROM order_details
            GROUP BY status
        """)
        status_count = {row[0]: row[1] for row in cursor.fetchall()}

        return {
            'total': total,
            'status_count': status_count
        }


# ==================== 文件扫描 ====================

def scan_order_files(directory: Path = DOWNLOAD_DIR) -> List[Path]:
    """
    扫描订单文件目录，返回按时间排序的文件列表

    文件名格式: YYYYMMDD-HHMMSS.txt (例如: 20260322-124600.txt)
    """
    if not directory.exists():
        print(f"目录不存在: {directory}")
        return []

    pattern = re.compile(r'^(\d{8})-(\d{6})\.txt$')
    files = []

    for file_path in directory.glob('*.txt'):
        match = pattern.match(file_path.name)
        if match:
            date_str = match.group(1)  # YYYYMMDD
            time_str = match.group(2)  # HHMMSS
            datetime_str = f"{date_str}{time_str}"  # YYYYMMDDHHMMSS
            files.append((file_path, datetime_str))

    # 按时间戳排序（从早到晚）
    files.sort(key=lambda x: x[1])

    return [f[0] for f in files]


# ==================== JSON 解析 ====================

def parse_order_file(file_path: Path) -> List[Dict[str, Any]]:
    """
    解析订单文件

    文件内容是一个JSON字符串，可能被外层引号包裹
    """
    import ast

    with open(file_path, 'r', encoding='utf-8') as f:
        content = f.read().strip()

    # 去除可能的外层引号
    if content.startswith('"') and content.endswith('"'):
        content = content[1:-1]

    # 使用 ast.literal_eval 处理转义字符，保留UTF-8编码
    # 这种方法可以正确处理类似 \" 的转义，同时不破坏中文字符
    try:
        # 方法1: 尝试直接解析（内容已经是正确的JSON）
        data = json.loads(content)
    except json.JSONDecodeError:
        try:
            # 方法2: 使用 ast.literal_eval 处理转义
            content = ast.literal_eval(f'"{content}"')
            data = json.loads(content)
        except:
            # 方法3: 使用 encode('utf-8').decode('unicode_escape')
            content = content.encode('utf-8').decode('unicode_escape')
            data = json.loads(content)

    # 提取订单数组
    orders = data.get('data', {}).get('data', [])

    return orders


# ==================== 主处理流程 ====================

def process_orders():
    """
    主处理流程：
    1. 扫描订单文件
    2. 按时间顺序解析
    3. 去重存储
    4. 输出统计信息
    """
    db = OrderDatabase()
    db.connect()
    db.create_table()

    # 扫描文件
    files = scan_order_files()
    print(f"找到 {len(files)} 个订单文件")

    if not files:
        print("没有找到订单文件，退出")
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
            orders = parse_order_file(file_path)
            print(f"  解析到 {len(orders)} 个订单")

            for order_data in orders:
                try:
                    # 创建订单记录
                    record = OrderRecord.from_api_data(order_data)

                    # 插入或更新
                    action = db.insert_or_update(record)

                    if action == 'insert':
                        inserted_count += 1
                    elif action == 'update':
                        updated_count += 1

                    total_orders += 1

                except Exception as e:
                    print(f"    处理订单失败: {order_data.get('id', 'unknown')} - {e}")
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
    print(f"  状态分布:")
    for status, count in stats['status_count'].items():
        print(f"    {status}: {count}")

    db.close()


if __name__ == '__main__':
    process_orders()
