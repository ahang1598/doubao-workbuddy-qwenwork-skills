#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
重复检测器（duplicate_detector）

版本：v2.2.1
更新日期：2026-12-10
所属模块：infra

功能：
- SHA-256 哈希比对（完全重复）
- 文件名相似度计算（部分重复）
- 文件大小 + 修改时间比对
- 返回重复检测结果

注意：相似文件检测结果只是"疑似重复"的候选清单，是否重复、保留哪一份
由律师或整理方案确认，本模块不做删除。
"""

from typing import Dict, List, Optional, Any
import os
import hashlib
import json


class DuplicateDetector:
    """重复检测器"""

    # 相似度合成权重：文件名为主，文件大小为辅
    NAME_WEIGHT = 0.6
    SIZE_WEIGHT = 0.4

    def __init__(self):
        """初始化重复检测器"""
        pass

    def detect_exact_duplicates(self, files: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        检测完全重复的文件（SHA-256 哈希比对）

        Args:
            files: 文件列表，每个文件包含 path、sha256 字段；
                缺少 sha256 且 path 可读时按文件内容现算

        Returns:
            重复文件对列表，每项包含 file1、file2、similarity、sha256；
            无法确定哈希的文件（无 sha256 且读不到文件）不参与比对
        """
        groups: Dict[str, List[str]] = {}
        for item in files:
            path = item.get("path")
            file_hash = item.get("sha256")
            if not file_hash and path and os.path.isfile(path):
                file_hash = self.calculate_hash(path)
            if not file_hash or not path:
                continue
            groups.setdefault(file_hash, []).append(path)

        result = []
        for file_hash, paths in groups.items():
            if len(paths) < 2:
                continue
            for i in range(len(paths)):
                for j in range(i + 1, len(paths)):
                    result.append({
                        "file1": paths[i],
                        "file2": paths[j],
                        "similarity": 1.0,
                        "sha256": file_hash
                    })
        return result

    def detect_similar_files(self, files: List[Dict[str, Any]],
                             threshold: float = 0.8) -> List[Dict[str, Any]]:
        """
        检测相似文件（文件名 + 内容相似度）

        Args:
            files: 文件列表，每项可包含 path、sha256、size 字段
            threshold: 相似度阈值（0.0-1.0）

        Returns:
            相似文件对列表，每项包含 file1、file2、similarity、exact、basis
        """
        result = []
        for i in range(len(files)):
            for j in range(i + 1, len(files)):
                similarity = self.calculate_similarity(files[i], files[j])
                if similarity >= threshold:
                    exact = bool(
                        files[i].get("sha256")
                        and files[i].get("sha256") == files[j].get("sha256")
                    )
                    result.append({
                        "file1": files[i].get("path"),
                        "file2": files[j].get("path"),
                        "similarity": round(similarity, 4),
                        "exact": exact,
                        "basis": "sha256" if exact else "filename+size"
                    })
        result.sort(key=lambda r: r["similarity"], reverse=True)
        return result

    def calculate_hash(self, file_path: str) -> str:
        """
        计算文件 SHA-256 哈希

        Args:
            file_path: 文件路径

        Returns:
            SHA-256 哈希值

        Raises:
            FileNotFoundError: 文件不存在
            OSError: 读取失败
        """
        sha256_hash = hashlib.sha256()
        with open(file_path, "rb") as f:
            for byte_block in iter(lambda: f.read(4096), b""):
                sha256_hash.update(byte_block)
        return sha256_hash.hexdigest()

    def calculate_similarity(self, file1: Dict[str, Any],
                             file2: Dict[str, Any]) -> float:
        """
        计算两个文件的相似度

        规则：
        - 哈希值相同：1.0
        - 扩展名不同：0.0（不同格式的同名文件不算重复候选）
        - 其余：文件名相似度 × 0.6 + 文件大小相似度 × 0.4；
          任一方缺 size 时只用文件名相似度

        Args:
            file1: 文件1信息（path、sha256、size）
            file2: 文件2信息

        Returns:
            相似度（0.0-1.0）
        """
        hash1, hash2 = file1.get("sha256"), file2.get("sha256")
        if hash1 and hash1 == hash2:
            return 1.0

        path1 = file1.get("path") or ""
        path2 = file2.get("path") or ""
        name1 = os.path.basename(path1)
        name2 = os.path.basename(path2)
        if not name1 or not name2:
            return 0.0
        if os.path.splitext(name1)[1].lower() != os.path.splitext(name2)[1].lower():
            return 0.0

        name_similarity = self._ratio(name1, name2)

        size1, size2 = file1.get("size"), file2.get("size")
        if size1 is None or size2 is None:
            return name_similarity

        size1, size2 = int(size1), int(size2)
        if size1 == size2:
            size_similarity = 1.0
        else:
            size_similarity = 1.0 - abs(size1 - size2) / max(size1, size2)

        return self.NAME_WEIGHT * name_similarity + self.SIZE_WEIGHT * size_similarity

    def levenshtein_distance(self, s1: str, s2: str) -> int:
        """
        计算 Levenshtein 距离（编辑距离）

        Args:
            s1: 字符串1
            s2: 字符串2

        Returns:
            编辑距离
        """
        if s1 == s2:
            return 0
        if not s1:
            return len(s2)
        if not s2:
            return len(s1)

        previous = list(range(len(s2) + 1))
        for i, ch1 in enumerate(s1, start=1):
            current = [i]
            for j, ch2 in enumerate(s2, start=1):
                cost = 0 if ch1 == ch2 else 1
                current.append(min(
                    previous[j] + 1,        # 删除
                    current[j - 1] + 1,     # 插入
                    previous[j - 1] + cost  # 替换
                ))
            previous = current
        return previous[-1]

    def _ratio(self, s1: str, s2: str) -> float:
        """由编辑距离换算的相似度（0.0-1.0）"""
        longest = max(len(s1), len(s2))
        if longest == 0:
            return 1.0
        return 1.0 - self.levenshtein_distance(s1, s2) / longest


