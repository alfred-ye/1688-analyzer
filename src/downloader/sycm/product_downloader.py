"""1688 商品数据下载模块

使用说明:
1. 提供 Cookie
2. 提供 URL 模板和总页数
3. 自动下载第 1 页到第 N 页的所有数据

URL 格式记录:
- 基础 URL: https://sycm.1688.com/ms/item/excel/itemDetailAllEx.json
- 变化参数: page (从 1 开始)
- 固定参数: spm, device, dateRange, dateType, order, orderBy, keyword, itemType, isShowMyConcert
- 返回类型: Excel 文件 (.xls)
- Content-Type: application/msexcel
"""

import time
import random
from pathlib import Path
from typing import Callable, Optional

from ..http_downloader import build_headers, download_sync


# 默认 URL 模板 (1688 商品数据导出格式)
DEFAULT_1688_PRODUCT_URL_TEMPLATE = (
    "https://sycm.1688.com/ms/item/excel/itemDetailAllEx.json"
    "?spm=a360g.21173732.0.0.4877410cMj1uRB"
    "&device=0"
    "&dateRange={date_range}"
    "&dateType=month"
    "&page={page}"
    "&order=desc"
    "&orderBy={order_by}"
    "&keyword="
    "&itemType=all"
    "&isShowMyConcert=false"
)


class ProductDownloader:
    """1688 商品数据批量下载器"""

    def __init__(
        self,
        cookie: str,
        save_dir: str | Path = "data/downloads/products",
        delay_range: tuple = (1, 3)
    ):
        """
        初始化下载器

        Args:
            cookie: Cookie 字符串
            save_dir: 文件保存目录
            delay_range: 每页下载后延迟范围（秒）
        """
        self.cookie = cookie
        self.save_dir = Path(save_dir)
        self.save_dir.mkdir(parents=True, exist_ok=True)
        self.delay_range = delay_range
        self.headers = build_headers(cookie)

    def download_page(
        self,
        page: int,
        url_template: str,
        filename: str = None
    ) -> Path:
        """
        下载单页数据

        Args:
            page: 页码
            url_template: URL 模板，需包含 {page} 占位符
            filename: 文件名，默认为 page_{page}.xls

        Returns:
            下载的文件路径
        """
        url = url_template.format(page=page)
        if filename is None:
            filename = f"page_{page}.xls"

        save_path = self.save_dir / filename

        result_path, _ = download_sync(url, save_path, self.headers, extension=".xls")
        return result_path

    def download(
        self,
        url_template: str,
        total_pages: int,
        start_page: int = 1,
        filename_template: str = "page_{page}.xls",
        progress_callback: Optional[Callable] = None
    ) -> tuple[list[Path], list[tuple]]:
        """
        批量下载多页数据

        Args:
            url_template: URL 模板，需包含 {page} 占位符
            total_pages: 总页数
            start_page: 起始页码，默认 1
            filename_template: 文件名模板，使用 {page} 作为页码占位符
            progress_callback: 进度回调函数，签名为 (page, total, path, error=None) -> None

        Returns:
            (成功下载的文件路径列表, 失败的页码及错误信息)
        """
        results = []
        failed_pages = []

        for page in range(start_page, start_page + total_pages):
            try:
                filename = filename_template.format(page=page)
                url = url_template.format(page=page)
                save_path = self.save_dir / filename

                result_path, _ = download_sync(url, save_path, self.headers, extension=".xls")
                results.append(result_path)

                # 调用进度回调
                if progress_callback:
                    progress_callback(page, start_page + total_pages - 1, result_path)

                # 随机延迟
                if page < start_page + total_pages - 1:  # 最后一页不延迟
                    delay = random.uniform(*self.delay_range)
                    time.sleep(delay)

            except Exception as e:
                failed_pages.append((page, str(e)))
                if progress_callback:
                    progress_callback(page, start_page + total_pages - 1, None, error=str(e))
                continue

        return results, failed_pages


def download_1688_products(
    cookie: str,
    total_pages: int,
    date_range: str,
    start_page: int = 1,
    order_by: str = "payByrCnt",
    url_template: str = None,
    delay_range: tuple = (1, 3),
    save_dir: str | Path = "data/downloads/products",
    progress_callback: Callable = None
) -> tuple[list[Path], list[tuple]]:
    """
    1688 商品数据批量下载的便捷函数

    Args:
        cookie: Cookie 字符串
        total_pages: 总页数
        date_range: 日期范围，格式 "2026-01-01|2026-01-31"
        start_page: 起始页码，默认 1
        order_by: 排序字段，默认 payByrCnt
        url_template: URL 模板，默认使用 1688 商品数据格式
        delay_range: 延迟范围（秒）
        save_dir: 保存目录
        progress_callback: 进度回调函数

    Returns:
        (成功下载的文件路径列表, 失败的页码及错误信息)
    """
    if url_template is None:
        url_template = DEFAULT_1688_PRODUCT_URL_TEMPLATE.format(
            date_range=date_range,
            order_by=order_by
        )

    downloader = ProductDownloader(cookie, save_dir, delay_range)

    return downloader.download(
        url_template=url_template,
        total_pages=total_pages,
        start_page=start_page,
        progress_callback=progress_callback
    )
