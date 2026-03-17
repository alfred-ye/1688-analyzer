"""HTTP 文件下载器模块"""

import asyncio
from pathlib import Path
from typing import Optional
import aiohttp
import aiofiles
import requests


# Content-Type 到文件扩展名的映射
CONTENT_TYPE_MAP = {
    "application/vnd.ms-excel": ".xls",
    "application/msexcel": ".xls",  # 1688 使用这个 Content-Type
    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet": ".xlsx",
    "application/json": ".json",
    "application/octet-stream": ".bin",  # 默认二进制
    "text/plain": ".txt",
    "text/html": ".html",
    "application/zip": ".zip",
}


def get_extension_from_content_type(content_type: str) -> str:
    """
    根据响应的 Content-Type 获取文件扩展名

    Args:
        content_type: HTTP 响应的 Content-Type 头

    Returns:
        文件扩展名（包含点号）
    """
    # 移除可能的字符编码参数，如 "application/json; charset=utf-8"
    ct = content_type.split(";")[0].strip()

    return CONTENT_TYPE_MAP.get(ct, ".bin")


def build_headers(cookie: str, user_agent: str = None) -> dict:
    """
    构建带有 Cookie 的请求头

    Args:
        cookie: Cookie 字符串
        user_agent: User-Agent，默认使用 Chrome 浏览器

    Returns:
        请求头字典
    """
    if user_agent is None:
        user_agent = (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/131.0.0.0 Safari/537.36"
        )
    return {
        "User-Agent": user_agent,
        "Cookie": cookie,
        "Referer": "https://sycm.1688.com/",
    }


class HttpDownloader:
    """异步 HTTP 文件下载器"""

    def __init__(self, save_dir: str | Path = "data/downloads"):
        """
        初始化下载器

        Args:
            save_dir: 文件保存目录
        """
        self.save_dir = Path(save_dir)
        self.save_dir.mkdir(parents=True, exist_ok=True)

    async def download(
        self,
        url: str,
        filename: Optional[str] = None,
        headers: Optional[dict] = None
    ) -> Path:
        """
        下载单个文件

        Args:
            url: 下载地址
            filename: 保存的文件名，如未指定则从 URL 中提取
            headers: 请求头

        Returns:
            保存的文件路径
        """
        if filename is None:
            filename = url.split("/")[-1].split("?")[0] or "downloaded_file"

        filepath = self.save_dir / filename

        async with aiohttp.ClientSession() as session:
            async with session.get(url, headers=headers or {}) as response:
                response.raise_for_status()

                async with aiofiles.open(filepath, "wb") as f:
                    async for chunk in response.content.iter_chunked(8192):
                        await f.write(chunk)

        return filepath

    async def download_pages(
        self,
        url_template: str,
        page_param: str = "page",
        start_page: int = 1,
        total_pages: int = 1,
        filename_template: str = "page_{page}.json",
        headers: Optional[dict] = None
    ) -> list[Path]:
        """
        批量下载多个页面

        Args:
            url_template: URL 模板，需要包含页码参数
            page_param: 页码参数名，默认为 'page'
            start_page: 起始页码
            total_pages: 总页数
            filename_template: 文件名模板，使用 {page} 作为页码占位符
            headers: 请求头

        Returns:
            下载的文件路径列表
        """
        from ..utils.url_builder import UrlTemplate

        template = UrlTemplate.from_string(url_template)
        tasks = []

        for page in range(start_page, start_page + total_pages):
            url = template.build(**{page_param: page})
            filename = filename_template.format(page=page)
            tasks.append(self.download(url, filename, headers))

        return await asyncio.gather(*tasks)


# 同步版本的便捷函数
def download_sync(
    url: str,
    save_path: str | Path,
    headers: Optional[dict] = None,
    auto_extension: bool = True,
    extension: str = None
) -> tuple[Path, str]:
    """
    同步下载单个文件

    Args:
        url: 下载地址
        save_path: 保存路径
        headers: 请求头
        auto_extension: 是否根据响应 Content-Type 自动添加扩展名
        extension: 强制指定的扩展名（优先级高于 auto_extension）

    Returns:
        (保存的文件路径, Content-Type)
    """
    save_path = Path(save_path)
    save_path.parent.mkdir(parents=True, exist_ok=True)

    response = requests.get(url, headers=headers or {})
    response.raise_for_status()

    content_type = response.headers.get("Content-Type", "")

    # 确定最终文件扩展名
    final_path = save_path
    if not save_path.suffix:
        if extension:
            # 强制指定扩展名
            final_path = save_path.with_suffix(extension)
        elif auto_extension:
            # 根据 Content-Type 自动确定
            ext = get_extension_from_content_type(content_type)
            final_path = save_path.with_suffix(ext)

    with open(final_path, "wb") as f:
        f.write(response.content)

    return final_path, content_type
