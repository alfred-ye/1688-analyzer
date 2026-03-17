"""数据库模块

提供 SQLite 数据库操作功能

表结构:
1. offers - offer 信息表 (offerId, offerTitle)
2. offer_details - offer 明细表 (全部字段)
"""

import sqlite3
import pandas as pd
from pathlib import Path
from typing import Optional, List
from contextlib import contextmanager


# 定义表结构
OFFER_COLUMNS = ["offerId", "offerTitle"]

OFFER_DETAIL_COLUMNS = [
    "offerId",
    "offerTitle",
    "itemRevealCnt",
    "itemAdRevealCnt",
    "uv",
    "pv",
    "itemAdGuidPv",
    "clickRate",
    "detailJumpRate",
    "remainTime",
    "placeOrderByrCnt",
    "crtOrdAmt",
    "crtOrdItemQty",
    "payByrCnt",
    "payAmt",
    "payItemQty",
    "payNewByrCnt",
    "payOldByrCnt",
    "payRate",
    "perByrAmt",
    "perPayCnt",
    "itemAvgPayAmt",
    "cltByrCnt",
    "additionByrCnt",
    "additionItemQty",
    "shopCartByrCnt",
    "shopCartAmt",
    "visitCartRate",
    "visitCltRate",
]


class Database:
    """数据库操作类"""

    def __init__(self, db_path: str | Path = "data/database.db"):
        """
        初始化数据库

        Args:
            db_path: 数据库文件路径
        """
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)

    @contextmanager
    def _get_connection(self):
        """获取数据库连接（上下文管理器）"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row  # 返回字典式行
        try:
            yield conn
        finally:
            conn.close()

    def init_tables(self):
        """初始化数据库表"""
        with self._get_connection() as conn:
            cursor = conn.cursor()

            # 删除旧表（如果存在）
            cursor.execute("DROP TABLE IF EXISTS offer_details")
            cursor.execute("DROP TABLE IF EXISTS offers")

            # 创建 offers 表
            cursor.execute(f"""
                CREATE TABLE offers (
                    offerId TEXT PRIMARY KEY,
                    offerTitle TEXT
                )
            """)

            # 创建 offer_details 表
            columns_def = ",\n".join([f"    {col} TEXT" for col in OFFER_DETAIL_COLUMNS])
            cursor.execute(f"""
                CREATE TABLE offer_details (
                    {columns_def},
                    PRIMARY KEY (offerId)
                )
            """)

            conn.commit()

    def insert_offers(self, df: pd.DataFrame) -> int:
        """
        插入 offer 数据

        Args:
            df: 包含 offerId 和 offerTitle 的 DataFrame

        Returns:
            插入的行数
        """
        if df.empty:
            return 0

        with self._get_connection() as conn:
            cursor = conn.cursor()

            # 使用 INSERT OR REPLACE 避免重复
            cursor.executemany("""
                INSERT OR REPLACE INTO offers (offerId, offerTitle)
                VALUES (?, ?)
            """, df[["offerId", "offerTitle"]].values.tolist())

            conn.commit()
            return cursor.rowcount

    def insert_offer_details(self, df: pd.DataFrame) -> int:
        """
        插入 offer 详情数据

        Args:
            df: 包含所有字段的 DataFrame

        Returns:
            插入的行数
        """
        if df.empty:
            return 0

        with self._get_connection() as conn:
            cursor = conn.cursor()

            # 确保列顺序正确
            df_to_insert = df[OFFER_DETAIL_COLUMNS]

            # 使用 INSERT OR REPLACE 避免重复
            placeholders = ", ".join(["?"] * len(OFFER_DETAIL_COLUMNS))
            cursor.executemany(f"""
                INSERT OR REPLACE INTO offer_details ({", ".join(OFFER_DETAIL_COLUMNS)})
                VALUES ({placeholders})
            """, df_to_insert.values.tolist())

            conn.commit()
            return cursor.rowcount

    def insert_data(self, offers_df: pd.DataFrame, details_df: pd.DataFrame) -> dict:
        """
        插入所有数据

        Args:
            offers_df: offer 数据
            details_df: offer 详情数据

        Returns:
            插入结果统计
        """
        offer_count = self.insert_offers(offers_df)
        detail_count = self.insert_offer_details(details_df)

        return {
            "offers_inserted": offer_count,
            "details_inserted": detail_count
        }

    def get_offers(self) -> pd.DataFrame:
        """获取所有 offer 数据"""
        with self._get_connection() as conn:
            return pd.read_sql_query("SELECT * FROM offers ORDER BY offerId", conn)

    def get_offer_details(self) -> pd.DataFrame:
        """获取所有 offer 详情数据"""
        with self._get_connection() as conn:
            return pd.read_sql_query("SELECT * FROM offer_details ORDER BY offerId", conn)

    def get_stats(self) -> dict:
        """获取数据库统计信息"""
        with self._get_connection() as conn:
            cursor = conn.cursor()

            cursor.execute("SELECT COUNT(*) as count FROM offers")
            offer_count = cursor.fetchone()["count"]

            cursor.execute("SELECT COUNT(*) as count FROM offer_details")
            detail_count = cursor.fetchone()["count"]

            return {
                "offer_count": offer_count,
                "detail_count": detail_count
            }


def init_database(db_path: str | Path = "data/database.db") -> Database:
    """
    便捷函数：初始化数据库并返回 Database 实例

    Args:
        db_path: 数据库文件路径

    Returns:
        Database 实例
    """
    db = Database(db_path)
    db.init_tables()
    return db
