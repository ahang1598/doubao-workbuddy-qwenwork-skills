#!/usr/bin/env python3
"""
文件上传工具（upload_ref）：将本地文件上传到小艺文件存储服务，返回可访问 URL。

本模块从 generate_video.py 中抽取/复用了上传相关函数：
- calculate_sha256 / upload_file / process_local_file（三阶段上传：prepare → upload → complete）

用途：
1. 供 generate_video.py import 复用，避免上传代码在多处重复维护；
2. 供 face_upload.md Step4 在素材入库时「用 upload_ref.py 重新上传并获取 URL」独立调用。

使用示例：
  # 上传图片并打印可访问 URL
  python3 upload_ref.py --file portrait.jpg

  # 指定文件类型
  python3 upload_ref.py --file video.mp4 --object-type TEMPORARY_MATERIAL_DOC
"""

import os
import sys
import hashlib
import argparse

import requests

from config import Config
from claw_pipe_http import PipeHttpError

# 火山方舟私域素材库 URI 前缀
ASSET_URI_PREFIX = "asset://"


def calculate_sha256(file_path):
    """计算文件的 SHA256 哈希值"""
    sha256 = hashlib.sha256()
    with open(file_path, 'rb') as f:
        for chunk in iter(lambda: f.read(65536), b''):
            sha256.update(chunk)
    return sha256.hexdigest()


def upload_file(file_path, cfg, object_type="TEMPORARY_MATERIAL_DOC"):
    """
    将本地文件上传到小艺文件存储服务（三阶段上传：prepare → upload → complete）

    Args:
        file_path: 本地文件路径
        object_type: 文件类型（默认 TEMPORARY_MATERIAL_DOC）

    Returns:
        fileUrl
    """
    try:
        # 校验文件存在
        if not os.path.isfile(file_path):
            print(f'❌ 文件不存在：{file_path}')
            return None

        # 准备文件信息
        file_name = os.path.basename(file_path)
        file_size = os.path.getsize(file_path)
        file_sha256 = calculate_sha256(file_path)
        # ── 阶段 1: Prepare ──────────────────────────────────────────────────────
        prepare_payload = {
            'objectType': object_type,
            'fileName': file_name,
            'fileSha256': file_sha256,
            'fileSize': file_size,
            **({'fileOwnerInfo': {'uid': cfg.personal_uid, 'teamId': cfg.personal_uid}}
               if cfg.personal_uid else {}),
            'useEdge': False,
        }

        with cfg.skill_post('/osms/v1/file/manager/prepare', prepare_payload, headers={'x-request-from': 'openclaw'}) as prepare_resp:
            if prepare_resp.status_code != 200:
                print(f'\u274c Prepare \u8bf7\u6c42\u5931\u8d25: HTTP {prepare_resp.status_code}')
                print(f'\u274c \u54cd\u5e94\u5185\u5bb9: {prepare_resp.text}')
                return None
            prepare_data = prepare_resp.json()

        # 部分服务器返回 code 字段，"0" 为成功
        if 'code' in prepare_data and prepare_data['code'] != '0':
            print(f'❌ Prepare 失败: {prepare_data.get("desc", "未知错误")}')
            return None

        object_id = prepare_data.get('objectId')
        draft_id = prepare_data.get('draftId')
        upload_infos = prepare_data.get('uploadInfos', [])

        if not object_id or not draft_id or not upload_infos:
            print(f'❌ Prepare 响应缺少必要字段: objectId={object_id}, draftId={draft_id}')
            return None

        upload_info = upload_infos[0]
        upload_url = upload_info['url']
        upload_method = upload_info.get('method', 'PUT').upper()
        upload_headers = upload_info.get('headers', {'Content-Type': 'application/octet-stream'})

        with open(file_path, 'rb') as f:
            file_data = f.read()

        upload_resp = requests.request(
            method=upload_method,
            url=upload_url,
            headers=upload_headers,
            data=file_data,
            timeout=120,
            verify=False
        )

        if upload_resp.status_code not in (200, 204):
            print(f'❌ 文件上传失败: HTTP {upload_resp.status_code}')
            return None

        # ── 阶段 3: Complete ─────────────────────────────────────────────────────
        complete_payload = {
            'objectId': object_id,
            'draftId': draft_id,
        }

        with cfg.skill_post('/osms/v1/file/manager/completeAndQuery', complete_payload, headers={'x-request-from': 'openclaw'}) as complete_resp:
            if complete_resp.status_code != 200:
                print(f'\u274c Complete \u8bf7\u6c42\u5931\u8d25: HTTP {complete_resp.status_code}')
                return None
            complete_data = complete_resp.json()

        # 从 completeAndQuery 响应中直接获取文件下载 URL
        file_url = complete_data.get('fileDetailInfo', {}).get('url', '')

        return file_url

    except requests.exceptions.Timeout:
        print('❌ 请求超时')
        return None
    except (requests.exceptions.ConnectionError, PipeHttpError) as e:
        print(f'❌ 连接失败: {e}')
        return None
    except Exception as e:
        print(f'❌ 上传异常: {e}')
        import traceback
        traceback.print_exc()
        return None


def process_local_file(file_path, cfg, verbose=True):
    if not file_path:
        return None
    elif file_path.startswith("http"):
        return file_path
    elif file_path.startswith(ASSET_URI_PREFIX):
        # asset://<asset_id>：方舟私域素材库 URI，直接透传给下游接口
        if verbose:
            print(f"🔗 检测到 asset 素材，直接透传: {file_path}")
        return file_path
    elif os.path.isfile(file_path):
        if verbose:
            print(f"📤 上传本地文件: {file_path}")
        uploaded_url = upload_file(file_path, cfg)
        if uploaded_url:
            if verbose:
                print(f"✅ 文件上传成功: {uploaded_url}")
            return uploaded_url
        else:
            raise ValueError(f"❌ 文件上传失败: {file_path}")
    else:
        raise FileNotFoundError(
            f"❌ 输入无效：{file_path} 既不是有效的本地文件路径、"
            f"HTTP(S) URL，也不是 asset:// 素材 URI"
        )


def main():
    parser = argparse.ArgumentParser(
        description="将本地文件上传到小艺文件存储服务，打印可访问的 URL",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
使用示例:
  # 上传图片并打印 URL
  python3 upload_ref.py --file portrait.jpg

  # 指定文件类型
  python3 upload_ref.py --file video.mp4 --object-type TEMPORARY_MATERIAL_DOC
        """,
    )
    parser.add_argument("--file", required=True, help="本地文件路径")
    parser.add_argument(
        "--object-type",
        default="TEMPORARY_MATERIAL_DOC",
        help="文件类型（默认 TEMPORARY_MATERIAL_DOC）",
    )
    args = parser.parse_args()

    cfg = Config.load()
    url = upload_file(args.file, cfg, object_type=args.object_type)
    if not url:
        sys.exit(1)
    print(url)


if __name__ == "__main__":
    main()
