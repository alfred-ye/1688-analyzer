"""
1688订单数据解析脚本

用于解析从1688平台获取的订单JSON数据，并将其转换为可操作的Python对象。
"""

import json
from dataclasses import dataclass, field
from typing import List, Optional, Dict, Any
from datetime import datetime


# ============== 数据类定义 ==============

@dataclass
class BuyerInfo:
    """买家信息"""
    user_id: str
    login_id: str
    nick: str
    level: str
    is_1688_plus: bool
    shop_new_user: bool
    order_place_name: str

    @classmethod
    def from_dict(cls, data: Dict) -> 'BuyerInfo':
        return cls(
            user_id=data.get('userId', ''),
            login_id=data.get('loginId', ''),
            nick=data.get('nick', ''),
            level=data.get('level', ''),
            is_1688_plus=data.get('is1688Plus', False),
            shop_new_user=data.get('shopNewUser', False),
            order_place_name=data.get('orderPlaceName', ''),
        )


@dataclass
class SellerInfo:
    """卖家信息"""
    user_id: str
    login_id: str
    company_name: str
    purchase: str

    @classmethod
    def from_dict(cls, data: Dict) -> 'SellerInfo':
        return cls(
            user_id=data.get('userId', ''),
            login_id=data.get('loginId', ''),
            company_name=data.get('companyName', ''),
            purchase=data.get('purchase', '0'),
        )


@dataclass
class OrderEntry:
    """订单条目（商品）信息"""
    entry_id: str
    product_name: str
    price: str  # 单价（分为单位）
    actual_unit_price: str  # 实际单价
    amount: str  # 总金额（分为单位）
    quantity: Dict[str, Any]  # 数量信息
    entry_status: str
    main_summ_image_url: str
    source_id: str
    spec_info: Optional[Dict] = None
    industry_securities: List[Dict] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: Dict) -> 'OrderEntry':
        return cls(
            entry_id=data.get('entryId', ''),
            product_name=data.get('productName', ''),
            price=data.get('price', '0'),
            actual_unit_price=data.get('actualUnitPrice', '0'),
            amount=data.get('amount', '0'),
            quantity=data.get('quantity', {}),
            entry_status=data.get('entryStatus', ''),
            main_summ_image_url=data.get('mainSummImageUrl', ''),
            source_id=data.get('sourceId', ''),
            spec_info=data.get('specInfo'),
            industry_securities=data.get('industrySecurities', []),
        )


@dataclass
class StepOrder:
    """分步订单信息"""
    step_no: int
    step_name: str
    step_order_id: str
    step_status: str
    goods_fee: str  # 商品金额（分）
    post_fee: str  # 运费（分）
    pay_fee: str  # 应付金额（分）
    paid_fee: str  # 已付金额（分）
    discount_fee: str  # 优惠金额（分）
    is_first_step: bool
    is_last_step: bool
    gmt_create: int
    gmt_start: int
    gmt_end: int

    @classmethod
    def from_dict(cls, data: Dict) -> 'StepOrder':
        return cls(
            step_no=data.get('stepNo', 0),
            step_name=data.get('stepName', ''),
            step_order_id=data.get('stepOrderId', ''),
            step_status=data.get('stepStatus', ''),
            goods_fee=data.get('goodsFee', '0'),
            post_fee=data.get('postFee', '0'),
            pay_fee=data.get('payFee', '0'),
            paid_fee=data.get('paidFee', '0'),
            discount_fee=data.get('discountFee', '0'),
            is_first_step=data.get('isFirstStep', False),
            is_last_step=data.get('isLastStep', False),
            gmt_create=data.get('gmtCreate', 0),
            gmt_start=data.get('gmtStart', 0),
            gmt_end=data.get('gmtEnd', 0),
        )


@dataclass
class ServiceOrder:
    """服务订单（如保险、保障服务等）"""
    service_code: str
    service_short_code: str
    product_name: str
    category: str
    payer: str
    role: str
    sum_payment: str

    @classmethod
    def from_dict(cls, data: Dict) -> 'ServiceOrder':
        return cls(
            service_code=data.get('serviceCode', ''),
            service_short_code=data.get('serviceShortCode', ''),
            product_name=data.get('productName', ''),
            category=data.get('category', ''),
            payer=data.get('payer', ''),
            role=data.get('role', ''),
            sum_payment=data.get('sumPayment', '0'),
        )


