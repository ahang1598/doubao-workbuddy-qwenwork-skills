# 基础设施脚本

> 版本：v2.2.0  
> 更新日期：2026-03-18  
> 功能范围：事务管理、文件操作、重复检测、OCR 集成

---

## 脚本列表

| 脚本名称 | 功能 | 优先级 | 状态 |
|----------|------|--------|------|
| `transaction_manager.py` | 事务管理（preflight/stage/commit/rollback） | 🔴 高 | Stub |
| `file_operations.py` | 文件操作封装（copy/move/rename/delete） | 🔴 高 | 已实现（自测通过） |
| `duplicate_detector.py` | 重复检测（SHA-256 哈希 + 相似度计算） | 🟡 中 | 已实现（自测通过） |
| `ocr_engine.py` | OCR 引擎集成（图片/PDF 文本提取） | 🔴 高 | Stub |
| `text_extractor.py` | 文本提取（docx/txt/xlsx 等格式） | 🔴 高 | Stub |
| `path_validator.py` | 路径校验（合法性、权限、符号链接检测） | 🟡 中 | Stub |

---

## 脚本接口规范

### 1. transaction_manager.py

**功能**：事务管理器，保证文件系统操作的原子性

**核心接口**：
```python
class TransactionManager:
    def __init__(self, staging_dir, backup_dir):
        """初始化事务管理器"""
        pass
    
    def create_transaction(self):
        """创建新事务，返回事务 ID"""
        return "tx_20260318_001"
    
    def preflight(self, transaction_id, plan):
        """预检查：验证目标路径、权限、依赖"""
        return {"status": "pass", "errors": []}
    
    def stage(self, transaction_id, operations):
        """暂存：写入 staging 目录"""
        return {"status": "success", "staged_files": []}
    
    def commit(self, transaction_id):
        """提交：将 staging 文件移动到正式目录"""
        return {"status": "success", "committed_files": []}
    
    def rollback(self, transaction_id):
        """回滚：删除暂存文件，恢复备份"""
        return {"status": "success", "rolled_back_files": []}
```

**事务状态机**：
```
initialized → preflight_checked → staged → committed
                ↓                   ↓
              failed              rolled_back
```

**详细规范**：参见 `meta/impl-candidates.md` → 候选项 6.1

---

### 2. file_operations.py

**功能**：封装文件系统操作，提供统一接口

**返回结构**（所有操作一致）：`{"success", "result_path", "bytes_copied", "error"}`；失败不抛异常，`error` 形如 `"异常类名: 信息"`。`delete` 只删单个文件或空目录，非空目录一律拒绝，不递归删除。

**核心接口**：
```python
class FileOperations:
    def copy(self, source, target, overwrite=False):
        """复制文件；target 为已存在目录时复制到该目录下"""
        return {"success": True, "result_path": target, "bytes_copied": 123456, "error": None}
    
    def move(self, source, target, overwrite=False):
        """移动文件；target 为已存在目录时移动到该目录下"""
        return {"success": True, "result_path": target, "bytes_copied": 123456, "error": None}
    
    def rename(self, source, new_name):
        """重命名文件（new_name 为不含路径的文件名，不改变所在目录）"""
        return {"success": True, "result_path": new_name, "bytes_copied": 0, "error": None}
    
    def delete(self, target):
        """删除单个文件或空目录"""
        return {"success": True, "result_path": "", "bytes_copied": 0, "error": None}
    
    def mkdir(self, path, parents=True):
        """创建目录（已存在视为成功）"""
        return {"success": True, "result_path": path, "bytes_copied": 0, "error": None}
    
    def exists(self, path):
        """检查文件/目录是否存在"""
        return True
    
    def is_readable(self, path):
        """检查是否可读"""
        return True
    
    def is_writable(self, path):
        """检查是否可写"""
        return True
    
    def get_hash(self, path, algorithm="sha256"):
        """计算文件哈希"""
        return "abc123..."
    
    def get_size(self, path):
        """获取文件大小"""
        return 123456
```

