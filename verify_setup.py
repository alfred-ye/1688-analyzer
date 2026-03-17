#!/usr/bin/env python
"""1688-analyzer 项目环境验证脚本

验证 Python 环境和所有依赖是否正确安装。
运行方式: python verify_setup.py
"""

import sys
from pathlib import Path

# 设置控制台编码为 UTF-8（Windows 兼容）
if sys.platform == "win32":
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')

# ANSI 颜色代码
GREEN = "\033[92m"
RED = "\033[91m"
YELLOW = "\033[93m"
RESET = "\033[0m"


def print_success(msg: str) -> None:
    print(f"{GREEN}[OK]{RESET} {msg}")


def print_error(msg: str) -> None:
    print(f"{RED}[FAIL]{RESET} {msg}")


def print_info(msg: str) -> None:
    print(f"{YELLOW}[INFO]{RESET} {msg}")


def check_python_version() -> bool:
    """检查 Python 版本"""
    print_info("检查 Python 版本...")
    version = sys.version_info
    if version >= (3, 10):
        print_success(f"Python 版本: {version.major}.{version.minor}.{version.micro}")
        return True
    else:
        print_error(f"Python 版本过低: {version.major}.{version.minor}.{version.micro} (需要 >= 3.10)")
        return False


def check_dependencies() -> bool:
    """检查依赖包"""
    print_info("\n检查依赖包...")

    dependencies = [
        ("pandas", "Excel/数据处理"),
        ("openpyxl", "XLSX 文件支持"),
        ("xlrd", "XLS 文件支持"),
        ("requests", "HTTP 请求"),
        ("aiohttp", "异步 HTTP"),
        ("aiofiles", "异步文件操作"),
    ]

    all_ok = True
    for package, description in dependencies:
        try:
            __import__(package)
            print_success(f"{package:15} - {description}")
        except ImportError:
            print_error(f"{package:15} - 未安装")
            all_ok = False

    return all_ok


def check_project_structure() -> bool:
    """检查项目目录结构"""
    print_info("\n检查项目目录结构...")

    required_dirs = [
        "src/config",
        "src/database",
        "src/downloader",
        "src/parser",
        "src/utils",
        "data/downloads",
        "tests",
    ]

    all_ok = True
    for dir_path in required_dirs:
        path = Path(dir_path)
        if path.exists() and path.is_dir():
            print_success(f"{dir_path}/")
        else:
            print_error(f"{dir_path}/ - 不存在")
            all_ok = False

    return all_ok


def check_sqlite() -> bool:
    """检查 SQLite 支持"""
    print_info("\n检查 SQLite 支持...")
    try:
        import sqlite3

        # 测试创建数据库
        test_db = Path("data/test.db")
        test_db.parent.mkdir(parents=True, exist_ok=True)

        conn = sqlite3.connect(str(test_db))
        conn.execute("SELECT sqlite_version()")
        conn.close()
        test_db.unlink()

        print_success(f"SQLite 版本: {sqlite3.sqlite_version}")
        return True
    except Exception as e:
        print_error(f"SQLite 不可用: {e}")
        return False


def main() -> int:
    """主函数"""
    print("=" * 50)
    print("1688-analyzer 项目环境验证")
    print("=" * 50)

    results = [
        check_python_version(),
        check_dependencies(),
        check_project_structure(),
        check_sqlite(),
    ]

    print("\n" + "=" * 50)
    if all(results):
        print_success("所有检查通过！项目已正确初始化。")
        return 0
    else:
        print_error("部分检查失败，请检查上述错误。")
        return 1


if __name__ == "__main__":
    sys.exit(main())
