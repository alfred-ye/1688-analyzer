"""数据流水线模块

负责将下载、解析、存储等功能串联成完整的工作流
"""

from pathlib import Path
from typing import Optional, Callable
import sys

# 添加 src 到路径以支持直接运行
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from src.downloader import BatchDownloader
from src.parser import ExcelParser  # 待实现
from src.database import Database  # 待实现


class DataPipeline:
    """数据流水线 - 1688 数据获取与处理"""

    def __init__(
        self,
        cookie: str,
        save_dir: str | Path = "data/downloads/products",
        db_path: str | Path = "data/database_1688.db"
    ):
        """
        初始化数据流水线

        Args:
            cookie: 1688 Cookie
            save_dir: 下载文件保存目录
            db_path: 数据库路径
        """
        self.cookie = cookie
        self.save_dir = Path(save_dir)
        self.db_path = Path(db_path)

        # 初始化各模块
        self.downloader = BatchDownloader(cookie, save_dir)
        # self.parser = ExcelParser()  # 待实现
        # self.database = Database(db_path)  # 待实现

    def download(
        self,
        url_template: str,
        total_pages: int,
        start_page: int = 1,
        progress_callback: Optional[Callable] = None
    ):
        """
        下载数据文件

        Args:
            url_template: URL 模板
            total_pages: 总页数
            start_page: 起始页码
            progress_callback: 进度回调

        Returns:
            (成功列表, 失败列表)
        """
        return self.downloader.download(
            url_template=url_template,
            total_pages=total_pages,
            start_page=start_page,
            progress_callback=progress_callback
        )

    def parse(self, files: list[Path]):
        """解析 Excel 文件 (待实现)"""
        pass

    def save(self, data: list):
        """保存到数据库 (待实现)"""
        pass

    def run(
        self,
        url_template: str,
        total_pages: int,
        start_page: int = 1
    ):
        """
        运行完整流水线: 下载 → 解析 → 存储

        Args:
            url_template: URL 模板
            total_pages: 总页数
            start_page: 起始页码
        """
        # 1. 下载
        results, failed = self.download(url_template, total_pages, start_page)

        # 2. 解析 (待实现)
        # data = self.parse(results)

        # 3. 存储 (待实现)
        # self.save(data)

        return results, failed