**异常处理**：以下异常均被捕获并以 `success=False` + `error`（`"异常类名: 信息"`）返回，不向上抛出：
- `FileNotFoundError`：文件不存在
- `PermissionError`：权限不足
- `FileExistsError`：文件已存在（overwrite=False）
- `OSError`：其他操作系统错误（含对非空目录的删除）

**详细规范**：参见 `meta/impl-candidates.md` → 候选项 6.2

---

### 3. duplicate_detector.py

**功能**：检测重复文件和相似文件

**核心接口**：
```python
class DuplicateDetector:
    def detect_exact_duplicates(self, files):
        """检测完全重复的文件（SHA-256 哈希比对）；缺 sha256 且 path 可读时按内容现算"""
        return [
            {
                "file1": "转账记录.jpg",
                "file2": "证据03-原告-转账记录.jpg",
                "similarity": 1.0,
                "sha256": "..."
            }
        ]
    
    def detect_similar_files(self, files, threshold=0.8):
        """检测相似文件（文件名 + 文件大小），结果为疑似重复候选清单"""
        return [
            {
                "file1": "起诉状-v2.pdf",
                "file2": "起诉状.pdf",
                "similarity": 0.812,
                "exact": False,
                "basis": "filename+size"
            }
        ]
    
    def calculate_hash(self, file_path):
        """计算文件 SHA-256 哈希"""
        return "..."
    
    def calculate_similarity(self, file1, file2):
        """计算两个文件的相似度（file1/file2 为含 path、sha256、size 的字典）"""
        return 0.812
```

**相似度计算规则**：
- 完全相同：哈希值相同 → 相似度 1.0
- 扩展名不同：0.0（不同格式的同名文件不列为候选）
- 其余：文件名相似度（1 − Levenshtein 距离 / 较长文件名长度）× 0.6 + 文件大小相似度 × 0.4；任一方缺 `size` 时只用文件名相似度
- 上例：文件名 0.70 × 0.6 + 大小 0.98 × 0.4 = 0.812（`threshold=0.7` 时才会返回）
- 不做 OCR 文本相似度；结果只是候选，是否重复由律师或整理方案确认，本模块不删除文件

**详细规范**：参见 `meta/impl-candidates.md` → 候选项 2.2

---

### 4. ocr_engine.py

**功能**：OCR 引擎集成，支持图片和扫描 PDF 文本提取

**核心接口**：
```python
class OCREngine:
    def __init__(self, engine="tesseract", lang="chi_sim"):
        """初始化 OCR 引擎"""
        pass
    
    def extract_text(self, image_path):
        """从图片提取文本"""
        return {
            "text": "提取的文本内容",
            "confidence": 0.92,
            "blocks": [
                {
                    "text": "文本块1",
                    "bbox": [x1, y1, x2, y2],
                    "confidence": 0.95
                }
            ]
        }
    
    def extract_from_pdf(self, pdf_path):
        """从 PDF 提取文本（逐页）"""
        return {
            "pages": [
                {
                    "page_num": 1,
                    "text": "第1页文本",
                    "confidence": 0.90
                }
            ],
            "total_pages": 10,
            "overall_confidence": 0.91
        }
    
    def is_ocr_needed(self, pdf_path):
        """判断 PDF 是否需要 OCR（是否为扫描版）"""
        return True
```

**支持的语言**：
- `chi_sim`：简体中文
- `chi_tra`：繁体中文
- `eng`：英文
- `jpn`：日文

**OCR 引擎选项**：
- Tesseract（本地）
- 百度 OCR（云端）
- 腾讯 OCR（云端）

---

### 5. text_extractor.py

**功能**：从各种文件格式提取文本

