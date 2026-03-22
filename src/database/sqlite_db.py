"""数据库模块

提供 SQLite 数据库操作功能

表结构:
1. offers - offer 信息表 (offerId, offerTitle)
2. offer_details - offer 明细表 (全部字段)
3. offer_details_history - 历史快照表
"""

import sqlite3
import pandas as pd
from pathlib import Path
from typing import Optional, List, Dict, Any
from contextlib import contextmanager
from datetime import datetime


# 定义表结构
OFFER_COLUMNS = ["offerId", "offerTitle"]

OFFER_DETAIL_COLUMNS = [
    "offerId",
    "offerTitle",
    "dateRange",  # 日期范围参数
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

# 历史表字段（包含快照元数据）
# 注意：offerId 在 OFFER_DETAIL_COLUMNS 中已包含，这里不重复添加
HISTORY_COLUMNS = [
    "snapshot_date",  # 快照日期 YYYY-MM-DD
    "month",          # 归属月份 YYYY-MM
] + OFFER_DETAIL_COLUMNS


class Database:
    """数据库操作类"""

    def __init__(self, db_path: str | Path = "data/database_1688.db"):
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
            cursor.execute("DROP TABLE IF EXISTS offer_details_history")
            cursor.execute("DROP TABLE IF EXISTS offer_details")
            cursor.execute("DROP TABLE IF EXISTS offers")

            # 创建 offers 表
            cursor.execute("""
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

            # 创建 offer_details_history 表
            history_columns_def = ",\n".join([f"    {col} TEXT" for col in HISTORY_COLUMNS])
            cursor.execute(f"""
                CREATE TABLE offer_details_history (
                    {history_columns_def},
                    PRIMARY KEY (offerId, snapshot_date)
                )
            """)

            # 创建历史表索引
            cursor.execute("CREATE INDEX idx_history_month ON offer_details_history(month)")
            cursor.execute("CREATE INDEX idx_history_offer ON offer_details_history(offerId)")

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

    def get_offer(self, offer_id: str) -> Optional[Dict[str, Any]]:
        """
        获取单个 offer 信息

        Args:
            offer_id: offer ID

        Returns:
            offer 信息字典，不存在则返回 None
        """
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM offers WHERE offerId = ?", (offer_id,))
            row = cursor.fetchone()
            return dict(row) if row else None

    def get_offer_detail(self, offer_id: str) -> Optional[Dict[str, Any]]:
        """
        获取单个 offer 详情

        Args:
            offer_id: offer ID

        Returns:
            offer 详情字典，不存在则返回 None
        """
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM offer_details WHERE offerId = ?", (offer_id,))
            row = cursor.fetchone()
            return dict(row) if row else None

    def upsert_with_report(self, offers_df: pd.DataFrame, details_df: pd.DataFrame) -> Dict[str, Any]:
        """
        插入数据并生成变更报告

        Args:
            offers_df: offer 数据
            details_df: offer 详情数据

        Returns:
            变更报告字典
        """
        if offers_df.empty or details_df.empty:
            return {
                "new": 0,
                "modified": 0,
                "unchanged": 0,
                "modifications": []
            }

        new_count = 0
        modified_count = 0
        unchanged_count = 0
        modifications = []

        with self._get_connection() as conn:
            cursor = conn.cursor()

            for _, row in details_df.iterrows():
                offer_id = row["offerId"]
                offer_title = row["offerTitle"]

                # 检查是否已存在
                cursor.execute("SELECT offerTitle FROM offers WHERE offerId = ?", (offer_id,))
                existing = cursor.fetchone()

                if existing is None:
                    # 新增
                    new_count += 1
                elif existing["offerTitle"] != offer_title:
                    # 标题变更
                    modified_count += 1
                    modifications.append({
                        "offerId": offer_id,
                        "old_title": existing["offerTitle"],
                        "new_title": offer_title
                    })
                else:
                    # 无变化
                    unchanged_count += 1

            # 执行插入（使用 REPLACE 更新标题变更）
            # 插入 offers
            cursor.executemany("""
                INSERT OR REPLACE INTO offers (offerId, offerTitle)
                VALUES (?, ?)
            """, offers_df[["offerId", "offerTitle"]].values.tolist())

            # 插入 offer_details（确保列顺序正确）
            df_to_insert = details_df[OFFER_DETAIL_COLUMNS]
            placeholders = ", ".join(["?"] * len(OFFER_DETAIL_COLUMNS))
            cursor.executemany(f"""
                INSERT OR REPLACE INTO offer_details ({", ".join(OFFER_DETAIL_COLUMNS)})
                VALUES ({placeholders})
            """, df_to_insert.values.tolist())

            conn.commit()

        return {
            "new": new_count,
            "modified": modified_count,
            "unchanged": unchanged_count,
            "modifications": modifications
        }

    def archive_month(self, month: str, snapshot_date: Optional[str] = None) -> Dict[str, int]:
        """
        归档指定月份的数据

        Args:
            month: 月份，格式 "YYYY-MM"
            snapshot_date: 快照日期，格式 "YYYY-MM-DD"，默认为月份最后一天

        Returns:
            归档结果统计
        """
        # 获取当前所有数据
        current_data = self.get_offer_details()

        if current_data.empty:
            return {"archived": 0}

        # 确定快照日期
        if snapshot_date is None:
            # 使用月份最后一天
            year, mon = month.split("-")
            if int(mon) == 12:
                snapshot_date = f"{int(year) + 1}-01-01"
            else:
                snapshot_date = f"{year}-{int(mon) + 1:02d}-01"

        # 添加快照元数据
        current_data = current_data.copy()
        current_data["snapshot_date"] = snapshot_date
        current_data["month"] = month

        # 确保列顺序
        df_to_insert = current_data[[col for col in HISTORY_COLUMNS if col in current_data.columns]]

        with self._get_connection() as conn:
            cursor = conn.cursor()

            # 插入历史表
            placeholders = ", ".join(["?"] * len(HISTORY_COLUMNS))
            cursor.executemany(f"""
                INSERT OR REPLACE INTO offer_details_history ({", ".join(HISTORY_COLUMNS)})
                VALUES ({placeholders})
            """, df_to_insert.values.tolist())

            conn.commit()
            return {"archived": cursor.rowcount}

    def get_history(self, month: Optional[str] = None, offer_id: Optional[str] = None) -> pd.DataFrame:
        """
        获取历史数据

        Args:
            month: 月份筛选，格式 "YYYY-MM"
            offer_id: offer ID 筛选

        Returns:
            历史数据 DataFrame
        """
        query = "SELECT * FROM offer_details_history WHERE 1=1"
        params = []

        if month:
            query += " AND month = ?"
            params.append(month)

        if offer_id:
            query += " AND offerId = ?"
            params.append(offer_id)

        query += " ORDER BY snapshot_date, offerId"

        with self._get_connection() as conn:
            return pd.read_sql_query(query, conn, params=params)

    def get_history_months(self) -> List[str]:
        """
        获取所有已归档的月份列表

        Returns:
            月份列表，格式 ["YYYY-MM", ...]
        """
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT DISTINCT month FROM offer_details_history ORDER BY month")
            return [row["month"] for row in cursor.fetchall()]


def init_database(db_path: str | Path = "data/database_1688.db") -> Database:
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
