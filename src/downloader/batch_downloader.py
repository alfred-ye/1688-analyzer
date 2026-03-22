"""通用批量下载模块

提供通用的批量下载功能，不绑定特定业务逻辑
"""

import time
import random
from pathlib import Path
from typing import Callable, Optional

from .http_downloader import build_headers, download_sync


class BatchDownloader:
    """通用批量下载器"""

    def __init__(
        self,
        cookie: str = None,
        save_dir: str | Path = "data/downloads",
        delay_range: tuple = (1, 3),
        headers: dict = None
    ):
        """
        初始化批量下载器

        Args:
            cookie: Cookie 字符串（可选）
            save_dir: 文件保存目录
            delay_range: 每页下载后延迟范围（秒）
            headers: 自定义请求头（如果提供，则忽略 cookie 参数）
        """
        self.save_dir = Path(save_dir)
        self.save_dir.mkdir(parents=True, exist_ok=True)
        self.delay_range = delay_range

        if headers:
            self.headers = headers
        elif cookie:
            self.headers = build_headers(cookie)
        else:
            self.headers = {}

    def download_page(
        self,
        page: int,
        url_template: str,
        filename: str = None,
        extension: str = None
    ) -> Path:
        """
        下载单页数据

        Args:
            page: 页码
            url_template: URL 模板，需包含 {page} 占位符
            filename: 文件名，默认为 page_{page}
            extension: 文件扩展名（如 .xls, .json）

        Returns:
            下载的文件路径
        """
        url = url_template.format(page=page)
        if filename is None:
            filename = f"page_{page}"

        save_path = self.save_dir / filename

        result_path, _ = download_sync(url, save_path, self.headers, extension=extension)
        return result_path

    def download(
        self,
        url_template: str,
        total_pages: int,
        start_page: int = 1,
        filename_template: str = "page_{page}",
        extension: str = None,
        progress_callback: Optional[Callable] = None
    ) -> tuple[list[Path], list[tuple]]:
        """
        批量下载多页数据

        Args:
            url_template: URL 模板，需包含 {page} 占位符
            total_pages: 总页数
            start_page: 起始页码，默认 1
            filename_template: 文件名模板，使用 {page} 作为页码占位符
            extension: 文件扩展名（如 .xls, .json）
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

                result_path, _ = download_sync(url, save_path, self.headers, extension=extension)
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
