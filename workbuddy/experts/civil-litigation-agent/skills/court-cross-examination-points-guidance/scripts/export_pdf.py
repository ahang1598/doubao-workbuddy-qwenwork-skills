#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
质证要点导出为PDF格式

功能：
1. 将质证要点Markdown文档转换为PDF
2. 支持自定义PDF样式
3. 支持中文显示
"""

import os
import shutil
import subprocess
import sys
from typing import Optional


def markdown_to_pdf(
    markdown_file: str,
    output_pdf: Optional[str] = None,
    template: str = "default"
) -> str:
    """
    将Markdown文件转换为PDF
    
    Args:
        markdown_file: Markdown文件路径
        output_pdf: 输出PDF文件路径（可选，默认与Markdown文件同名）
        template: PDF模板（default/chinese/formal）
        
    Returns:
        PDF文件路径
        
    Requirements:
        需要安装 pandoc 和 wkhtmltopdf
        
    安装方法：
        - pandoc: https://pandoc.org/installing.html
        - wkhtmltopdf: https://wkhtmltopdf.org/downloads.html
    """
    # 确定输出文件路径
    if output_pdf is None:
        base_name = os.path.splitext(markdown_file)[0]
        output_pdf = f"{base_name}.pdf"
    
    # 选择模板
    templates = {
        "default": {
            "font_size": "12pt",
            "margin": "2cm",
            "paper_size": "a4"
        },
        "chinese": {
            "font_size": "14pt",
            "margin": "2.5cm",
            "paper_size": "a4",
            "cjk_font": "SimSun"
        },
        "formal": {
            "font_size": "11pt",
            "margin": "2cm",
            "paper_size": "a4",
            "toc": True
        }
    }
    
    template_config = templates.get(template, templates["default"])
    
    # 构建pandoc命令
    cmd = [
        "pandoc",
        markdown_file,
        "-o", output_pdf,
        f"--pdf-engine=wkhtmltopdf",
        "-V", f"geometry:margin={template_config['margin']}",
        "-V", f"fontsize={template_config['font_size']}",
        "-V", f"papersize:{template_config['paper_size']}"
    ]
    
    # 添加中文字体支持
    if template_config.get("cjk_font"):
        cmd.extend([
            "-V", f"CJKmainfont={template_config['cjk_font']}",
            "-V", f"CJKsansfont={template_config['cjk_font']}"
        ])
    
    # 添加目录
    if template_config.get("toc"):
        cmd.append("--toc")
    
    # 执行前检查外部依赖，缺失时以退出码 2 结束，不抛 traceback
    missing = [tool for tool in ("pandoc", "wkhtmltopdf") if shutil.which(tool) is None]
    if missing:
        print(f"错误: 未找到 {' / '.join(missing)}，无法导出 PDF。")
        print("安装方法:")
        print("  - pandoc: https://pandoc.org/installing.html")
        print("  - wkhtmltopdf: https://wkhtmltopdf.org/downloads.html")
        print("降级处理: 保留 Markdown 交付，或改用主技能的 HTML→打印 PDF 路径。")
        sys.exit(2)

    try:
        # 执行转换
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            check=True
        )
        print(f"PDF文件已生成: {output_pdf}")
        return output_pdf
    except subprocess.CalledProcessError as e:
        print(f"转换失败: {e.stderr}")
        sys.exit(1)
    except FileNotFoundError:
        print("错误: 未找到 pandoc 或 wkhtmltopdf，请先安装。")
        print("安装方法:")
        print("  - pandoc: https://pandoc.org/installing.html")
        print("  - wkhtmltopdf: https://wkhtmltopdf.org/downloads.html")
        sys.exit(2)


def main():
    """主函数"""
    import argparse
    
    parser = argparse.ArgumentParser(description="将质证要点Markdown文档转换为PDF")
    parser.add_argument("markdown_file", help="Markdown文件路径")
    parser.add_argument("-o", "--output", help="输出PDF文件路径")
    parser.add_argument(
        "-t", "--template",
        choices=["default", "chinese", "formal"],
        default="chinese",
        help="PDF模板"
    )
    
    args = parser.parse_args()
    
    markdown_to_pdf(
        args.markdown_file,
        args.output,
        args.template
    )


if __name__ == "__main__":
    main()
