"""
材料识别器 - material_identifier.py

功能：识别每个文件的类型并进行分类

输入：
- file_list: 文件列表

输出：
- identified_materials: 已识别的材料列表
- unidentified_files: 未识别的文件列表
- confidence: 识别置信度

状态：框架待实现
"""

import os
from typing import Dict, List
from pathlib import Path


# 关键词映射表（从 classification-framework.md 提取）
KEYWORD_MAP = {
    # 诉讼文书类
    "起诉状": {"category": "诉讼文书类", "type": "起诉状", "target_dir": "10-一审/20-起诉立案/"},
    "上诉状": {"category": "诉讼文书类", "type": "上诉状", "target_dir": "20-二审/20-上诉材料/"},
    "答辩状": {"category": "诉讼文书类", "type": "答辩状", "target_dir": "10-一审/20-起诉立案/"},
    "代理词": {"category": "诉讼文书类", "type": "代理词", "target_dir": "10-一审/50-庭审材料/"},
    
    # 证据材料类
    "合同": {"category": "证据材料类", "type": "合同/协议", "target_dir": "10-一审/30-证据材料/31-原告证据/"},
    "借条": {"category": "证据材料类", "type": "借条/欠条", "target_dir": "10-一审/30-证据材料/31-原告证据/"},
    "转账": {"category": "证据材料类", "type": "财务凭证", "target_dir": "10-一审/30-证据材料/31-原告证据/"},
    "聊天记录": {"category": "证据材料类", "type": "通讯记录", "target_dir": "10-一审/30-证据材料/31-原告证据/"},
    
    # 程序材料类
    "传票": {"category": "程序材料类", "type": "传票/通知", "target_dir": "10-一审/40-程序文书/"},
    "判决书": {"category": "程序材料类", "type": "判决书", "target_dir": "10-一审/70-裁判与调解/"},
    "裁定书": {"category": "程序材料类", "type": "裁定书", "target_dir": "10-一审/70-裁判与调解/"},
    
    # 其他类
    "身份证": {"category": "其他类", "type": "身份证明", "target_dir": "01-基础信息与委托/05-当事人基础身份资料/"},
    "营业执照": {"category": "其他类", "type": "主体信息", "target_dir": "01-基础信息与委托/05-当事人基础身份资料/"},
}


def identify_materials(file_list: List[Dict]) -> Dict:
    """
    识别每个文件的类型并进行分类
    
    Args:
        file_list: 文件列表
    
    Returns:
        {
            "status": "success/failed",
            "identified_materials": [
                {
                    "file_name": "文件名",
                    "file_path": "文件路径",
                    "category": "材料分类",
                    "material_type": "材料类型",
                    "target_dir": "目标目录",
                    "confidence": "置信度"
                }
            ],
            "unidentified_files": [
                {
                    "file_name": "文件名",
                    "file_path": "文件路径"
                }
            ],
            "confidence": "整体识别置信度"
        }
    """
    # TODO: 实现材料识别逻辑
    # 1. 遍历文件列表
    # 2. 根据文件名关键词匹配材料类型
    # 3. 根据扩展名辅助判断
    # 4. 计算识别置信度
    
    result = {
        "status": "pending",
        "identified_materials": [],
        "unidentified_files": [],
        "confidence": 0.0
    }
    
    identified_count = 0
    total_count = len(file_list)
    
    for file_info in file_list:
        file_name = file_info.get("file_name", "")
        
        # 尝试关键词匹配
        identified = False
        for keyword, material_info in KEYWORD_MAP.items():
            if keyword in file_name:
                identified_material = {
                    **file_info,
                    "category": material_info["category"],
                    "material_type": material_info["type"],
                    "target_dir": material_info["target_dir"],
                    "confidence": 0.95
                }
                result["identified_materials"].append(identified_material)
                identified = True
                identified_count += 1
                break
        
        if not identified:
            # 未识别的文件
            result["unidentified_files"].append(file_info)
    
    # 计算整体置信度
    result["confidence"] = identified_count / total_count if total_count > 0 else 0.0
    result["status"] = "success"
    
    return result


def classify_by_content(file_path: str) -> Dict:
    """
    根据文件内容进行分类（AI 辅助）
    
    Args:
        file_path: 文件路径
    
    Returns:
        分类结果
    """
    # TODO: 实现 AI 内容识别逻辑
    # 1. 提取文件内容（OCR/文本提取）
    # 2. AI 识别材料类型
    # 3. 返回分类结果
    
    return {
        "category": "其他类",
        "material_type": "未分类材料",
        "target_dir": "98-待分类/",
        "confidence": 0.4
    }


if __name__ == "__main__":
    # 测试代码
    test_files = [
        {"file_name": "起诉状.docx", "file_path": "/path/to/起诉状.docx"},
        {"file_name": "借款合同.pdf", "file_path": "/path/to/借款合同.pdf"},
        {"file_name": "传票.pdf", "file_path": "/path/to/传票.pdf"},
        {"file_name": "未知文件.xyz", "file_path": "/path/to/未知文件.xyz"},
    ]
    
    result = identify_materials(test_files)
    print(f"识别结果: {result['status']}")
    print(f"已识别数量: {len(result['identified_materials'])}")
    print(f"未识别数量: {len(result['unidentified_files'])}")
    print(f"置信度: {result['confidence']:.2%}")
