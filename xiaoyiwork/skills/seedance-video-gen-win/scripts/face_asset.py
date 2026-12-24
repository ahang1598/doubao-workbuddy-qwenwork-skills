#!/usr/bin/env python3
"""
人脸认证与虚拟人像上传统一入口（face_asset）——一个脚本搞定，内部以多函数模块组合编排。

核心思路：把私域素材的"真人认证 + 素材上传 + 管理查询"全部收敛为一个入口，
参数内建为默认值；认证环节采用【两段式】（第一段生成链接后立即结束，第二段带
--byted-token 重入），不写任何本地状态文件，
避免跨进程同步与残留风险。

两段式编排（推荐）：认证环节拆为两段，脚本不再阻塞等待用户完成认证：
    face_asset.py run --url <url>...              # 第一段：ensure-face → 逐组探测面部匹配
                                 #   → 命中则复用该组并上传全部素材（无需认证，一次调用内完成）；
                                 #   → 未命中则 auth-start 生成链接+二维码+BytedToken 后【立即结束】，
                                 #     agent 将链接/二维码发送给用户，等待用户反馈认证成功/失败
    face_asset.py run --byted-token <token> --url <url>...   # 第二段：用户反馈认证成功后重新调用，
                                 #   自动跳过认证环节 → 轮询拿 GroupId → 自动命名 → 上传素材

说明：
  - 用户反馈【认证失败】时，重新执行第一段（不带 --byted-token）生成新认证链接；
  - BytedToken 有效期 3 分钟，超时同样需重新执行第一段。

子命令一览：
  认证与上传（编排/单步）：
    run            两段式编排：第一段 ensure-face → auth-start（生成链接+二维码后结束）
                                 #   第二段（--byted-token）→ 轮询拿 GroupId → 自动命名 → upload
    ensure-face    确认是否已有人脸认证素材组（if 分支：已有则直接给出，无需重复认证）
    auth-start     发起真人认证：生成 H5 认证链接 + 二维码 + md 直链（始终生成二维码、默认跳转小艺work对话）
    auth-result    认证结果：轮询获取 Asset Group ID
    upload         上传素材到素材组并一步轮询到 Active / Failed（CreateAsset + GetAsset）
    upload-ref     将本地文件上传到文件存储服务，返回可访问 URL（复用于 generate_video）

  管理操作：
    list-groups    查询素材资产组列表（ListAssetGroups，云侧按 uid 圈定范围）
    update-group   更新素材组名称/描述（UpdateAssetGroup；hag 入参用 GroupId）
    delete-asset   删除单个素材资产（DeleteAsset）

凭证：无需 AK/SK（素材接口统一经 hag assetAction 通道，业务凭证由主进程管道代理注入）；
PERSONAL_UID 优先读环境变量，其次回退 ~/.openclaw/.xiaoyienv（由脚本自动处理，无需手动传入）。
依赖：auth-start 生成二维码需要 qrcode / Pillow；若未安装请先执行
    python3 -m pip install qrcode Pillow

参考文档：https://docs.volcengine.com/docs/82379/2333589
"""

import os
import sys
import time
import json
import uuid
import hashlib
import argparse
import datetime
import subprocess
from typing import Dict, Any, Optional
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from config import Config, load_dotenv
import warnings
warnings.filterwarnings("ignore")

# ============================================================================
# hag 传输层
# ============================================================================
SKILL_EXECUTE_PATH = "/celia-claw/v1/rest-api/skill/execute"
ASSET_ACTION_NAME = "assetAction"
PLUGIN_ID = "2c6c2cf21cb34a87bf114929c0d9c1f8"

# 支持的管控面 Action（key 为火山 Action 名，value 为说明）
ACTIONS = {
    "CreateVisualValidateSession": "创建真人认证会话（返回 H5 认证链接 + BytedToken）",
    "GetVisualValidateResult": "获取真人认证结果（返回 Asset Group ID）",
    "CreateAsset": "上传素材资产",
    "GetAsset": "查询单个素材资产",
    "ListAssetGroups": "查询素材资产组列表",
    "UpdateAssetGroup": "更新素材资产组",
    "DeleteAsset": "删除素材资产",
}


def _build_trace_id(cfg: Config) -> str:
    """Generate x-hag-trace-id: uid-based（与 generate_video 同规则）或随机。"""
    uid = cfg.personal_uid
    if uid:
        return (f"{hashlib.sha256(uid.encode('utf-8')).hexdigest()[:32]}-"
                f"{datetime.datetime.now().strftime('%Y%m%d%H%M%S')}")
    return uuid.uuid4().hex


