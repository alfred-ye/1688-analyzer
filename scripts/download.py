"""1688 数据批量下载脚本

使用方式:
    python scripts/download.py

输入参数:
    - 起始页码 (默认 1)
    - 总页数
"""

import sys
from pathlib import Path

# 添加项目根目录到路径
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.downloader import download_1688, DEFAULT_1688_URL_TEMPLATE


# 当前有效的 Cookie
COOKIE = (
    "ali_apache_track=c_mid=b2b-1605820540|c_lid=chinaaiwei|c_ms=2|c_mt=3; "
    "taklid=064cbccdda2a4de1b489090a770bca92; "
    "lid=chinaaiwei; "
    "inquiry_preference=webIM; "
    "__mwb_logon_id__=chinaaiwei; "
    "mwb=tm; "
    "alicnweb=touch_tb_at%3D1766245190275%7Clastlogonid%3Dchinaaiwei; "
    "cna=nZHVH+5fK08CAXPflf5UjRtC; "
    "__utma=62251820.1016004559.1761139689.1765372848.1768626290.5; "
    "__utmz=62251820.1768626290.5.4.utmcsr=picman.1688.com|utmccn=(referral)|utmcmd=referral|utmcct=/; "
    "615123257_lego_inform_timestamp=1772802870550; "
    "__cn_logon__=true; "
    "__cn_logon_id__=chinaaiwei; "
    "cookie1=BYK83hGzQcIocHbzgOsrwcDYSJgvctwNnqyy%2B9wWLN4%3D; "
    "cookie2=2f5045c6fb9e521558ad677121be5654; "
    "cookie17=Uoe0aDTQDVeCbA%3D%3D; "
    "sgcookie=E100HGKTO6lqWeA6idUIhQE%2BkU2qvvRSXD2%2BpcpjRRLn%2FBOv%2FTPGerI3773gH%2FKULHXBV3JSmTZOqG08vRzWVOqFlxWHbU0zywE4iVT8DN0wW4301w4Y3XZqDprGP21dPVDg; "
    "t=bb1870a0a355ce4fa18a5cf091e3180e; "
    "_tb_token_=ee8b3bee8bb6e; "
    "sg=i0b; "
    "csg=c7c16152; "
    "unb=1605820540; "
    "uc4=nk4=0%40AhyIhJrj3ip9QBGdJLIdgWtfak8A&id4=0%40UO%2Bym8wOiYPlqpBRVXZY%2FOZ6qSAt; "
    "_nk_=chinaaiwei; "
    "ali_apache_tracktmp=c_w_signed=Y; "
    "xlly_s=1; "
    "ctk=15a61ad2663df123a0a7c76c875509f0; "
    "_m_h5_c=7922d358e8b96f4d90c7f375802f72f8_1773675347455%3B331e91476510f387fed7176a0dc6e96b; "
    "_csrf_token=1773752833764; "
    "sycm_1688_version=new; "
    "c_csrf=e8f05978-06fd-4b3a-b32b-1cc3dad14af7; "
    "isg=BKameD8R84iLaaZj6et0MKxf9xwoh-pBo81XopB0c0hVE18t-xKnUGagaw-fu-JZ; "
    "tfstk=gdFovncVV8k7GB-VsHl5hEzl4iBvTbGI4kdKvXnF3moXwUI7y-cqS4-ELgG8toqYR0z-vaN3myrr2DIFP2l32orndaiKYDqL88QA61U7PXGExGCO6wOs2_rnzDoy0wusrD7xUrynkplFXGCvHEk52XzJu7HI0roj-QurLko2uV0ZT2lETZmq-V9e4klFoZ0n8DoeUDJq02gnTDrE4Z4qc2lEzklForoj8jiHUcFUQSSMjmVsDjQl_4kobzoDsrNxzUyC1VREc7uSEWSi0Buui4DobzParDiIuSFmBxLdxjz_Huums6AqZA2zqqzfxCmzBPatYYTkgrq3ijPzIeRUobmxC4DyqimaNrPsgxCNSrPb2zN0Je5Ekln4P7lh_NGoa0lmlWIXaD24L7HSO3SoTr0F4I92QtF6Oq7Lgp9IUqgmXMIN23W_yMgNoZvTRYuj5cQcop9IUqgmXZbDBWMrlViO"
)


def print_progress(page: int, total: int, path: Path, error: str = None):
    """打印下载进度"""
    if error:
        print(f"  [{page}/{total}] [失败] {error}")
    else:
        file_size = path.stat().st_size
        print(f"  [{page}/{total}] [成功] {path.name} ({file_size:,} 字节)")


def main():
    print("=" * 70)
    print("1688 数据批量下载工具")
    print("=" * 70)

    if not COOKIE:
        print("[错误] 请先配置 Cookie!")
        return 1

    print("\n[配置信息]")
    print(f"  URL: {DEFAULT_1688_URL_TEMPLATE[:60]}...")
    print(f"  Cookie: {COOKIE[:50]}...")

    # 获取下载参数
    print("\n[下载参数]")
    try:
        start_input = input("起始页码 (默认 1): ").strip()
        start_page = int(start_input) if start_input else 1

        total_input = input("总页数: ").strip()
        if not total_input:
            print("[错误] 必须输入总页数!")
            return 1
        total_pages = int(total_input)

        if total_pages <= 0:
            print("[错误] 总页数必须大于 0!")
            return 1

    except ValueError:
        print("[错误] 输入必须是数字!")
        return 1
    except EOFError:
        print("[错误] 非交互模式无法运行!")
        return 1

    # 开始批量下载
    print("\n" + "=" * 70)
    print(f"开始下载: 第 {start_page}-{start_page + total_pages - 1} 页 (共 {total_pages} 页)")
    print("=" * 70 + "\n")

    results, failed = download_1688(
        cookie=COOKIE,
        total_pages=total_pages,
        start_page=start_page,
        progress_callback=print_progress
    )

    # 输出结果统计
    print("\n" + "=" * 70)
    print("下载完成!")
    print(f"  成功: {len(results)}/{total_pages} 页")
    if failed:
        print(f"  失败: {len(failed)} 页")
        for page, error in failed:
            print(f"    - 第 {page} 页: {error}")
    print(f"  保存位置: data/downloads/")
    print("=" * 70)

    return 0


if __name__ == "__main__":
    sys.exit(main())