def main():
    """自测：python duplicate_detector.py"""
    detector = DuplicateDetector()

    # 编辑距离
    assert detector.levenshtein_distance("", "") == 0
    assert detector.levenshtein_distance("abc", "abc") == 0
    assert detector.levenshtein_distance("", "abc") == 3
    assert detector.levenshtein_distance("kitten", "sitting") == 3

    # 完全重复：按给定 sha256 分组
    test_files = [
        {"path": "/workspace/file1.jpg", "sha256": "abc123"},
        {"path": "/workspace/file2.jpg", "sha256": "abc123"},
        {"path": "/workspace/file3.jpg", "sha256": "def456"}
    ]
    exact = detector.detect_exact_duplicates(test_files)
    assert exact == [{
        "file1": "/workspace/file1.jpg",
        "file2": "/workspace/file2.jpg",
        "similarity": 1.0,
        "sha256": "abc123"
    }], exact
    print(json.dumps(exact, ensure_ascii=False, indent=2))

    # 相似文件：同名不同版本
    similar_input = [
        {"path": "/workspace/起诉状-v2.pdf", "size": 100000},
        {"path": "/workspace/起诉状.pdf", "size": 98000},
        {"path": "/workspace/答辩状.pdf", "size": 98000},
        {"path": "/workspace/起诉状.docx", "size": 100000}
    ]
    similar = detector.detect_similar_files(similar_input, threshold=0.7)
    pairs = {(r["file1"], r["file2"]): r["similarity"] for r in similar}
    key = ("/workspace/起诉状-v2.pdf", "/workspace/起诉状.pdf")
    assert key in pairs, similar
    # 文件名 1-3/10=0.70 × 0.6 + 大小 0.98 × 0.4 = 0.812
    assert abs(pairs[key] - 0.812) < 1e-3, pairs[key]
    # 扩展名不同不算候选
    assert all("起诉状.docx" not in (r["file1"], r["file2"]) for r in similar), similar
    print(json.dumps(similar, ensure_ascii=False, indent=2))

    # 哈希现算：临时目录内两份内容相同的文件
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        p1, p2, p3 = (os.path.join(tmp, n) for n in ("a.txt", "b.txt", "c.txt"))
        with open(p1, "wb") as f:
            f.write("转账记录".encode("utf-8"))
        with open(p2, "wb") as f:
            f.write("转账记录".encode("utf-8"))
        with open(p3, "wb") as f:
            f.write("其他".encode("utf-8"))
        h1 = detector.calculate_hash(p1)
        assert h1 == detector.calculate_hash(p2) != detector.calculate_hash(p3)
        found = detector.detect_exact_duplicates([{"path": p1}, {"path": p2}, {"path": p3}])
        assert len(found) == 1 and found[0]["sha256"] == h1, found

    print("Duplicate detector self-test passed")


if __name__ == "__main__":
    main()
