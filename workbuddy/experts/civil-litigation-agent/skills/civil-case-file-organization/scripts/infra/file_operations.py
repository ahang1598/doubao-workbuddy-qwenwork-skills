#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
文件操作封装器（file_operations）

版本：v2.2.1
更新日期：2026-12-10
所属模块：infra

功能：
- 封装 shutil/os 文件操作
- 异常处理与重试
- 权限检查
- 进度跟踪

支持操作：copy/move/rename/delete/mkdir

约定：
- 所有操作返回统一结构 {"success", "result_path", "bytes_copied", "error"}，
  失败不抛异常，error 形如 "异常类名: 信息"。
- delete 只删单个文件或空目录，不递归删除；非空目录一律拒绝。
"""

from typing import Dict, Optional, Any
import os
import shutil
import hashlib


class FileOperations:
    """文件操作封装器"""

    def __init__(self):
        """初始化文件操作封装器"""
        self.last_error: Optional[str] = None

    def _ok(self, result_path: str, bytes_copied: int = 0) -> Dict[str, Any]:
        self.last_error = None
        return {
            "success": True,
            "result_path": result_path,
            "bytes_copied": bytes_copied,
            "error": None
        }

    def _fail(self, exc: BaseException, result_path: str = "") -> Dict[str, Any]:
        error = f"{type(exc).__name__}: {exc}"
        self.last_error = error
        return {
            "success": False,
            "result_path": result_path,
            "bytes_copied": 0,
            "error": error
        }

    def _resolve_target(self, source: str, target: str) -> str:
        """target 为已存在目录时，落为该目录下的同名文件"""
        if os.path.isdir(target):
            return os.path.join(target, os.path.basename(source))
        return target

    @staticmethod
    def _ensure_parent(path: str) -> None:
        parent = os.path.dirname(path)
        if parent:
            os.makedirs(parent, exist_ok=True)

    def copy(self, source: str, target: str,
             overwrite: bool = False) -> Dict[str, Any]:
        """
        复制文件

        Args:
            source: 源文件路径
            target: 目标文件路径（为已存在目录时复制到该目录下）
            overwrite: 是否覆盖已存在文件

        Returns:
            操作结果，包含 success、result_path、bytes_copied、error
        """
        result_path = target
        try:
            if not os.path.isfile(source):
                raise FileNotFoundError(f"源文件不存在: {source}")
            result_path = self._resolve_target(source, target)
            if os.path.exists(result_path) and not overwrite:
                raise FileExistsError(f"目标已存在（overwrite=False）: {result_path}")
            self._ensure_parent(result_path)
            shutil.copy2(source, result_path)
            return self._ok(result_path, self.get_size(result_path))
        except Exception as exc:
            return self._fail(exc, result_path)

    def move(self, source: str, target: str,
             overwrite: bool = False) -> Dict[str, Any]:
        """
        移动文件

        Args:
            source: 源文件路径
            target: 目标文件路径（为已存在目录时移动到该目录下）
            overwrite: 是否覆盖已存在文件

        Returns:
            操作结果
        """
        result_path = target
        try:
            if not os.path.exists(source):
                raise FileNotFoundError(f"源路径不存在: {source}")
            result_path = self._resolve_target(source, target)
            if os.path.exists(result_path) and not overwrite:
                raise FileExistsError(f"目标已存在（overwrite=False）: {result_path}")
            self._ensure_parent(result_path)
            size = self.get_size(source) if os.path.isfile(source) else 0
            shutil.move(source, result_path)
            return self._ok(result_path, size)
        except Exception as exc:
            return self._fail(exc, result_path)

    def rename(self, source: str, new_name: str) -> Dict[str, Any]:
        """
        重命名文件（不改变所在目录）

        Args:
            source: 源文件路径
            new_name: 新文件名（不含路径）

        Returns:
            操作结果，result_path 为重命名后的完整路径
        """
        result_path = new_name
        try:
            if not os.path.exists(source):
                raise FileNotFoundError(f"源路径不存在: {source}")
            if not new_name or os.path.basename(new_name) != new_name or new_name in (".", ".."):
                raise ValueError(f"new_name 必须是不含路径分隔符的文件名: {new_name!r}")
            result_path = os.path.join(os.path.dirname(source), new_name)
            if os.path.exists(result_path):
                raise FileExistsError(f"目标已存在: {result_path}")
            os.rename(source, result_path)
            return self._ok(result_path)
        except Exception as exc:
            return self._fail(exc, result_path)

    def delete(self, target: str) -> Dict[str, Any]:
        """
        删除单个文件或空目录（不递归）

        Args:
            target: 目标路径

        Returns:
            操作结果；非空目录拒绝删除并返回 success=False
        """
        result_path = target
        try:
            if not os.path.exists(target):
                raise FileNotFoundError(f"目标不存在: {target}")
            if os.path.isdir(target):
                if os.listdir(target):
                    raise OSError(f"目录非空，拒绝删除: {target}")
                os.rmdir(target)
            else:
                os.remove(target)
            result_path = ""
            return self._ok("")
        except Exception as exc:
            return self._fail(exc, result_path)

    def mkdir(self, path: str, parents: bool = True) -> Dict[str, Any]:
        """
        创建目录

        Args:
            path: 目录路径
            parents: 是否创建父目录

        Returns:
            操作结果；目录已存在视为成功
        """
        try:
            if parents:
                os.makedirs(path, exist_ok=True)
            elif not os.path.isdir(path):
                os.mkdir(path)
            return self._ok(path)
        except Exception as exc:
            return self._fail(exc, path)

    def exists(self, path: str) -> bool:
        """
        检查文件/目录是否存在

        Args:
            path: 路径

        Returns:
            是否存在
        """
        return os.path.exists(path)

    def is_readable(self, path: str) -> bool:
        """
        检查是否可读

        Args:
            path: 路径

        Returns:
            是否可读
        """
        return os.access(path, os.R_OK)

    def is_writable(self, path: str) -> bool:
        """
        检查是否可写

        Args:
            path: 路径

        Returns:
            是否可写
        """
        return os.access(path, os.W_OK)

    def get_hash(self, path: str, algorithm: str = "sha256") -> str:
        """
        计算文件哈希

        Args:
            path: 文件路径
            algorithm: 哈希算法（sha256/md5）

        Returns:
            哈希值（十六进制）

        Raises:
            FileNotFoundError: 文件不存在或是目录
            ValueError: 不支持的算法
            OSError: 读取失败
        """
        algorithm = algorithm.lower().replace("-", "")
        if algorithm not in ("sha256", "md5"):
            raise ValueError(f"不支持的哈希算法: {algorithm}（仅支持 sha256/md5）")
        if not os.path.isfile(path):
            raise FileNotFoundError(f"文件不存在: {path}")
        hasher = hashlib.new(algorithm)
        with open(path, "rb") as f:
            for byte_block in iter(lambda: f.read(4096), b""):
                hasher.update(byte_block)
        return hasher.hexdigest()

    def get_size(self, path: str) -> int:
        """
        获取文件大小

        Args:
            path: 文件路径

        Returns:
            文件大小（字节）
        """
        return os.path.getsize(path)


def main():
    """自测：python file_operations.py（全部在临时目录内完成）"""
    import tempfile

    ops = FileOperations()
    with tempfile.TemporaryDirectory() as tmp:
        src = os.path.join(tmp, "uploads", "test.txt")
        dst_dir = os.path.join(tmp, "cases")

        assert ops.mkdir(src.rsplit(os.sep, 1)[0])["success"]
        with open(src, "wb") as f:
            f.write("案件材料".encode("utf-8"))

        assert ops.mkdir(dst_dir)["success"]

        # 复制：目标为已存在目录时落到该目录下
        result = ops.copy(source=src, target=dst_dir)
        assert result["success"] and result["result_path"] == os.path.join(dst_dir, "test.txt")
        assert result["bytes_copied"] == 12, result
        print(result)

        # 复制：目标为文件路径（其父目录不存在时自动创建）
        as_file = ops.copy(src, os.path.join(tmp, "new-dir", "副本.txt"))
        assert as_file["success"] and as_file["bytes_copied"] == 12, as_file

        # 不覆盖
        again = ops.copy(src, dst_dir, overwrite=False)
        assert not again["success"] and again["error"].startswith("FileExistsError"), again
        # 覆盖
        assert ops.copy(src, dst_dir, overwrite=True)["success"]
        # 源不存在
        missing = ops.copy(os.path.join(tmp, "none.txt"), dst_dir)
        assert not missing["success"] and missing["error"].startswith("FileNotFoundError"), missing

        # 重命名
        renamed = ops.rename(os.path.join(dst_dir, "test.txt"), "起诉状.txt")
        assert renamed["success"] and renamed["result_path"] == os.path.join(dst_dir, "起诉状.txt")
        assert not ops.exists(os.path.join(dst_dir, "test.txt"))
        bad = ops.rename(renamed["result_path"], os.path.join("..", "x.txt"))
        assert not bad["success"] and bad["error"].startswith("ValueError"), bad

        # 移动：目标为已存在目录时落到该目录下
        sub = os.path.join(tmp, "sub")
        assert ops.mkdir(sub)["success"]
        moved = ops.move(renamed["result_path"], sub)
        assert moved["success"] and moved["result_path"] == os.path.join(sub, "起诉状.txt")
        assert not ops.exists(renamed["result_path"])

        # 哈希
        h1 = ops.get_hash(src)
        assert h1 == ops.get_hash(os.path.join(sub, "起诉状.txt"))
        assert len(h1) == 64 and len(ops.get_hash(src, "md5")) == 32
        try:
            ops.get_hash(src, "sha1")
        except ValueError:
            pass
        else:
            raise AssertionError("不支持的算法应抛出 ValueError")

        # 删除：非空目录拒绝，空目录与文件可删
        assert not ops.delete(sub)["success"] and ops.exists(sub)
        assert ops.delete(os.path.join(sub, "起诉状.txt"))["success"]
        assert ops.delete(sub)["success"] and not ops.exists(sub)
        assert not ops.delete(sub)["success"] and ops.last_error.startswith("FileNotFoundError")

    print("File operations self-test passed")


if __name__ == "__main__":
    main()