@dataclass
class Order:
    """1688订单对象"""
    # 基础信息
    order_id: str
    status: str
    status_label: str
    gmt_create: str  # 创建时间

    # 金额信息（单位：分）
    sum_payment: str  # 订单总金额
    sum_product_payment: str  # 商品总金额
    carriage: str  # 运费
    adjust_fee: str  # 调整金额
    all_promotion_fee: str  # 总优惠金额

    # 买家/卖家信息
    buyer_info: BuyerInfo
    seller_info: SellerInfo

    # 订单详情
    order_entries: List[OrderEntry]  # 订单商品列表
    new_step_orders: List[StepOrder]  # 分步订单信息
    service_order_list: List[ServiceOrder]  # 服务订单列表

    # 扩展信息
    biz_type: str
    original_sum_payment: str
    order_extension: Dict[str, Any]
    order_permission: Dict[str, Any]

    @classmethod
    def from_dict(cls, data: Dict) -> 'Order':
        return cls(
            order_id=data.get('id', ''),
            status=data.get('status', ''),
            status_label=data.get('statusLabel', ''),
            gmt_create=data.get('gmtCreate', ''),
            sum_payment=data.get('sumPayment', '0'),
            sum_product_payment=data.get('sumProductPayment', '0'),
            carriage=data.get('carriage', '0'),
            adjust_fee=data.get('adjustFee', '0'),
            all_promotion_fee=data.get('allPromotionFee', '0'),
            buyer_info=BuyerInfo.from_dict(data.get('buyerInfo', {})),
            seller_info=SellerInfo.from_dict(data.get('sellerInfo', {})),
            order_entries=[OrderEntry.from_dict(entry) for entry in data.get('orderEntries', [])],
            new_step_orders=[StepOrder.from_dict(step) for step in data.get('newStepOrders', [])],
            service_order_list=[ServiceOrder.from_dict(svc) for svc in data.get('serviceOrderList', [])],
            biz_type=data.get('bizType', ''),
            original_sum_payment=data.get('originalSumPayment', '0'),
            order_extension=data.get('orderExtension', {}),
            order_permission=data.get('orderPermission', {}),
        )

    def get_total_amount_yuan(self) -> float:
        """获取订单总金额（元）"""
        return float(self.sum_payment) / 100

    def get_carriage_yuan(self) -> float:
        """获取运费（元）"""
        return float(self.carriage) / 100

    def get_product_amount_yuan(self) -> float:
        """获取商品总金额（元）"""
        return float(self.sum_product_payment) / 100


@dataclass
class OrderResponse:
    """订单API响应"""
    orders: List[Order]
    success: bool = True

    @classmethod
    def from_json(cls, json_str: str) -> 'OrderResponse':
        """从JSON字符串解析"""
        data = json.loads(json_str)
        orders_data = data.get('data', {}).get('data', [])
        orders = [Order.from_dict(order) for order in orders_data]
        return cls(orders=orders)


# ============== 工具函数 ==============

def parse_order_file(file_path: str) -> OrderResponse:
    """解析订单文件"""
    with open(file_path, 'r', encoding='utf-8') as f:
        content = f.read().strip()
    # 去除可能的外层引号
    if content.startswith('"') and content.endswith('"'):
        content = content[1:-1]
    # 处理转义字符
    content = content.encode('utf-8').decode('unicode_escape')
    return OrderResponse.from_json(content)


def print_order_summary(order: Order):
    """打印订单摘要信息"""
    print(f"""
{'='*60}
订单ID: {order.order_id}
订单状态: {order.status} ({order.status_label})
创建时间: {order.gmt_create}
{'='*60}
【金额信息】
  订单总额: ¥{order.get_total_amount_yuan():.2f}
  商品金额: ¥{order.get_product_amount_yuan():.2f}
  运费: ¥{order.get_carriage_yuan():.2f}

【买家信息】
  买家ID: {order.buyer_info.user_id}
  买家昵称: {order.buyer_info.nick}
  买家等级: {order.buyer_info.level}

【卖家信息】
  卖家ID: {order.seller_info.user_id}
  公司名称: {order.seller_info.company_name}

【商品列表】
""")
    for idx, entry in enumerate(order.order_entries, 1):
        qty = entry.quantity.get('realAmount', 0)
        price_yuan = float(entry.price) / 100
        print(f"  {idx}. {entry.product_name}")
        print(f"     单价: ¥{price_yuan:.2f} x {qty} = ¥{float(entry.amount)/100:.2f}")

    if order.service_order_list:
        print(f"\n【服务列表】")
        for svc in order.service_order_list:
            print(f"  - {svc.product_name} ({svc.category})")


# ============== 主程序 ==============

if __name__ == '__main__':
    import sys
    import io

    # 设置UTF-8输出
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

    file_path = 'data/downloads/orders/20260322-124031.txt'

    # 解析订单数据
    response = parse_order_file(file_path)

    print(f"\n共解析到 {len(response.orders)} 个订单\n")

    # 查找特定订单
    target_id = "3288479523165043572"
    target_order = next((o for o in response.orders if o.order_id == target_id), None)

    if target_order:
        print_order_summary(target_order)
    else:
        print(f"未找到订单ID: {target_id}")

    # 统计信息
    print(f"\n\n{'='*60}")
    print("【数据统计】")
    print(f"{'='*60}")
    print(f"总订单数: {len(response.orders)}")

    status_count = {}
    for order in response.orders:
        status_count[order.status] = status_count.get(order.status, 0) + 1

    print(f"\n订单状态分布:")
    for status, count in status_count.items():
        print(f"  {status}: {count} 个")
