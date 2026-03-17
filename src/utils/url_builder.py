"""URL 构建工具模块"""

from urllib.parse import urlencode, urlparse, parse_qsl, urlunparse
from dataclasses import dataclass
from typing import Any


@dataclass
class UrlTemplate:
    """URL 模板类，用于管理带参数的 URL"""

    base_url: str
    params: dict[str, Any]

    @classmethod
    def from_string(cls, url: str) -> "UrlTemplate":
        """从 URL 字符串创建模板"""
        parsed = urlparse(url)
        params = dict(parse_qsl(parsed.query))
        # 移除基础 URL 中的查询参数
        base_url = urlunparse((parsed.scheme, parsed.netloc, parsed.path, None, None, None))
        return cls(base_url=base_url, params=params)

    def build(self, **kwargs) -> str:
        """构建 URL，可选更新部分参数"""
        updated_params = self.params.copy()
        updated_params.update(kwargs)
        query_string = urlencode(updated_params)
        return urlunparse((
            urlparse(self.base_url).scheme,
            urlparse(self.base_url).netloc,
            urlparse(self.base_url).path,
            None,
            query_string,
            None
        ))

    def get_param(self, key: str, default: Any = None) -> Any:
        """获取参数值"""
        return self.params.get(key, default)

    def set_param(self, key: str, value: Any) -> None:
        """设置参数值"""
        self.params[key] = value

    def __str__(self) -> str:
        """返回当前 URL"""
        return self.build()