**核心接口**：
```python
class TextExtractor:
    def extract_from_docx(self, docx_path):
        """从 Word 文档提取文本"""
        return {
            "text": "文档内容",
            "paragraphs": ["段落1", "段落2"],
            "tables": [
                {"rows": 3, "cols": 2, "data": [[...], [...]]}
            ]
        }
    
    def extract_from_xlsx(self, xlsx_path):
        """从 Excel 提取文本"""
        return {
            "sheets": [
                {
                    "name": "Sheet1",
                    "rows": 100,
                    "cols": 10,
                    "data": [[...], [...]]
                }
            ]
        }
    
    def extract_from_txt(self, txt_path):
        """从纯文本文件提取"""
        return {
            "text": "文本内容",
            "encoding": "utf-8"
        }
    
    def extract_from_pdf(self, pdf_path):
        """从 PDF 提取文本（电子版）"""
        return {
            "text": "PDF 内容",
            "is_ocr_needed": False
        }
    
    def auto_extract(self, file_path):
        """自动识别文件类型并提取文本"""
        return {
            "text": "提取的文本",
            "method": "docx_extraction"
        }
```

**支持的文件格式**：
- Word：`.docx`, `.doc`
- Excel：`.xlsx`, `.xls`
- PDF：`.pdf`
- 文本：`.txt`, `.md`

---

### 6. path_validator.py

**功能**：路径合法性校验、权限检查、安全检测

**核心接口**：
```python
class PathValidator:
    def validate_path(self, path):
        """验证路径合法性"""
        return {
            "valid": True,
            "errors": [],
            "warnings": []
        }
    
    def check_permission(self, path, mode="read"):
        """检查路径权限（read/write/execute）"""
        return {
            "has_permission": True,
            "mode": "read"
        }
    
    def detect_symlink(self, path):
        """检测是否为符号链接"""
        return {
            "is_symlink": False,
            "target": None
        }
    
    def detect_path_traversal(self, path):
        """检测路径穿越攻击"""
        return {
            "is_safe": True,
            "risk": None
        }
    
    def normalize_path(self, path):
        """规范化路径（处理 ../、./、符号链接等）"""
        return "/workspace/cases/normalized_path"
    
    def check_disk_space(self, path, required_size):
        """检查磁盘空间是否足够"""
        return {
            "available": 1024000000,
            "required": required_size,
            "sufficient": True
        }
```

**安全检查规则**：
- 路径穿越：禁止 `../`、`..\\`
- 符号链接：检测并警告
- 特殊字符：禁止 `\0`、`<`、`>`、`|`、`:`、`"`、`?`、`*`
- 路径长度：Windows ≤ 260 字符，Linux/macOS ≤ 4096 字符

---

## 依赖关系

### 外部依赖

| 依赖项 | 说明 |
|--------|------|
| Python 标准库 | `os`, `shutil`, `hashlib`, `pathlib`, `json` |
| Tesseract OCR | 本地 OCR 引擎（可选） |
| python-docx | Word 文档解析 |
| openpyxl | Excel 文档解析 |
| PyPDF2 | PDF 文本提取 |
| Pillow | 图片处理 |

### 内部依赖

```
processors/case_resolver.py
    → infra/path_validator.py

processors/directory_scanner.py
    → infra/duplicate_detector.py

processors/material_understander.py
    → infra/ocr_engine.py
    → infra/text_extractor.py

processors/organize_executor.py
    → infra/transaction_manager.py
    → infra/file_operations.py
```

---

## 配置参数

| 参数 | 默认值 | 说明 |
|------|--------|------|
| `staging_dir` | `.staging/civil-case-file-organization` | 暂存目录 |
| `backup_dir` | `.backup/civil-case-file-organization` | 备份目录 |
| `ocr_engine` | `tesseract` | OCR 引擎选择 |
| `ocr_lang` | `chi_sim` | OCR 语言 |
| `duplicate_threshold` | `0.8` | 重复检测阈值 |
| `max_path_length` | `260` | 最大路径长度（Windows） |

---

## 测试建议

### 单元测试

- 测试事务管理器的完整生命周期
- 测试文件操作的各种场景（成功、失败、异常）
- 测试重复检测的准确率
- 测试 OCR 提取的置信度

### 集成测试

- 测试事务回滚场景
- 测试跨平台路径处理
- 测试大文件处理性能

---

## 版本历史

| 版本 | 日期 | 变更说明 |
|------|------|----------|
| v2.2.0 | 2026-03-18 | 重构基础设施脚本列表，补充事务管理、OCR 集成等 |
| v1.0 | 2025-12-01 | 初始版本 |