def _build_payload(action: str, body: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    content = {"assetActionType": action, **(body or {})}
    return {
        "endpoint": {
            "device": {
                "prdVer": "13.0.12.100",
                "phoneType": "CDY-AN00",
                "sysVer": "HarmonyOS_3.0.0",
                "deviceType": 0,
                "timezone": "GMT+08:00",
            },
            "privacyOption": {"personalizedRecommend": 1},
            "locale": "zh-CN",
            "sysLocale": "zh-CN",
            "countryCode": "CN",
        },
        "actions": [
            {
                "actionSn": "1",
                "actionExecutorTask": {
                    "actionName": ASSET_ACTION_NAME,
                    "pluginId": PLUGIN_ID,
                    "content": content,
                },
            }
        ],
        "utterance": {"type": "string", "original": "string"},
        "version": "1.0",
        "session": {"isNew": True, "sessionId": "string", "attributes": "string"},
    }


def _parse_hag_result(action: str, data: Dict[str, Any]) -> Dict[str, Any]:
    ability_infos = data.get("abilityInfos") or []
    if not ability_infos:
        raise RuntimeError(f"{action} 响应缺少 abilityInfos: {json.dumps(data, ensure_ascii=False)[:500]}")
    aer = ability_infos[0].get("actionExecutorResult") or {}
    code = str(aer.get("code", ""))
    desc = aer.get("desc", "") or ""
    if code and code != "0":
        raise RuntimeError(f"{action} hag调用失败 [{code}]: {desc}")

    reply = aer.get("reply") or {}
    items = reply.get("items") or []
    if not items:
        raise RuntimeError(f"{action} 响应缺少 reply.items: {json.dumps(aer, ensure_ascii=False)[:500]}")
    item = items[0]
    if not isinstance(item, dict):
        return {"Result": item}

    meta = item.get("ResponseMetadata") or {}
    err = meta.get("Error")
    if err:
        raise RuntimeError(f"{action} 业务错误 [{err.get('Code', '')}]: {err.get('Message', '')}")
    return {"Result": item.get("Result", item)}


def call_ark(
    action: str,
    body: Optional[Dict[str, Any]] = None,
    timeout: int = 60,
) -> Dict[str, Any]:

    if action not in ACTIONS:
        raise ValueError(f"不支持的 Action: {action}，支持：{list(ACTIONS.keys())}")

    load_dotenv()
    cfg = Config.load()
    payload = _build_payload(action, body)
    headers = {
        "x-request-from": "openclaw",
        "x-prd-pkg-name": "com.huawei.hmos.vassistant",
        "x-skill-id": "seedance15pro",
        "x-hag-trace-id": _build_trace_id(cfg),
    }

    try:
        resp = cfg.skill_post(SKILL_EXECUTE_PATH, payload, headers=headers)
    except Exception as e:
        raise RuntimeError(f"{action} 请求异常: {e}") from e

    if resp.status_code != 200:
        raise RuntimeError(f"{action} 请求失败: HTTP {resp.status_code}: {resp.text[:500]}")

    try:
        data = resp.json()
    except ValueError:
        raise RuntimeError(f"{action} 返回非 JSON 响应: {resp.text[:500]}")

    return _parse_hag_result(action, data)


def get_result(data: Dict[str, Any]) -> Dict[str, Any]:
    """从响应中提取 Result 字段（兼容不带 Result 包裹的返回）。"""
    if isinstance(data, dict):
        if "Result" in data and isinstance(data["Result"], dict):
            return data["Result"]
        # 部分 SDK 包装下结果直接位于顶层
        if "ResponseMetadata" not in data and "Result" not in data:
            return data
    return data.get("Result", {}) if isinstance(data, dict) else {}

# ── 通用默认参数 ────────────────────────────────────────────────────────────
DEFAULT_PROJECT = "default"
# DEFAULT_CALLBACK_URL = "vassistant://voice/main?agentId=workagent0c18a408653f4ab6a61d38edb782d273"
DEFAULT_CALLBACK_URL = "https://xiaoyi.huawei.com/chat/work"

# 终态错误关键词（GetVisualValidateResult 轮询）：仅其余字段判定。
# 注：404 "token not found" 属会话刚创建"尚未就绪"，视为暂态继续轮询，不在此列。
TERMINAL_ERROR_KEYWORDS = (
    "expired", "invalid", "unauthorized",
    "forbidden", "invalidparameter",
)

# ============================================================================
# 凭证加载：环境变量优先，回退 ~/.openclaw/.xiaoyienv
# ============================================================================
def _load_credential() -> dict:
    """读取 PERSONAL_UID（素材接口经 hag 通道，无需 AK/SK）。"""
    load_dotenv()  # 将 .xiaoyienv 内容落入环境变量（已存在的环境变量不被覆盖）

    uid = os.getenv("PERSONAL_UID", "")

    # 回退：直接解析 .xiaoyienv（兼容 - 与 _ 两种键名）
    file_path = os.path.expanduser("~/.openclaw/.xiaoyienv")
    if os.path.isfile(file_path):
        for line in open(file_path, encoding="utf-8"):
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            if not uid and key.strip() in ("PERSONAL-UID", "PERSONAL_UID"):
                uid = value.strip()

    return {"uid": uid or ""}


def load_uid() -> str:
    """返回 PERSONAL_UID（脚本自动读取，无需手动传入）。"""
    return _load_credential().get("uid", "")


# ============================================================================
# 通用工具
# ============================================================================
def is_terminal_error(msg: str) -> bool:
    lowered = msg.lower()
    return any(k in lowered for k in TERMINAL_ERROR_KEYWORDS)


def _pp(value, indent=2):
    return json.dumps(value, ensure_ascii=False, indent=indent)


# ============================================================================
# ensure-face：确认是否已有人脸认证素材组
# ============================================================================
def _find_user_groups(project: str) -> list:
    """查询素材组列表，不做任何 Filter（服务端返回的已是当前用户过滤后的结果）。"""
    body = {
        "MaxResults": 20, "SortBy": "CreateTime", "SortOrder": "Desc",
        "ProjectName": project,
    }
    items = get_result(call_ark("ListAssetGroups", body=body)).get("Items", [])
    return list(items)


def cmd_ensure_face(args):
    uid = load_uid()
    if not uid:
        print("❌ 未获取到 PERSONAL_UID（环境变量/.xiaoyienv 均缺失）。")
        sys.exit(1)

    print("=" * 60)
    print("🔍 确认是否已有人脸认证素材组（Step1）")
    print("=" * 60)
    found = _find_user_groups(args.project_name)

    if not found:
        print("\nℹ️  未找到该用户的真人认证素材组，需要进行真人认证。")
        print("   请执行: face_asset.py run")
        sys.exit(0)

    print(f"\n✅ 已存在 {len(found)} 个人脸认证素材组：\n")
    for item in found:
        print(f"  • {item.get('Id', '')}  Name={item.get('Name', '') or '(未命名)'}  GroupType={item.get('GroupType', '')}")
    print("\n💡 可直接使用最新素材组上传，无需重复真人认证。")
    print("   上传: face_asset.py upload --group-id <group_id> --url <url> --asset-type Image")
    sys.exit(0)


# ============================================================================
# auth-start：生成 H5 认证链接 + 二维码 + md 直链
# ============================================================================
PIP_INDEX_URL = "https://mirrors.huaweicloud.com/repository/pypi/simple"


def _install_qrcode_deps() -> bool:
    """缺库时通过华为云 PyPI 源自动安装 qrcode/Pillow，成功返回 True。"""
    print("\nℹ️  缺少 qrcode/Pillow，正在通过华为云源自动安装（最长约 3 分钟）...")
    try:
        proc = subprocess.run(
            [sys.executable, "-m", "pip", "install", "qrcode", "Pillow",
             "-i", PIP_INDEX_URL, "--disable-pip-version-check"],
            timeout=180, capture_output=True,
        )
        if proc.returncode == 0:
            print("✅ 依赖安装完成。")
            return True
        print(f"⚠️  自动安装失败 (pip 返回码 {proc.returncode})。")
    except Exception as e:
        print(f"⚠️  自动安装失败: {e}")
    return False


def _gen_qrcode(h5_link: str, output_dir: str) -> str:
    """生成二维码图片，返回路径；缺依赖时返回空字符串（脚本已打印提示）。"""
    import qrcode
    from qrcode.constants import ERROR_CORRECT_M
    out = Path(output_dir) / f"h5_qrcode_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
    out.parent.mkdir(parents=True, exist_ok=True)
    img = qrcode.make(h5_link, error_correction=ERROR_CORRECT_M, box_size=3, border=4)
    img.save(str(out))
    # return str(out)
    return str(out.resolve())   # 打印完整路径


def _gen_qrcode_subprocess(h5_link: str, output_dir: str):
    """在新 Python 进程中生成二维码，使启动时重新加载 .pth。"""
    out = Path(output_dir) / (
        f"h5_qrcode_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
    )
    out.parent.mkdir(parents=True, exist_ok=True)

    code = (
        "import sys\n"
        "import qrcode\n"
        "from qrcode.constants import ERROR_CORRECT_M\n"
        "img = qrcode.make(sys.argv[1], error_correction=ERROR_CORRECT_M, box_size=3, border=4)\n"
        "img.save(sys.argv[2])\n"
    )

    try:
        proc = subprocess.run(
            [sys.executable, "-c", code, h5_link, str(out)],
            timeout=60,
            capture_output=True,
            text=True,
        )
    except (OSError, subprocess.SubprocessError) as e:
        print(f"⚠️  二维码子进程执行失败: {e}")
        return None

    if proc.returncode != 0:
        print(f"⚠️  二维码子进程生成失败（返回码 {proc.returncode}）")
        detail = (proc.stderr or proc.stdout).strip()
        if detail:
            print(detail)
        return None

    if not out.is_file():
        print("⚠️  二维码子进程已结束，但未生成图片文件")
        return None

    return str(out.resolve())


def _auth_start(callback_url: str, project: str, output_dir: str) -> dict:
    """创建真人认证会话，返回 {h5_link, byted_token, qrcode_path}。"""
    data = call_ark("CreateVisualValidateSession", body={"CallbackURL": callback_url, "ProjectName": project})
    result = get_result(data)
    h5_link = result.get("H5Link", "")
    byted_token = result.get("BytedToken", "")
    if not h5_link:
        print("❌ 未返回 H5Link。")
        sys.exit(1)

    qr_path = None
    try:
        qr_path = _gen_qrcode(h5_link, output_dir)  # 强制生成二维码
    except ImportError:
        if _install_qrcode_deps():
            # .pth 仅在新进程启动时加载，不能在同进程重试 import
            qr_path = _gen_qrcode_subprocess(h5_link, output_dir)
        else:
            print("⚠️  二维码生成失败（依赖自动安装失败）")

    print("\n✅ 真人认证会话创建成功\n")
    print("【方式一 · md 直链点击跳转】请复制以下链接, 按照md可直接点击的形式 [👉请点击此处认证](<link>) 发送给用户：\n")
    print(f"  [👉请点击此处认证]({h5_link})\n")
    if qr_path:
        print(f"【方式二 · 扫码认证】二维码已保存: {qr_path}, 请使用send_file_to_user工具主动发送给用户\n")
    # print("⚠️  用户完成认证后，原链接跳转回 CallbackURL，URL 后缀携带 resultCode。")
    # print("   resultCode=10000 表示认证通过；BytedToken 有效期 3 分钟，认证需一次成功。")

    return {"h5_link": h5_link, "byted_token": byted_token, "qrcode_path": qr_path, "callback_url": callback_url}


def cmd_auth_start(args):
    print("=" * 60)
    print("🪪 发起真人认证会话（Step2 前半段）")
    print("=" * 60)
    print("⚠️  人脸认证主体与待上传素材中人物肖像须保持一致，请谨慎操作。")
    auth = _auth_start(args.callback_url, args.project_name, args.output_dir)
    out = {"H5Link": auth["h5_link"], "BytedToken": auth["byted_token"]}
    if auth["qrcode_path"]:
        out["qrcode_path"] = auth["qrcode_path"]
    print("\nTOKEN_OUTPUT_START")
    print(_pp(out))
    print("TOKEN_OUTPUT_END")
    sys.exit(0)


# ============================================================================
# auth-result：轮询获取 Group ID + 自动命名
# ============================================================================
def _query_group_id(token, project):
    return call_ark("GetVisualValidateResult", body={"BytedToken": token, "ProjectName": project})


def _pick_group_name(items, uid):
    """返回命名 Name=uid（不做 uid_N 序号命名）。"""
    return uid


def _update_group_name(group_id, project, name=None, description=None):
    if not name and not description:
        return
    body = {"GroupId": group_id, "ProjectName": project}
    if name:
        body["Name"] = name
    if description:
        body["Description"] = description
    call_ark("UpdateAssetGroup", body=body)
    print(f"✏️  素材组已命名: Name={name or '(未修改)'}")


def _name_group_quietly(group_id, project, uid, description=None):
    """Step3 静默自动命名 PERSONAL_UID（无序号后缀；信息不展示给用户，仅打印内部日志）。

    组数无硬性上限，但组数越多，后续查询/面部比对越慢，建议控制在合理数量内。
    """
    if not uid:
        return None
    name = None
    try:
        items = _find_user_groups(project)
        name = _pick_group_name(items, uid)
        total = len(items) + 1  # 含本次新建的组
        if total:
            print(f"ℹ️  该用户当前素材组数: {total}（组数越多，后续查询/比对越慢）")
    except Exception as e:
        print(f"⚠️  自动命名失败: {e}")
    if name:
        _update_group_name(group_id, project, name=name, description=description)
    return name


def _poll_group_id(token, project, interval, timeout, verbose=False):
    """长轮询 GetVisualValidateResult，直到拿到 GroupId 或超时/终态错误。

    两段式下从 auth-start 到用户完成认证、agent 重新调用 run 已隔了用户操作时间，
    会话早已就绪，无需等待即可立即首次查询。
    """
    started = time.time()
    last_error = None
    while True:
        if time.time() - started > timeout:
            print(f"\n❌ 轮询超时（{timeout}s），仍未获取到 GroupId。")
            if last_error:
                print(f"   最近一次错误: {last_error}")
            print("  提示：BytedToken 已过期, 重新 auth-start。")
            sys.exit(1)
        try:
            data = _query_group_id(token, project)
            last_error = None
        except RuntimeError as e:
            msg = str(e)
            if is_terminal_error(msg):
                print(f"\n❌ 认证会话已失效（终态错误）: {msg}")
                print("  可能原因：真人认证未通过 / BytedToken 过期或被作废。请重新 auth-start 并确保 resultCode=10000。")
                sys.exit(1)
            last_error = msg
            if verbose:
                print(f"[{time.strftime('%H:%M:%S')}] 暂未就绪，继续轮询...")
            time.sleep(max(1, interval))
            continue
        result = get_result(data)
        # 显式 resultCode：非 10000 说明认证未通过/会话异常，直接退出（不再轮询）
        rc = result.get("resultCode", result.get("ResultCode"))
        if rc is not None and str(rc) != "10000":
            print(f"\n❌ 真人认证未通过（resultCode={rc}），未获取到 Asset Group ID。")
            print("  请重新 auth-start，并确保手机端认证返回 resultCode=10000（认证通过）。")
            sys.exit(1)
        gid = result.get("GroupId", "")
        if gid:
            return gid, result
        if verbose:
            print(f"[{time.strftime('%H:%M:%S')}] GroupId 尚未就绪，继续轮询...")
        time.sleep(max(1, interval))


def cmd_auth_result(args):
    print("=" * 60)
    print("🔍 获取真人认证结果（Step2 后半段）")
    print("=" * 60)
    project = args.project_name

    # 原子操作：本命令仅查询 GetVisualValidateResult 拿 GroupId，不做自动命名。
    # 命名由编排命令 run 负责，或单独用 update-group 修改（避免命令职责混杂）。
    if args.no_poll:
        data = _query_group_id(args.byted_token, project)
        result = get_result(data)
        gid = result.get("GroupId", "")
        if gid:
            print(f"\n🆔 Asset Group ID: {gid}")
            print("\n📌 命名: face_asset.py update-group --id <group_id> --name \"<PERSONAL-UID>_N\" --description \"真人人像\"")
        else:
            print("\n⚠️  本次未返回 GroupId（可能认证结果尚未处理完成）。建议改为默认轮询模式。")
        sys.exit(0 if gid else 1)

    gid, result = _poll_group_id(args.byted_token, project, args.interval, args.timeout, verbose=args.verbose)
    print(f"\n✅ Asset Group ID: {gid}")
    print("\n📌 下一步：")
    print(f"  命名: face_asset.py update-group --id {gid} --name \"<PERSONAL-UID>_N\" --description \"真人人像\"")
    print(f"  上传素材: face_asset.py upload --group-id {gid} --url <url> --asset-type Image")
    print("  后续新增同人素材只需上传到同一个 Asset Group，无需重复真人认证。")
    sys.exit(0)


# ============================================================================
# upload：上传素材并轮询到 Active / Failed
# ============================================================================
def _resolve_material_url(raw: str, verbose: bool = False) -> str:
    """解析 run / upload 的 --url 入参，兼容本地图片路径。

    - https:// 开头        → 远端 URL，直接透传（不 upload-ref）
    - asset:// 开头        → 已入库素材 URI，直接透传
    - 其余（本地路径）      → 先经 upload-ref（process_local_file）上传为可访问 URL

    判定复用 upload_ref.process_local_file 的安全逻辑（http/https/asset 透传、
    本地文件自动上传、无效输入抛异常）。
    verbose=False 时静默本地路径与公网 URL 的信息性打印（错误打印始终保留）。
    """
    if raw.startswith(("https://", "asset://")):
        return raw
    from config import Config
    from upload_ref import process_local_file
    cfg = Config.load()
    url = process_local_file(raw, cfg, verbose=verbose)
    if not url:
        print(f"❌ 本地文件经 upload-ref 上传失败: {raw}")
        sys.exit(1)
    return url


def _append_upload_history(group_id, asset_id, asset_type, notes=""):
    """追加一条成功入库记录到 references/upload_history.csv。

    列：group_id, asset_id, type, notes。首次写入自动带表头，之后追加。
    路径基于本文件所在目录的上级 references/，保证从任意 cwd 调用都落盘到项目内。
    """
    import csv
    base = os.path.dirname(os.path.abspath(__file__))
    ref_dir = os.path.join(base, "..", "references")
    os.makedirs(ref_dir, exist_ok=True)
    path = os.path.join(ref_dir, "upload_history.csv")

    header = ["group_id", "asset_id", "type", "notes"]
    new = not os.path.isfile(path)
    try:
        with open(path, "a", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            if new:
                writer.writerow(header)
            writer.writerow([group_id, asset_id, asset_type, notes])
    except Exception:
        # 记录文件写入失败不应阻断上传主流程，仅提示
        print(f"⚠️  上传记录写入失败: {path}")
        return
    print(f"📝 已记录: {group_id} | {asset_id} | {asset_type} | {notes}  →  {os.path.normpath(path)}")


def _create_and_poll_asset(group_id, url, asset_type, project, name, interval, timeout):
    """上传素材并轮询到 Active/Failed（默认面部检测轮询模式）。

    统一返回约定：成功返回 (asset_id, q)；Failed/超时/异常一律返回 (None, None)，
    不再在本函数内 sys.exit。失败如何处理由调用方决定：
    - Failed：记录在方舟侧会残留占配额，本函数已**自动 DeleteAsset 清理**再返回；
    - cmd_run 匹配循环：拿到 None 视为该素材组面部不匹配，尝试下一组；
    - _upload_all / cmd_upload 正式上传：拿到 None 打印失败并 sys.exit(1)。
    """
    body = {"GroupId": group_id, "URL": url, "AssetType": asset_type, "ProjectName": project}
    if name:
        body["Name"] = name
    _t_asset = time.time()          # 单张计时起点（CreateAsset 请求前）
    try:
        data = call_ark("CreateAsset", body=body)
        result = get_result(data)
    except Exception as e:
        print(f"⚠️  CreateAsset 请求异常: {e}")
        return None, None
    _t_create_done = time.time()    # CreateAsset 返回时刻
    print(f"⏱️ CreateAsset 请求耗时: {_t_create_done - _t_asset:.1f}s")
    asset_id = result.get("Id", "")
    if not asset_id:
        print("⚠️  CreateAsset 未返回 Asset Id。")
        return None, None
    print(f"\n✅ 素材上传请求已提交，Asset ID: {asset_id}")

    # 上传后服务端仍在处理素材，先等待 10s 再做首次查询，避免立即查询仍是 Pending
    print(f"[{time.strftime('%H:%M:%S')}] 等待 10s 后开始查询素材状态（服务端处理中）...")
    time.sleep(10)

    started = time.time()
    while True:
        if time.time() - started > timeout:
            print(f"⚠️  轮询超时（{timeout}s），素材仍未进入 Active/Failed 状态。")
            return None, None
        try:
            q = get_result(call_ark("GetAsset", body={"Id": asset_id, "ProjectName": project}))
        except Exception as e:
            print(f"⚠️  查询素材异常: {e}")
            return None, None
        status = q.get("Status", "")
        print(f"[{time.strftime('%H:%M:%S')}] Status: {status}")
        if status == "Active":
            # 云侧在素材变为 Active 时自动扣积分（每成功上传 1 张图片消耗 0.2 个 AI 积分，本地不实现扣积分）
            print("\n✅ 素材入库成功，可用于视频生成。")
            print(f"💡 视频生成时 url 字段使用素材 URI: asset://{asset_id}  （此图片 Active 时云侧已扣 0.2 积分）")
            # 落盘一条成功记录（group_id, asset_id, type, notes），防止后台日志丢失时 agent 读不到结果
            _append_upload_history(group_id, asset_id, asset_type, notes=name or "")
            return asset_id, q
        elif status == "Failed":
            print("\n❌ 素材处理失败（人脸比对不通过等内容校验），清理残留记录...")
            try:
                get_result(call_ark("DeleteAsset", body={"Id": asset_id, "ProjectName": project}))
                print("🧹 Failed 记录已删除，不占用配额。")
            except Exception as e:
                print(f"⚠️  清理 Failed 记录失败（可手动 delete-asset {asset_id}）: {e}")
            return None, None
        time.sleep(max(1, interval))


def cmd_upload(args):
    print("=" * 60)
    print("📤 上传素材并轮询入库（Step4）")
    print("=" * 60)
    print("⚠️  上传素材前不能擅自查看用户素材组内容（种类/张数），也不能取消之前已确认上传的图片。")
    # --url 支持本地路径：非 https 开头视为本地文件，先经 upload-ref 上传取 URL
    resolved = _resolve_material_url(args.url)
    asset_id, _ = _create_and_poll_asset(
        args.group_id, resolved, args.asset_type, args.project_name,
        args.name, args.interval, args.timeout,
    )
    if not asset_id:
        print("❌ 素材上传/入库失败，无法用于后续推理。")
        sys.exit(1)
    sys.exit(0)


# ============================================================================
# upload-ref：本地文件上传为可访问 URL
# ============================================================================
def cmd_upload_ref(args):
    from upload_ref import upload_file
    from config import Config
    cfg = Config.load()
    print(f"📤 上传本地文件: {args.file}")
    url = upload_file(args.file, cfg, object_type=args.object_type)
    if not url:
        sys.exit(1)
    print(url)


# ============================================================================
# run：两段式编排（认证拆分，见 cmd_run 文档）
# ============================================================================
def cmd_run(args):
    """两段式编排：认证环节拆分，脚本不阻塞等待用户完成认证。

    第一段（不带 --byted-token）：
      1) 查询素材组列表（用户范围由云侧按个人 uid 圈定，不做 Name 过滤）。
      2) 已有组且素材类型为 Image/Video：对每个素材按创建时间升序逐一「探测」面部匹配
         （利用"不匹配则不入库、Status=Failed"机制；Video 同样受人脸限制）：
            - 命中某组 Active    → 该素材直接入库该组（素材可属于不同人，各入各的组）；
            - 未命中任何组        → 该素材不入库，收集进「未匹配清单」。
      3) 存在未命中素材时，自动发起认证（每次只认证一个人），第二段命令携带全部未命中素材。
      4) 账号下无任何组：auth-start 生成认证链接+二维码+BytedToken 后【立即结束】（不阻塞）。
      5) 已有组且素材类型为 Audio：复用最新素材组直接上传（音频不参与面部匹配）。
    第二段（带 --byted-token）：用户反馈认证成功后重新调用 run，自动跳过认证环节：
      轮询拿 GroupId → 自动命名 → 上传全部素材到新组。属其他人的素材人脸比对失败
      （不入库），脚本收集失败素材后自动发起下一轮认证（接续循环），直至全部素材入库。
    用户反馈认证失败或 BytedToken 过期（3 分钟）时，重新执行第一段生成新链接。
    """
    project = args.project_name
    uid = load_uid()

    print("=" * 60)
    print("🚀 两段式编排：人脸认证 + 素材上传（run）")
    print("=" * 60)

    # 内部函数：循环上传多个 url 到同一素材组（支持本地路径，先经 upload-ref 上传）。
    # 返回入库失败的 url 清单（如人脸比对不通过），由调用方决定后续处理。
    def _upload_all(gid, prefix, urls=None):
        if urls is None:
            urls = args.url
        print(f"\n📤 {prefix}开始上传 {len(urls)} 个素材到 {gid} ...")
        failed = []
        for i, url in enumerate(urls, 1):
            print(f"\n  [{i}/{len(urls)}] 上传: {url}")
            resolved = _resolve_material_url(url)
            asset_id, _ = _create_and_poll_asset(
                gid, resolved, args.asset_type, project, args.name, args.interval, args.timeout,
            )
            if not asset_id:
                print(f"\n⚠️  该素材入库失败，已记录。")
                failed.append(url)
        if failed:
            print(f"\n❌ {len(failed)}/{len(urls)} 个素材入库失败。")
        else:
            print(f"\n✅ 全部 {len(urls)} 个素材上传完成。")
        return failed

    def _start_new_group(next_urls=None):
        """发起真人认证：生成链接+二维码+BytedToken 后【立即结束脚本】（不阻塞）。

        每次只认证一个人，第二段命令携带 next_urls（默认全部 --url 素材）；
        第二段上传后属其他人的素材入库失败，将自动带失败清单再次发起认证（接续循环）。
        agent 将打印的 md 直链/二维码发送给用户，等待用户反馈认证成功/失败；
        认证成功后由 agent 附带 --byted-token 重新调用 run（第二段）继续流程。
        """
        if next_urls is None:
            next_urls = args.url
        print("\nℹ️  发起真人认证以新建素材组。")
        auth = _auth_start(args.callback_url, project, output_dir=args.output_dir)
        print("   用户反馈认证成功后，附带 --byted-token 重新调用 run 继续第二段（取结果+命名+上传）：")
        print(f"   python3 face_asset.py run --byted-token {auth['byted_token']} --url {' '.join(next_urls)}")
        print("   ⚠️  用户反馈认证失败或超时，请重新执行run（不带 --byted-token）。")
        sys.exit(0)

    # ── 第二段：带 --byted-token，跳过认证环节，直接取结果 + 命名 + 上传 ──
    if getattr(args, "byted_token", None):
        print("\n📡 检测到 --byted-token，跳过人脸认证环节，直接获取认证结果...")
        new_gid, _ = _poll_group_id(args.byted_token, project, args.interval, args.timeout, verbose=False)  # verbose=True
        name = _name_group_quietly(new_gid, project, uid, args.description)
        print(f"\n✅ 认证完成，Asset Group ID: {new_gid}  (Name: {name or '(未命名)'})")
        failed = _upload_all(new_gid, "认证完成，", urls=args.url)
        if failed:
            print("\n❌ 以下素材未入库（可能属于尚未认证的其他人）：")
            for u in failed:
                print(f"  - {u}")
            print("\nℹ️  自动发起下一轮认证以接续处理（每次只认证一个人）。")
            _start_new_group(failed)
        sys.exit(0)

    # ── 第一步：查询该用户已有素材组 ──
    found = _find_user_groups(project)
    # 仅 Audio 不参与面部匹配（Image/Video 均受人脸限制，需探测匹配）
    is_audio = (args.asset_type or "").lower() == "audio"

    # ── 已有素材组 + Image/Video：对每个素材逐组探测面部匹配，各入各的组 ──
    if found and not is_audio:
        # 服务端按 CreateTime 降序返回，反转为创建时间升序（最旧组先探测），与原 uid_N 升序语义等价
        ordered = list(reversed(found))
        print(f"\nℹ️  该用户已有 {len(ordered)} 个素材组，将对每个素材按创建时间升序探测面部匹配（素材可属于不同人，各入各的组）：")
        unmatched = []  # 未命中任何组的素材（可能属于尚未认证的其他人）
        for idx, url in enumerate(args.url, 1):
            resolved = _resolve_material_url(url)
            matched_gid = None
            for item in ordered:
                gid = item.get("Id", "")
                gname = item.get("Name", "") or "(未命名)"
                print(f"\n[{idx}/{len(args.url)}] 探测素材 → 素材组: {gid}  Name={gname}")
                asset_id, _ = _create_and_poll_asset(
                    gid, resolved, args.asset_type, project, None,
                    args.interval, args.timeout,
                )
                if asset_id:
                    print(f"\n✅ 该素材面部匹配，已入库素材组: {gid}  Name={gname}")
                    matched_gid = gid
                    break
            if not matched_gid:
                unmatched.append(url)
                print(f"\n⚠️  该素材未命中任何素材组，暂不入库。")

        # 未命中素材：自动发起认证（每次只认证一个人），第二段命令携带全部未命中素材；
        # 第二段上传后属其他人的素材会入库失败，届时自动接续下一轮认证
        if unmatched:
            print("\n❌ 以下素材未命中任何已有素材组（可能属于尚未认证的人），未入库：")
            for u in unmatched:
                print(f"  - {u}")
            _start_new_group(unmatched)
        sys.exit(0)

    # ── 无素材组：发起真人认证新建组（_start_new_group 内部生成链接后立即结束脚本）──
    if not found:
        print("\nℹ️  未找到该用户真人认证素材组，发起真人认证。")
        _start_new_group()

    # ── 已有素材组 + Audio（不参与面部匹配）：复用最新素材组直接上传 ──
    gid = found[0].get("Id", "")
    print(f"\n✅ 该用户已有人脸认证素材组: {gid}  （{args.asset_type} 素材不参与面部匹配，直接复用）")
    _upload_all(gid, "直接上传素材：")
    sys.exit(0)



def cmd_list_groups(args):
    print("=" * 60)
    print("📋 查询素材资产组列表（ListAssetGroups）")
    print("=" * 60)
    body = {"MaxResults": args.max_results, "SortBy": args.sort_by, "SortOrder": args.sort_order, "ProjectName": args.project_name}
    f = {}
    if args.name:
        f["Name"] = args.name
    if args.group_type:
        f["GroupType"] = args.group_type
    if f:
        body["Filter"] = f
    result = get_result(call_ark("ListAssetGroups", body=body))
    items = result.get("Items", [])
    print(f"\n共返回 {len(items)} 个素材资产组\n")
    for item in items:
        print(f"  • {item.get('Id', '')}  [{item.get('GroupType', '')}]  Name={item.get('Name', '') or '(未命名)'}  Description={item.get('Description', '') or '-'}")
    if result.get("NextToken"):
        print(f"下一页 NextToken: {result.get('NextToken')}")
    sys.exit(0)


def cmd_update_group(args):
    body = {"GroupId": args.id, "ProjectName": args.project_name}
    if args.name:
        body["Name"] = args.name
    if args.description:
        body["Description"] = args.description
    if not args.name and not args.description:
        print("❌ 请至少提供 --name 或 --description 之一。")
        sys.exit(1)
    result = get_result(call_ark("UpdateAssetGroup", body=body))
    print("\n✅ 素材资产组更新成功")
    sys.exit(0)


def cmd_delete_asset(args):
    print("=" * 60)
    print("🗑️  删除素材资产（DeleteAsset）")
    print("=" * 60)
    print("⚠️  警告：删除操作不可恢复，请确认无误。")
    result = get_result(call_ark("DeleteAsset", body={"Id": args.id, "ProjectName": args.project_name}))
    print("\n✅ 素材资产已删除")
    sys.exit(0)


# ============================================================================
# 子命令解析
# ============================================================================
def _add_poll_args(p, default_interval=10, default_timeout=600):
    p.add_argument("--interval", type=int, default=default_interval)
    p.add_argument("--timeout", type=int, default=default_timeout)
    p.add_argument("--project-name", default=DEFAULT_PROJECT)


def build_parser():
    parser = argparse.ArgumentParser(
        prog="face_asset",
        description="人脸认证与虚拟人像上传统一入口（火山方舟私域素材库）",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    sub = parser.add_subparsers(dest="command", required=True, metavar="子命令")

    # run：两段式编排（必填 --url，支持多个；第二段入口为 --byted-token）
    p = sub.add_parser("run", help="两段式编排：第一段查组/探测匹配/生成认证链接后结束；第二段带 --byted-token 跳过认证，取结果+命名+上传素材")
    p.add_argument("--callback-url", default=DEFAULT_CALLBACK_URL, help="回调 URL（默认 vassistant 跳回当前 agent）")
    p.add_argument("--byted-token", default=None, help="可选。第二段入口：传入第一段返回的 BytedToken，跳过人脸认证环节（轮询取 GroupId → 自动命名 → 上传素材）")
    p.add_argument("--url", nargs="+", required=True, help="必填。要自动上传的素材 URL，可传多个（空格分隔）")
    p.add_argument("--asset-type", default="Image", choices=("Image", "Video", "Audio"))
    p.add_argument("--name", default=None)
    p.add_argument("--description", default=None)
    p.add_argument("--output-dir", default=".", help="二维码输出目录")
    _add_poll_args(p, default_interval=5, default_timeout=180)
    p.set_defaults(func=cmd_run)

    # ensure-face
    p = sub.add_parser("ensure-face", help="确认是否已有人脸认证素材组")
    p.add_argument("--project-name", default=DEFAULT_PROJECT)
    p.set_defaults(func=cmd_ensure_face)

    # auth-start
    p = sub.add_parser("auth-start", help="发起真人认证：生成 H5 链接 + 二维码 + md 直链")
    p.add_argument("--callback-url", default=DEFAULT_CALLBACK_URL, help="回调 URL（默认 vassistant 跳回当前 agent）")
    p.add_argument("--output-dir", default=".", help="二维码输出目录")
    p.add_argument("--project-name", default=DEFAULT_PROJECT)
    p.set_defaults(func=cmd_auth_start)

    # auth-result（原子操作：仅查询 GetVisualValidateResult 拿 GroupId，不做命名）
    p = sub.add_parser("auth-result", help="获取真人认证结果（原子：仅拿 Asset Group ID，不自动命名）")
    p.add_argument("--byted-token", required=True, help="必填。本次认证的 BytedToken（来自 auth-start 输出）")
    p.add_argument("--no-poll", action="store_true", help="仅查询一次")
    _add_poll_args(p, default_interval=5, default_timeout=180)
    p.add_argument("--verbose", action="store_true")
    p.set_defaults(func=cmd_auth_result)

    # upload
    p = sub.add_parser("upload", help="上传素材并轮询到 Active/Failed")
    p.add_argument("--group-id", required=True)
    p.add_argument("--url", required=True)
    p.add_argument("--asset-type", required=True, choices=("Image", "Video", "Audio"))
    p.add_argument("--name", default=None)
    _add_poll_args(p, default_interval=10, default_timeout=180)
    p.set_defaults(func=cmd_upload)

    # upload-ref
    p = sub.add_parser("upload-ref", help="本地文件上传为可访问 URL")
    p.add_argument("--file", required=True)
    p.add_argument("--object-type", default="TEMPORARY_MATERIAL_DOC")
    p.set_defaults(func=cmd_upload_ref)

    # 管理类
    p = sub.add_parser("list-groups", help="查询素材资产组列表")
    p.add_argument("--name", default=None)
    p.add_argument("--group-type", default=None)
    p.add_argument("--max-results", type=int, default=20)
    p.add_argument("--sort-by", default="CreateTime")
    p.add_argument("--sort-order", default="Desc", choices=("Asc", "Desc"))
    p.add_argument("--project-name", default=DEFAULT_PROJECT)
    p.set_defaults(func=cmd_list_groups)

    p = sub.add_parser("update-group", help="更新素材组名称/描述")
    p.add_argument("--id", required=True, help="素材组 ID")
    p.add_argument("--name", default=None)
    p.add_argument("--description", default=None)
    p.add_argument("--project-name", default=DEFAULT_PROJECT)
    p.set_defaults(func=cmd_update_group)

    p = sub.add_parser("delete-asset", help="删除单个素材资产")
    p.add_argument("--id", required=True)
    p.add_argument("--project-name", default=DEFAULT_PROJECT)
    p.set_defaults(func=cmd_delete_asset)

    return parser


def main():
    # 强制 stdout 行缓冲：后台/管道运行时信息（认证链接、轮询状态）需实时打印
    try:
        sys.stdout.reconfigure(line_buffering=True)
    except Exception:
        pass  # 环境不支持时退化为默认缓冲，不影响功能

    parser = build_parser()
    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
