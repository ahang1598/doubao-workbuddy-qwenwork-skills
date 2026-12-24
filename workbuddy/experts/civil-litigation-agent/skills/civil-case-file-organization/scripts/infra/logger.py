"""
操作日志记录器 - logger.py

功能：记录所有操作日志

输入：
- 操作类型
- 操作详情

输出：
- 日志条目

状态：框架待实现
"""

import os
import json
from typing import Dict, Any, List
from datetime import datetime
from pathlib import Path


class OperationLogger:
    """操作日志记录器"""
    
    def __init__(self, case_directory: str):
        """
        初始化日志记录器
        
        Args:
            case_directory: 案件目录路径
        """
        self.case_directory = case_directory
        self.log_file = os.path.join(case_directory, "00-案件管理", "operation-log.json")
        
        # 创建日志目录
        log_dir = os.path.dirname(self.log_file)
        Path(log_dir).mkdir(parents=True, exist_ok=True)
        
        # 初始化日志文件
        if not os.path.exists(self.log_file):
            self._write_log([])
    
    def log(self, operation_type: str, details: Dict[str, Any], transaction_id: str = None) -> Dict:
        """
        记录操作日志
        
        Args:
            operation_type: 操作类型
            details: 操作详情
            transaction_id: 事务 ID
        
        Returns:
            日志条目
        """
        # TODO: 实现日志记录逻辑
        
        log_entry = {
            "timestamp": datetime.now().isoformat(),
            "operation_type": operation_type,
            "transaction_id": transaction_id or f"tx_{datetime.now().strftime('%Y%m%d%H%M%S')}",
            "details": details
        }
        
        # 读取现有日志
        logs = self._read_log()
        
        # 追加新日志
        logs.append(log_entry)
        
        # 写入日志
        self._write_log(logs)
        
        return log_entry
    
    def get_logs(self, operation_type: str = None, transaction_id: str = None) -> List[Dict]:
        """
        获取日志
        
        Args:
            operation_type: 操作类型（可选）
            transaction_id: 事务 ID（可选）
        
        Returns:
            日志列表
        """
        logs = self._read_log()
        
        # 过滤
        if operation_type:
            logs = [log for log in logs if log.get("operation_type") == operation_type]
        
        if transaction_id:
            logs = [log for log in logs if log.get("transaction_id") == transaction_id]
        
        return logs
    
    def _read_log(self) -> List[Dict]:
        """读取日志文件"""
        try:
            with open(self.log_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception as e:
            print(f"读取日志失败: {str(e)}")
            return []
    
    def _write_log(self, logs: List[Dict]) -> bool:
        """写入日志文件"""
        try:
            with open(self.log_file, 'w', encoding='utf-8') as f:
                json.dump(logs, f, ensure_ascii=False, indent=2)
            return True
        except Exception as e:
            print(f"写入日志失败: {str(e)}")
            return False


if __name__ == "__main__":
    # 自测：在临时目录内完成，不触碰真实案件目录
    import tempfile

    with tempfile.TemporaryDirectory() as test_dir:
        logger = OperationLogger(test_dir)

        assert os.path.isfile(logger.log_file), "初始化后应生成 operation-log.json"

        # 记录日志
        log_entry = logger.log(
            operation_type="重命名",
            details={
                "original_name": "起诉状.docx",
                "new_name": "20240110-起诉状-原告-借款合同纠纷.docx"
            },
            transaction_id="tx_20260318_001"
        )
        assert log_entry["operation_type"] == "重命名"
        assert log_entry["transaction_id"] == "tx_20260318_001"
        print(f"日志条目: {log_entry}")

        # 未传 transaction_id 时自动生成
        auto_entry = logger.log(operation_type="移动", details={"from": "a", "to": "b"})
        assert auto_entry["transaction_id"].startswith("tx_")

        # 读取与过滤
        assert len(logger.get_logs()) == 2
        assert len(logger.get_logs(operation_type="重命名")) == 1
        assert len(logger.get_logs(transaction_id="tx_20260318_001")) == 1
        assert logger.get_logs(operation_type="删除") == []

    print("Operation logger self-test passed")
