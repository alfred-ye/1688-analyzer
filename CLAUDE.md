# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## 项目概述

1688-analyzer 是一个 Python 数据获取与分析工具，用于从 1688 平台获取数据，并进行整理、归纳和存储。

## 技术栈

- **语言**: Python 3.10+
- **数据库**: SQLite3
- **数据处理**: pandas
- **Excel 支持**: openpyxl (xlsx), xlrd (xls)
- **HTTP 请求**: requests (同步), aiohttp (异步)
- **文件操作**: aiofiles (异步)

## 项目结构

```
1688-analyzer/
├── src/
│   ├── config/          # 配置管理
│   ├── database/        # 数据库操作 (SQLite)
│   ├── downloader/      # 文件下载模块
│   ├── parser/          # Excel 解析模块
│   └── utils/           # 工具函数
├── data/
│   ├── downloads/       # 下载的文件存储目录
│   └── database_1688.db      # SQLite 数据库文件
├── tests/               # 测试文件
├── .venv-home/          # Python 虚拟环境
├── pyproject.toml       # 项目配置
└── requirements.txt     # 依赖列表
```

## 开发命令

### 激活虚拟环境
```bash
# Windows
.venv-home\Scripts\activate

# Linux/Mac
source .venv-home/bin/activate
```

### 安装依赖
```bash
# 使用虚拟环境中的 pip
.venv-home/Scripts/pip install -r requirements.txt
```

### 验证环境
```bash
# 运行验证脚本
python verify_setup.py
```

### 运行测试
```bash
pytest tests/
```

### 代码格式化
```bash
black src/ tests/
ruff check src/ tests/
```

## 核心模块说明

### src/config/
配置管理模块，负责加载和管理项目配置。

### src/database/
数据库操作模块，使用 SQLite 进行数据持久化。

### src/downloader/
文件下载模块，支持同步和异步下载。

### src/parser/
Excel 解析模块，使用 pandas 读取和解析 xls/xlsx 文件。

### src/utils/
通用工具函数集合。

## 数据库

项目使用 SQLite 数据库，数据库文件位于 `data/database_1688.db`。

## 注意事项

- 虚拟环境目录为 `.venv-home`
- 下载的文件默认存储在 `data/downloads/` 目录
- 所有源代码放在 `src/` 目录下
