"""工作流模块

这个模块负责将各个功能模块集成在一起，形成完整的数据处理流水线。

典型流程:
1. 下载 (downloader) → 获取 Excel 文件
2. 解析 (parser) → 提取数据
3. 存储 (database) → 保存到数据库
"""

from .data_pipeline import DataPipeline

__all__ = ["DataPipeline"]
