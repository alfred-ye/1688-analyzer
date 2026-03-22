# 1688-analyzer

1688 平台数据获取、分析与存储工具。

## 功能

- 读取 Excel (xls/xlsx) 文件
- 从网络下载文件并存储到本地
- 使用 SQLite 数据库进行数据持久化

## 环境要求

- Python 3.10+

## 快速开始

### 1. 激活虚拟环境

```bash
# Windows
.venv-home\Scripts\activate

# Linux/Mac
source .venv-home/bin/activate
```

### 2. 安装依赖

```bash
pip install -r requirements.txt
```

### 3. 验证环境

```bash
python verify_setup.py
```

## 项目结构

```
1688-analyzer/
├── src/
│   ├── config/          # 配置管理
│   ├── database/        # 数据库操作
│   ├── downloader/      # 文件下载
│   ├── parser/          # Excel 解析
│   └── utils/           # 工具函数
├── data/
│   ├── downloads/       # 下载的文件
│   └── database_1688.db      # SQLite 数据库
└── tests/               # 测试
```

## 技术栈

- pandas - 数据处理
- openpyxl/xlrd - Excel 支持
- requests/aiohttp - HTTP 请求
- SQLite - 数据存储
