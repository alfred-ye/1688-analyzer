# -*- coding: utf-8 -*-
"""
人造订单文件整理工具

功能：
1. 检查文件名格式（期望 yyyymmdd.xlsx）
2. 根据修改日期重命名不符合格式的文件
3. 处理同修改时间的重复文件
"""

import os
import re
import hashlib
from pathlib import Path
from datetime import datetime
from typing import List, Dict, Tuple, Optional


# ==================== 配置 ====================

MANMADE_DIR = Path("data/downloads/orders-manmade")
JSON_DIR = MANMADE_DIR / "json"


# ==================== 文件整理工具 ====================

class FileOrganizer:
    """文件整理工具"""

    def __init__(self, directory: Path = MANMADE_DIR):
        self.directory = directory
        self.dry_run = False  # 默认执行实际操作

    def set_dry_run(self, dry_run: bool = True):
        """设置是否为试运行模式"""
        self.dry_run = dry_run
        return self

    def _delete_file_with_json(self, file_path: Path) -> bool:
        """
        删除文件及其对应的 JSON 文件

        Returns:
            是否成功删除
        """
        import gc
        import time

        # 强制垃圾回收，确保所有文件句柄都被释放
        gc.collect()
        time.sleep(0.1)

        # 尝试删除 xlsx 文件
        for attempt in range(3):
            try:
                file_path.unlink()
                # 删除成功后，同时删除对应的 JSON 文件
                json_path = JSON_DIR / (file_path.stem + ".json")
                if json_path.exists():
                    try:
                        json_path.unlink()
                    except:
                        pass  # JSON 删除失败不影响主流程
                return True
            except (PermissionError, OSError) as e:
                if attempt < 2:
                    time.sleep(0.2)
                    gc.collect()
                else:
                    return False
        return False

    def get_file_hash(self, file_path: Path) -> str:
        """计算文件内容的 MD5 哈希值"""
        hash_md5 = hashlib.md5()
        with open(file_path, "rb") as f:
            for chunk in iter(lambda: f.read(4096), b""):
                hash_md5.update(chunk)
        return hash_md5.hexdigest()

    def get_modification_time(self, file_path: Path) -> datetime:
        """获取文件修改时间"""
        mtime = os.path.getmtime(file_path)
        return datetime.fromtimestamp(mtime)

    def get_modification_minute(self, file_path: Path) -> str:
        """获取文件修改时间（精确到分钟）"""
        mtime = self.get_modification_time(file_path)
        return mtime.strftime("%Y%m%d%H%M")

    def is_valid_filename(self, filename: str) -> bool:
        """检查文件名是否符合 yyyymmdd.xlsx 格式"""
        pattern = r'^\d{8}\.xlsx?$'
        return bool(re.match(pattern, filename, re.IGNORECASE))

    def extract_date_from_filename(self, filename: str) -> Optional[str]:
        """从文件名中提取日期（yyyymmdd 格式）"""
        pattern = r'^(\d{8})\.xlsx?$'
        match = re.match(pattern, filename, re.IGNORECASE)
        if match:
            return match.group(1)
        return None

    def scan_files(self) -> List[Path]:
        """扫描目录中的所有 Excel 文件"""
        if not self.directory.exists():
            return []

        files = list(self.directory.glob('*.xlsx')) + list(self.directory.glob('*.xls'))
        return sorted(files)

    def group_files_by_mod_time(self, files: List[Path]) -> Dict[str, List[Path]]:
        """按修改时间（精确到分钟）分组文件"""
        groups = {}
        for file_path in files:
            mod_minute = self.get_modification_minute(file_path)
            if mod_minute not in groups:
                groups[mod_minute] = []
            groups[mod_minute].append(file_path)
        return groups

    def find_duplicates(self, files: List[Path]) -> List[List[Path]]:
        """查找内容相同的文件"""
        hash_groups = {}
        for file_path in files:
            file_hash = self.get_file_hash(file_path)
            if file_hash not in hash_groups:
                hash_groups[file_hash] = []
            hash_groups[file_hash].append(file_path)

        # 只返回有重复的组
        return [group for group in hash_groups.values() if len(group) > 1]

    def organize(self) -> Dict[str, any]:
        """
        整理文件

        Returns:
            整理报告
        """
        if not self.directory.exists():
            return {
                'status': 'error',
                'message': f'Directory not found: {self.directory}'
            }

        files = self.scan_files()
        if not files:
            return {
                'status': 'success',
                'message': 'No files found',
                'renamed': [],
                'duplicates_removed': 0,
                'conflicts': []
            }

        print(f"Found {len(files)} files")
        print("=" * 60)

        # 按修改时间分组
        groups = self.group_files_by_mod_time(files)

        renamed = []
        duplicates_removed = 0
        conflicts = []

        for mod_minute, group_files in sorted(groups.items()):
            # 提取日期部分（yyyymmdd）
            date_str = mod_minute[:8]

            # 检查是否有重复文件（内容相同）
            duplicates = self.find_duplicates(group_files)

            # 如果找到了重复，等待文件句柄释放
            if duplicates:
                import gc
                import time
                gc.collect()
                time.sleep(0.3)  # 给足够时间让文件系统释放所有文件句柄

            # 如果所有文件都相同，只保留一个
            if duplicates and len(duplicates[0]) == len(group_files):
                # 所有文件内容相同，保留第一个，删除其余
                dup_group = duplicates[0]
                keep_file = dup_group[0]
                remove_files = dup_group[1:]

                print(f"\n[Duplicate files - all identical]")
                print(f"  Date: {date_str}")
                print(f"  Keep: {keep_file.name}")

                for remove_file in remove_files:
                    print(f"  Delete: {remove_file.name}")
                    if not self.dry_run:
                        if self._delete_file_with_json(remove_file):
                            duplicates_removed += 1
                        else:
                            print(f"    [WARNING] Cannot delete {remove_file.name} (file may be in use)")
                    else:
                        duplicates_removed += 1

                # 重命名保留的文件
                new_name = f"{date_str}.xlsx"
                if keep_file.name != new_name:
                    renamed.append({
                        'old': keep_file.name,
                        'new': new_name,
                        'action': 'rename'
                    })
                    print(f"  Rename to: {new_name}")
                    if not self.dry_run:
                        keep_file.rename(keep_file.parent / new_name)

                continue  # 处理下一个时间组

            # 如果有部分重复，先移除重复的文件
            remaining = list(group_files)
            if duplicates:
                for dup_group in duplicates:
                    # 移除重复的文件（保留第一个）
                    for remove_file in dup_group[1:]:
                        if remove_file in remaining:
                            remaining.remove(remove_file)
                            print(f"\n[Deleting duplicate: {remove_file.name}]")
                            if not self.dry_run:
                                if self._delete_file_with_json(remove_file):
                                    duplicates_removed += 1
                                else:
                                    print(f"    [WARNING] Cannot delete {remove_file.name} (file may be in use)")
                            else:
                                duplicates_removed += 1

            # 处理剩余的文件
            if len(remaining) == 1:
                # 只有一个文件，直接重命名
                file_path = remaining[0]
                new_name = f"{date_str}.xlsx"

                if file_path.name != new_name and not self.is_valid_filename(file_path.name):
                    renamed.append({
                        'old': file_path.name,
                        'new': new_name,
                        'action': 'rename'
                    })
                    print(f"\n[Rename]")
                    print(f"  {file_path.name} -> {new_name}")
                    if not self.dry_run:
                        file_path.rename(file_path.parent / new_name)

            elif len(remaining) > 1:
                # 多个不同内容的文件，使用 -1, -2 后缀
                print(f"\n[Conflict: multiple files with same timestamp, different content]")
                print(f"  Date: {date_str}")
                print(f"  Files: {[f.name for f in remaining]}")

                for idx, file_path in enumerate(remaining, start=1):
                    if self.is_valid_filename(file_path.name):
                        # 已经是正确的格式，跳过
                        continue

                    new_name = f"{date_str}-{idx}.xlsx"
                    renamed.append({
                        'old': file_path.name,
                        'new': new_name,
                        'action': 'resolve_conflict'
                    })
                    print(f"  {file_path.name} -> {new_name}")
                    if not self.dry_run:
                        file_path.rename(file_path.parent / new_name)

                conflicts.append({
                    'date': date_str,
                    'count': len(remaining),
                    'files': [f.name for f in remaining]
                })

        return {
            'status': 'success',
            'renamed': renamed,
            'duplicates_removed': duplicates_removed,
            'conflicts': conflicts
        }

    def print_report(self, report: Dict[str, any]):
        """打印整理报告"""
        print("\n" + "=" * 60)
        print("File Organization Report")
        print("=" * 60)

        if report.get('status') == 'error':
            print(f"Error: {report.get('message')}")
            return

        renamed = report.get('renamed', [])
        duplicates = report.get('duplicates_removed', 0)
        conflicts = report.get('conflicts', [])

        print(f"\nRenamed files: {len(renamed)}")
        for item in renamed:
            print(f"  {item['old']} -> {item['new']}")

        print(f"\nDuplicate files deleted: {duplicates}")

        if conflicts:
            print(f"\nConflicts resolved: {len(conflicts)}")
            for conflict in conflicts:
                print(f"  {conflict['date']}: {conflict['count']} files")

        print("\n" + "=" * 60)


# ==================== 主函数 ====================

def organize_manmade_files(dry_run: bool = False) -> Dict[str, any]:
    """
    整理人造订单文件

    Args:
        dry_run: 是否为试运行模式（不实际修改文件）

    Returns:
        整理报告
    """
    organizer = FileOrganizer()
    if dry_run:
        organizer.set_dry_run(True)
        print("DRY RUN MODE - No files will be modified\n")

    report = organizer.organize()
    organizer.print_report(report)

    return report


if __name__ == '__main__':
    import sys
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

    # 试运行模式
    print("=== File Organization (Dry Run) ===\n")
    organize_manmade_files(dry_run=True)

    print("\n")
    response = input("Execute actual renaming? (y/n): ").strip().lower()

    if response == 'y':
        print("\n=== Executing File Organization ===\n")
        organize_manmade_files(dry_run=False)
    else:
        print("\nCancelled.")
