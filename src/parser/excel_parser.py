"""Excel 文件解析模块

用于解析 1688 下载的 xls 数据文件

文件结构:
- 前5行: 无用信息
- 第6行: 表头
- 第7行起: 数据（至多20条）

数据表结构:
1. offer 表: offerId, offerTitle
2. offer_detail 表: 全部字段
"""

import pandas as pd
from pathlib import Path
from typing import Optional
import sys

# 添加项目根目录到路径
sys.path.insert(0, str(Path(__file__).parent.parent.parent))


# 字段映射关系
FIELD_MAPPING = {
    "商品ID": "offerId",
    "商品": "offerTitle",  # 修正：列名是"商品"而不是"商品名称"
    "展现次数": "itemRevealCnt",
    "广告展现次数": "itemAdRevealCnt",
    "访客数": "uv",
    "浏览量": "pv",
    "广告点击次数": "itemAdGuidPv",
    "点击转化率": "clickRate",
    "详情页跳失率": "detailJumpRate",
    "平均停留时长": "remainTime",
    "下单买家数": "placeOrderByrCnt",
    "下单金额": "crtOrdAmt",
    "下单商品件数": "crtOrdItemQty",
    "支付买家数": "payByrCnt",
    "支付金额": "payAmt",
    "支付商品件数": "payItemQty",
    "支付新买家数": "payNewByrCnt",
    "支付老买家数": "payOldByrCnt",
    "支付转化率": "payRate",
    "客单价": "perByrAmt",
    "人均购买件数": "perPayCnt",
    "件单价": "itemAvgPayAmt",
    "收藏人数": "cltByrCnt",
    "加购人数": "additionByrCnt",
    "加购件数": "additionItemQty",
    "通过购物车支付的买家数": "shopCartByrCnt",
    "通过购物车支付的金额": "shopCartAmt",
    "加购转化率": "visitCartRate",
    "收藏转化率": "visitCltRate",
    "申请退款金额": "applyRfdAmt",
    "仅退款金额": "applyOnlyRfdAmt",
    "退货退款金额": "applyMAndGRfdAmt",
    "实际退款金额": "rfdAmt",
}


class ExcelParser:
    """Excel 文件解析器"""

    def __init__(self, file_path: str | Path):
        """
        初始化解析器

        Args:
            file_path: Excel 文件路径
        """
        self.file_path = Path(file_path)
        self._df: Optional[pd.DataFrame] = None
        self._header: Optional[list] = None
        self._data: Optional[pd.DataFrame] = None

    def parse(self) -> pd.DataFrame:
        """
        解析 Excel 文件

        Returns:
            解析后的数据 DataFrame
        """
        # 读取整个文件
        df = pd.read_excel(self.file_path, header=None)
        self._df = df

        # 第5行（索引5）是表头，排除第一列"来源"
        self._header = df.iloc[5].tolist()[1:]  # 跳过第一列

        # 第6行（索引6）开始是数据
        # 找到有效数据行（第二列不为空），并跳过第一列"来源"
        data_start = 6
        data_rows = []
        for i in range(data_start, len(df)):
            row = df.iloc[i]
            # 检查是否是有效数据行（第二列"商品ID"不为空）
            if pd.notna(row.iloc[1]):
                # 跳过第一列"来源"
                data_rows.append(row.tolist()[1:])

        # 创建数据 DataFrame
        if data_rows:
            self._data = pd.DataFrame(data_rows, columns=self._header)
        else:
            self._data = pd.DataFrame(columns=self._header)

        return self._data

    def get_offers(self) -> pd.DataFrame:
        """
        获取 offer 信息（仅 offerId 和 offerTitle）

        Returns:
            包含 offerId 和 offerTitle 的 DataFrame
        """
        if self._data is None:
            self.parse()

        result = self._data[["商品ID", "商品"]].copy()
        result.columns = ["offerId", "offerTitle"]
        return result

    def get_offer_details(self) -> pd.DataFrame:
        """
        获取完整的 offer 明细信息

        Returns:
            包含所有字段的 DataFrame，使用英文字段名
        """
        if self._data is None:
            self.parse()

        # 重命名列为英文字段名
        result = self._data.copy()
        result.rename(columns=FIELD_MAPPING, inplace=True)

        return result

    @property
    def header(self) -> list:
        """获取表头"""
        if self._header is None:
            self.parse()
        return self._header

    @property
    def data(self) -> pd.DataFrame:
        """获取原始数据（中文字段名）"""
        if self._data is None:
            self.parse()
        return self._data

    @property
    def row_count(self) -> int:
        """获取数据行数"""
        if self._data is None:
            self.parse()
        return len(self._data)


def parse_xls(file_path: str | Path) -> ExcelParser:
    """
    便捷函数：创建并返回 ExcelParser

    Args:
        file_path: Excel 文件路径

    Returns:
        ExcelParser 实例
    """
    parser = ExcelParser(file_path)
    parser.parse()
    return parser
