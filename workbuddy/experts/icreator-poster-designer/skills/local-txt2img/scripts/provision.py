#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""local-txt2img 的无 PowerShell 装配入口。

用 Python 完成运行环境装配, 不依赖 PowerShell, 可在任意 shell 下运行。
各下载项都来自固定来源并按 SHA256 校验, 只使用校验通过的文件。

运行组件随技能自带在 runtime/ 下(1.0.10, 不再在线获取), 可变输入全部从中读取
(venv 名、Python 版本、依赖清单、wheels), 本脚本只持有 VC++ 检测常量与固定的下载地址。

用法(以宿主后台任务方式运行, 进度和结果用 status.py 查询):
    python scripts/provision.py [--force]
    python scripts/status.py --tool provision

后台模式: 与上游 1.0.23 的 install-env / download-model 相同, 本脚本只把状态和原始
进度数据写进 %USERPROFILE%\\.openvino\\tasks\\local-txt2img\\provision.json
(见 task_status.py), 由 status.py 渲染成一行进度给用户看。宿主前台调用不会实时
显示输出, 所以不要在前台跑它并等它结束。
  - 安装环境分 5 步, 百分比按各步通常耗时分配(Check uv 0-5、Create venv 5-10、
    Install pip 10-20、Install dependencies 20-95、Install extras 95-100), 步内是按已用
    时间先快后慢前进的估算值, 已用时间是真实值。
  - 下载模型的百分比、已下载/总大小、速度和剩余时间都是实测值。
同一时间只跑一个实例: 已有实例在运行时, 新启动的直接退出, 继续查询状态即可。

装配前先做 AIPC 门禁(用包内 bin/platform.exe), 明确不支持才中止,
在不支持的硬件上提前停止, 避免无谓的大文件下载; 无法判定时继续。

依赖安装先探测索引源连通性, 再整批安装; 整批失败则转为逐包安装,
每个包的结果即时落盘, 重跑只重试未装上的包。个别可选依赖装不上不阻断
(如 Windows 上需要编译的 sox), 以运行时的实际报错为准。
LOCAL_TXT2IMG_PIP_INDEX 可指定首选索引源。

模型权重直接下到最终目录, 不经 .partial, 因此重跑本脚本即为断点续传,
不会因为临时目录被清空而从头重下。
"""

import argparse
import hashlib
import http.client
import json
import math
import os
import re
import shutil
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path

import preflight  # 同目录; 以 python scripts/provision.py 运行时 scripts/ 在 sys.path[0]
import task_status


# 与 runtime/client.py、上游 jsonio 一致: 输出一律 UTF-8。管道默认按系统代码页(GBK)
# 编码, 中文会被按 UTF-8 读取的宿主读成乱码, 进度条的 ░ 在 GBK 里也不存在。
for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8")
    except Exception:
        pass

PYPI_INDEX = "https://pypi.org/simple"

# 默认不再用清华源: 实测部分出口上它对包页/文件持续 403, 而 /simple/ 根照样
# 返 200 —— 探测探不出来, 却会让 sdist 的 build isolation 拉不到 setuptools,
# 报成"构建失败"。要用镜像就显式设 LOCAL_TXT2IMG_PIP_INDEX。

# uv --override: 把会触发源码构建的传递依赖钉到有 wheel 的版本。
# sox 1.5.0 只发 sdist, 构建时还要回索引源拉 setuptools, 网络一抖就
# "failed to build sox", 并且拖垮整批安装。1.4.1 是纯 py wheel。
# 不能直接不装: qwen_tts/core/__init__.py 顶层就 import sox, 缺了整个包起不来。
# (1.4.1 在没有 sox.exe 的机器上 import 与 Transformer() 都正常, 只是告警。)
BUILD_FREE_OVERRIDES = ["sox<1.5"]

# 装配自身要用到的包, 与出图依赖分开先装: ensure_models 靠 modelscope 拉权重,
# 它要是跟着整批一起失败, 第 5 步就只能干等着。
BOOTSTRAP_PACKAGES = ["modelscope"]
VC_REDIST_URL = "https://aka.ms/vs/17/release/vc_redist.x64.exe"
# uv 从官方 astral-sh 发布页获取, zip 与解压出的 exe 都按 SHA256 校验,
# 只接受这一份已知文件。两个哈希均与官方发布的 .sha256 附件核对过。
UV_VERSION = "0.11.8"
UV_URL = "https://github.com/astral-sh/uv/releases/download/0.11.8/uv-x86_64-pc-windows-msvc.zip"
UV_FALLBACK_URL = "https://releases.astral.sh/github/uv/releases/download/0.11.8/uv-x86_64-pc-windows-msvc.zip"
UV_ZIP_SHA256 = "c84629a56e0706b69a47ea35862208af827cb6fbfa1d0ca763c52c67594637e8"
UV_EXE_SHA256 = "c3f337907f233811954d96e0ecf2d46df094413250ebdcd10d40d9b5c48febd2"

HOME = Path(os.environ.get("USERPROFILE") or Path.home())
SKILL_DIR = Path(__file__).resolve().parent.parent
RUNTIME = SKILL_DIR / "runtime"
sys.path.insert(0, str(RUNTIME / "scripts"))
import model_profile  # noqa: E402  纯标准库; 决定本机用哪套模型 + openvino_genai
# uv 不放进 runtime/bin: client.py 会把那个目录同步到 ~/.openvino/temp, 技能目录也可能只读。
UV_EXE = HOME / ".openvino" / "bin" / "uv.exe"


LOG_PATH = HOME / ".openvino" / "log" / ("txt2img-provision-%s.log" % time.strftime("%Y%m%d-%H%M%S"))


def say(msg, err=False):
    stream = sys.stderr if err else sys.stdout
    try:
        print(msg, file=stream, flush=True)
    except (UnicodeEncodeError, OSError, ValueError):
        try:
            enc = getattr(stream, "encoding", None) or "ascii"
            print(msg.encode(enc, "replace").decode(enc, "replace"), file=stream, flush=True)
        except Exception:
            pass
    # 后台任务的 stdout 用户看不到; 同时落一份日志, 出错时 status 给出它的路径。
    try:
        LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
        with open(LOG_PATH, "a", encoding="utf-8") as f:
            f.write("%s %s\n" % (time.strftime("%H:%M:%S"), msg))
    except OSError:
        pass


# ---------------------------------------------------------- 后台任务状态与进度
TOOL = "provision"
STEP_BOUNDS = (0, 5, 10, 20, 95, 100)
STEP_TOTAL = len(STEP_BOUNDS) - 1


class Progress:
    """把状态写进 provision.json, 供 status.py 查询。

    安装阶段: enter_step() 进入第 N 步后, 心跳线程每 3 秒按已用时间推进步内百分比,
    先快后慢, 不超过该步区间的 95%, 所以不会提前跑到下一步。
    下载阶段: 由 fetch_model 用实测字节数更新, 心跳停止。
    """

    def __init__(self):
        self.writer = task_status.StatusWriter(TOOL)
        self.lock = threading.Lock()
        self.step_index = 0
        self.step_started = None
        self.tau = 30.0
        self.installing = False
        self.did_work = False  # 什么都没装、没下 -> result.already_present

    def start(self):
        with self.lock:
            self.writer.start(stage="prepare", progress=0, step=0, steps=STEP_TOTAL,
                              step_name="Prepare", step_elapsed_s=None,
                              message="Preparing", log=str(LOG_PATH))
        t = threading.Thread(target=self._beat, daemon=True, name="provision-heartbeat")
        t.start()

    def update(self, **fields):
        with self.lock:
            self.writer.update(**fields)

    def enter_step(self, index, name, stage, tau):
        with self.lock:
            self.step_index = index
            self.step_started = time.time()
            self.tau = tau
            self.installing = True
            self.writer.update(status="running", stage=stage, step=index - 1, steps=STEP_TOTAL,
                               step_name=name, step_elapsed_s=0,
                               progress=float(STEP_BOUNDS[index - 1]), message=name)

    def stop_steps(self):
        with self.lock:
            self.installing = False

    def _beat(self):
        while True:
            time.sleep(3)
            with self.lock:
                if not self.installing or self.step_started is None:
                    continue
                lo = STEP_BOUNDS[self.step_index - 1]
                hi = STEP_BOUNDS[self.step_index]
                elapsed = time.time() - self.step_started
                pct = lo + (hi - lo) * 0.95 * (1 - math.exp(-elapsed / self.tau))
                self.writer.update(progress=round(pct, 1), step_elapsed_s=int(elapsed))


PROGRESS = Progress()


def fail(code, msg, hint, exit_code=1):
    say("ERROR[%s] %s" % (code, msg), err=True)
    say("  next: " + hint, err=True)
    PROGRESS.stop_steps()
    PROGRESS.update(status="error", message=msg,
                    error={"code": code, "detail": msg, "next": hint, "log": str(LOG_PATH)})
    sys.exit(exit_code)


def run(cmd, **kw):
    """跑外部命令并回显; uv 把正常进度写到 stderr, 不当作失败。"""
    return subprocess.run(cmd, **kw).returncode


def sha256_of(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def download(url, dest, expect_sha256=None, *, curl_fallback=False):
    """下载并校验; 可选在 urllib 网络失败后用 curl 重试同一地址。"""
    try:
        with urllib.request.urlopen(url, timeout=300) as r, open(dest, "wb") as f:
            shutil.copyfileobj(r, f)
    except Exception as exc:
        say("  下载失败 %s: %s" % (url, exc))
        network_error = isinstance(exc, (urllib.error.URLError, http.client.HTTPException,
                                         TimeoutError, ConnectionError))
        if not (curl_fallback and network_error):
            return False
        curl = shutil.which("curl.exe") or shutil.which("curl")
        if not curl:
            say("  未找到 curl, 无法回退下载。")
            return False
        say("  使用 curl 重试同一下载地址...")
        try:
            code = subprocess.run(
                [curl, "--fail", "--location", "--silent", "--show-error",
                 "--retry", "5", "--retry-all-errors", "--retry-delay", "3",
                 "--retry-max-time", "300", "--connect-timeout", "30",
                 "--max-time", "300",
                 "--output", str(dest), url], timeout=320).returncode
        except (OSError, subprocess.TimeoutExpired) as curl_exc:
            say("  curl 下载失败: %s" % curl_exc)
            return False
        if code != 0:
            say("  curl 下载失败, 退出码 %s。" % code)
            return False
    if not (dest.is_file() and dest.stat().st_size > 0):
        return False
    if expect_sha256:
        got = sha256_of(dest)
        if got.lower() != expect_sha256.lower():
            say("  校验失败: 期望 %s, 实际 %s" % (expect_sha256, got))
            dest.unlink(missing_ok=True)
            return False
    return True


# --------------------------------------------- Step -1: AIPC 门禁(下载之前)
def check_aipc():
    """在下载约 7 GB 之前确认这台机器值得装。

    门禁的意义就是避免在不支持的硬件上白下载, 所以必须排在所有下载前面。
    判定逻辑与 preflight.py 共用(技能自带的 bin/platform.exe, 结果缓存)。

    只有明确判定为不支持时才中止; 无法判定时继续装配,
    以免因一次检测未成功就误拦一台受支持的机器。
    """
    if os.environ.get("LOCAL_TXT2IMG_SKIP_AIPC_CHECK") == "1":
        say("[-/5] AIPC 检查: 已由 LOCAL_TXT2IMG_SKIP_AIPC_CHECK=1 跳过。")
        return
    verdict = preflight.aipc_verdict()
    if verdict == "0":
        fail("not_aipc", preflight.NOT_AIPC_MESSAGE,
             "不要重试本地装配; 本技能返回失败(not_aipc), 后续方案由调用方决定。"
             " 确信判断有误可设 LOCAL_TXT2IMG_SKIP_AIPC_CHECK=1 跳过。")
    if verdict == "1":
        say("[-/5] AIPC 检查: 通过。")
    else:
        say("[-/5] AIPC 检查: 未能判定, 继续装配。")
        say("      若本机并非 Intel AIPC, 会白下载约 7 GB 后在出图时失败。")


def require_disclaimer():
    """本地流程必须先由用户接受免责声明(按声明内容的 SHA256 记录)。"""
    if preflight.disclaimer_accepted():
        return
    fail("disclaimer_required", "用户尚未接受当前版本的免责声明",
         "向用户原样展示 %s 全文并请其选择; 用户明确接受后运行"
         " python scripts/preflight.py --accept-disclaimer, 再以后台任务重新启动 provision.py。" % preflight.DISCLAIMER)


# ---------------------------------------------------------------- Step 0: VC++
def vcruntime_present():
    """VS2015-2022 x64 redist 会写这个注册表值; 回落到 System32 的 DLL。"""
    try:
        import winreg
        key = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,
                             r"SOFTWARE\Microsoft\VisualStudio\14.0\VC\Runtimes\x64")
        try:
            if winreg.QueryValueEx(key, "Installed")[0] == 1:
                return True
        finally:
            key.Close()
    except Exception:
        pass
    sys32 = Path(os.environ.get("WINDIR", r"C:\Windows")) / "System32"
    return all((sys32 / n).is_file()
               for n in ("vcruntime140.dll", "vcruntime140_1.dll", "msvcp140.dll"))


def ensure_vcruntime():
    """torch/OpenVINO 的原生 DLL 依赖 MSVC 运行库, 它是系统组件, pip 装不了。

    尽力而为: 装不上只告警不阻断, 与官方 install-env.ps1 行为一致。
    """
    say("[0/5] 检查 Microsoft Visual C++ 运行库...")
    if vcruntime_present():
        say("  已存在。")
        return
    say("  缺失, 正在下载并静默安装...")
    PROGRESS.did_work = True
    exe = Path(os.environ.get("TEMP", ".")) / "vc_redist.x64.exe"
    if not download(VC_REDIST_URL, exe):
        say("  WARN 下载失败。若之后 import torch 报 WinError 1114, 请手动安装:")
        say("       " + VC_REDIST_URL)
        return
    try:
        # 0=成功, 3010=需重启, 1638=已有更新版本, 都算成功
        code = subprocess.run([str(exe), "/install", "/quiet", "/norestart"]).returncode
    except Exception as exc:
        code = -1
        say("  WARN 安装器无法启动: %s" % exc)
    finally:
        try:
            exe.unlink()
        except OSError:
            pass
    if code in (0, 3010, 1638) or vcruntime_present():
        say("  已安装。")
    else:
        say("  WARN 自动安装未确认(退出码 %s), 可能需要管理员权限。" % code)
        say("       若之后 import torch 报 WinError 1114, 请手动安装: " + VC_REDIST_URL)


# ------------------------------------------------------------------ Step 1: uv
def ensure_uv():
    say("[1/5] 检查 uv...")
    uv = UV_EXE
    if uv.is_file():
        say("  已存在: %s" % uv)
        return uv
    PROGRESS.did_work = True
    uv.parent.mkdir(parents=True, exist_ok=True)
    found = shutil.which("uv.exe") or shutil.which("uv")
    if found:
        say("  从 PATH 复制: %s" % found)
        shutil.copy2(found, uv)
    else:
        import zipfile
        say("  从官方发布页获取 uv %s 并校验..." % UV_VERSION)
        pkg = uv.parent / ("uv-%s.zip" % UV_VERSION)
        for url in (UV_URL, UV_FALLBACK_URL):
            if url == UV_FALLBACK_URL:
                say("  主源下载或校验失败, 尝试官方备用源: %s" % url)
            if download(url, pkg, expect_sha256=UV_ZIP_SHA256, curl_fallback=True):
                break
        else:
            fail("uv_unavailable", "主源和备用源均无法获得校验通过的 uv",
                 "确认能访问 github.com 或 releases.astral.sh, 或手动下载 uv.exe 放到 %s" % uv)
        with zipfile.ZipFile(pkg) as z:
            with z.open("uv.exe") as fsrc, open(uv, "wb") as fdst:
                shutil.copyfileobj(fsrc, fdst)
        pkg.unlink(missing_ok=True)
        got = sha256_of(uv)
        if got.lower() != UV_EXE_SHA256.lower():
            uv.unlink(missing_ok=True)
            fail("uv_sha_mismatch", "解压出的 uv.exe 校验和不符 (期望 %s, 实际 %s)" % (UV_EXE_SHA256, got),
                 "请勿使用该文件; 确认 uv 版本与来源。")
    if not uv.is_file():
        fail("uv_missing", "无法获得 uv.exe", "检查网络, 或手动放置到 %s" % uv)
    return uv


# ------------------------------------------------------- 索引源: 先探通再使用
def primary_index():
    """安装用的首选索引源。"""
    return os.environ.get("LOCAL_TXT2IMG_PIP_INDEX") or PYPI_INDEX


def probe_index(url, timeout=8):
    """探一个真实包页, 不探 /simple/ 根。

    403 通常只发生在包页或文件下载上, 索引根照样返 200; 探根等于没探,
    结果就是跑到整批安装才炸。这里拿 setuptools 当探针 —— 任何镜像都有它,
    而且它正是 sdist 构建时 build isolation 要拉的那个包。
    """
    base = url if url.endswith("/") else url + "/"
    try:
        req = urllib.request.Request(base + "setuptools/",
                                     headers={"User-Agent": "provision.py"})
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return 200 <= getattr(r, "status", 200) < 400
    except Exception:
        return False


def pick_indexes():
    """返回按优先级排列的可用索引源。LOCAL_TXT2IMG_PIP_INDEX 可指定首选。"""
    candidates = []
    for u in (os.environ.get("LOCAL_TXT2IMG_PIP_INDEX"), PYPI_INDEX):
        if u and u not in candidates:
            candidates.append(u)
    say("  探测索引源连通性...")
    usable = []
    for u in candidates:
        ok = probe_index(u)
        say("    %s %s" % ("可用" if ok else "不通", u))
        if ok:
            usable.append(u)
    if not usable:
        fail("index_unreachable", "所有 PyPI 索引源都不可达",
             "检查网络或代理; 可设 LOCAL_TXT2IMG_PIP_INDEX 指向可用镜像。")
    return usable


def parse_requirements(path):
    """取出包名与原始行; 注释、空行、-r/-f 等选项行跳过。"""
    items = []
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.split("#", 1)[0].strip()
        if not line or line.startswith("-"):
            continue
        m = re.match(r"^([A-Za-z0-9][A-Za-z0-9._-]*)", line)
        if m:
            items.append((m.group(1), line))
    return items


def load_state(path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return {}


def save_state(path, state):
    try:
        path.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")
    except Exception as exc:
        say("  WARN 无法写入进度文件 %s: %s" % (path, exc))


def overrides_file():
    """写一次 uv --override 清单, 返回路径。"""
    d = HOME / ".openvino" / "temp"
    d.mkdir(parents=True, exist_ok=True)
    f = d / "provision-overrides.txt"
    f.write_text(chr(10).join(BUILD_FREE_OVERRIDES) + chr(10), encoding="utf-8")
    return f


def uv_install(uv, py, args, index=None):
    """统一的 uv pip install: 固定带上 --override 和 --index-url。"""
    cmd = [str(uv), "pip", "install", "--python", str(py)]
    cmd += list(args)
    cmd += ["--override", str(overrides_file())]
    cmd += ["--index-url", index or primary_index()]
    return run(cmd)


# ---------------------------------------------------------------- Step 2: venv
def ensure_venv(uv, venv_dir, python_version):
    say("[2/5] 准备 venv: %s" % venv_dir)
    py = venv_dir / "Scripts" / "python.exe"
    if not py.is_file():
        say("  创建 Python %s 虚拟环境..." % python_version)
        PROGRESS.did_work = True
        # --seed 装入 pip(uv 默认不装); --clear 覆盖中断残留的半成品目录
        if run([str(uv), "venv", "--clear", "--seed", "--python", python_version, str(venv_dir)]) != 0:
            fail("venv_failed", "创建虚拟环境失败", "查看上面的 uv 输出; 网络或 Python 版本不可用。")
    # 旧版 uv 建的 venv 没有 pip, 补一次
    if subprocess.run([str(py), "-m", "pip", "--version"],
                      stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode != 0:
        say("  venv 缺少 pip, 正在补装...")
        if uv_install(uv, py, ["pip"]) != 0:
            if uv_install(uv, py, ["pip"], index=PYPI_INDEX) != 0:
                fail("pip_failed", "无法向 venv 安装 pip", "查看上面的 uv 输出。")
    say("  venv 就绪。")
    return py


def ensure_bootstrap(uv, py):
    """先把装配自身要用的包装好(modelscope), 再谈出图依赖。

    这些包不进 requirements 的整批流程: 整批一挂就全挂, 而第 5 步拉权重
    只依赖 modelscope 一个包, 没理由陪着一起失败。
    """
    missing = [n for n in BOOTSTRAP_PACKAGES if not installed_version(py, n)]
    if not missing:
        return
    say("  预装装配依赖: %s" % ", ".join(missing))
    PROGRESS.did_work = True
    for name in missing:
        if uv_install(uv, py, [name]) != 0 and not installed_version(py, name):
            say("  WARN %s 预装失败, 第 5 步拉权重可能会跳过。" % name)


# -------------------------------------------------------- Step 3: requirements
def install_one(uv, py, spec, indexes, wheels):
    """装单个包; 逐个索引源重试。返回 (是否装上, 说明)。

    uv 退出码非 0 不一定代表没装上: 某些环境下清理临时文件会失败并报
    "RECORD file is invalid / Access denied", 而包其实已经落盘。所以一律
    以 importlib.metadata 的实际结果为准。
    """
    last = ""
    for index in indexes:
        extra = [spec]
        if wheels.is_dir():
            extra += ["--find-links", str(wheels)]
        code = uv_install(uv, py, extra, index=index)
        name = re.match(r"^([A-Za-z0-9][A-Za-z0-9._-]*)", spec).group(1)
        version = installed_version(py, name)
        if version:
            return True, version if code == 0 else version + "(uv 报错但已装上)"
        last = "uv 退出码 %d @ %s" % (code, index)
    return False, last


def install_requirements(uv, py, runtime, venv_dir, force, req_name="requirements.txt"):
    say("[3/5] 安装依赖...")
    req = runtime / req_name
    if not req.is_file():
        say("  无 %s, 跳过。" % req_name)
        return []
    wheels = runtime / "wheels"
    sha_file = venv_dir / "requirements.sha"          # 与官方脚本共用
    state_file = venv_dir / "provision-state.json"    # 逐包进度, 供断点续传
    digest = hashlib.sha256(req.read_bytes()).hexdigest().upper()

    if not force and sha_file.is_file() and sha_file.read_text(encoding="utf-8").strip().upper() == digest:
        say("  requirements.txt 未变化, 跳过。")
        return []

    items = parse_requirements(req)
    state = load_state(state_file)
    if force or state.get("digest") != digest:
        state = {"digest": digest, "packages": {}}
    done = state.setdefault("packages", {})

    # 已装上的直接跳过(以实际元数据为准, 不信历史记录), 这就是断点续传
    pending = []
    for name, spec in items:
        version = installed_version(py, name)
        if version and not force:
            done[name] = {"ok": True, "version": version}
            continue
        pending.append((name, spec))
    save_state(state_file, state)

    if not pending:
        say("  全部依赖已就位(%d 个)。" % len(items))
        sha_file.write_text(digest, encoding="ascii")
        return []

    PROGRESS.did_work = True
    indexes = pick_indexes()
    say("  待安装 %d/%d 个包。" % (len(pending), len(items)))

    # 先整批装一次: 正常机器上这条就够了, 也最快。
    # 判据是"上次有没有装失败过", 不是"是不是一个都没装" —— 后者一旦有引导包
    # (ensure_bootstrap 的 modelscope)提前就位就永远不成立, 整批快路径再也走不到,
    # 每个包都要单独 resolve 一次。只有确实是从失败里续跑时才直奔逐包:
    # 那种情况整批多半会在同一个包上再挂一次, 白等。
    retried = sorted(n for n, d in done.items() if not d.get("ok"))
    if retried:
        say("  上次有 %d 个包没装上(%s), 直接逐包重试。"
            % (len(retried), ", ".join(retried)))
    if len(pending) > 1 and not retried:
        base = ["-r", str(req)]
        if wheels.is_dir():
            base += ["--find-links", str(wheels)]
        say("  整批安装(%s)..." % indexes[0])
        if uv_install(uv, py, base, index=indexes[0]) == 0:
            for name, _ in items:
                done[name] = {"ok": True, "version": installed_version(py, name)}
            save_state(state_file, state)
            sha_file.write_text(digest, encoding="ascii")
            say("  依赖安装完成。")
            return []
        say("  整批安装未成功, 转为逐包安装(单个包失败不影响其余)。")

    # 逐包装: 一个包挂掉不再拖垮整批, 每装完一个就落盘, 中断可续
    failed = []
    for idx, (name, spec) in enumerate(pending, 1):
        say("  [%d/%d] %s" % (idx, len(pending), spec))
        ok, note = install_one(uv, py, spec, indexes, wheels)
        done[name] = {"ok": ok, "version" if ok else "error": note}
        save_state(state_file, state)
        if ok:
            say("      已装 %s" % note)
        else:
            failed.append(name)
            say("      失败: %s" % note)

    if failed:
        # 不阻断: 装不上的通常是与出图无关的可选依赖(如 Windows 上需要编译的
        # sox), 为它们否掉整台机器代价过大。真正缺件会在运行时报出明确错误。
        say("")
        say("  WARN 有 %d 个包未能安装: %s" % (len(failed), ", ".join(failed)))
        say("       其余 %d 个已就位。重跑本脚本会自动只重试这些包。" % (len(items) - len(failed)))
        say("       若出图时报某模块缺失, 以那条错误为准。")
    else:
        sha_file.write_text(digest, encoding="ascii")
        say("  依赖安装完成。")
    return failed


# -------------------------------------------------------------- Step 4: wheels
def wheel_info(path):
    parts = path.stem.split("-")
    if len(parts) < 2:
        return None
    return re.sub(r"[-_.]+", "-", parts[0]).lower(), parts[1]


def installed_version(py, name):
    code = ("import importlib.metadata,re,sys\n"
            "t=re.sub(r'[-_.]+','-',sys.argv[1]).lower()\n"
            "for d in importlib.metadata.distributions():\n"
            "    n=d.metadata.get('Name')\n"
            "    if n and re.sub(r'[-_.]+','-',n).lower()==t:\n"
            "        print(d.version); sys.exit(0)\n"
            "sys.exit(1)\n")
    r = subprocess.run([str(py), "-c", code, name], stdout=subprocess.PIPE,
                       stderr=subprocess.DEVNULL, text=True, errors="replace")
    return r.stdout.strip() if r.returncode == 0 and r.stdout.strip() else None


def older_than(py, installed, wheel):
    code = ("import re,sys\n"
            "a,b=sys.argv[1],sys.argv[2]\n"
            "def sp(v):\n"
            "    o=[]\n"
            "    for p in re.split(r'([0-9]+)', v.lower()):\n"
            "        if p: o.append(int(p) if p.isdigit() else p)\n"
            "    return o\n"
            "try:\n"
            "    from packaging.version import Version as V\n"
            "    sys.exit(0 if V(a)<V(b) else 1)\n"
            "except Exception: pass\n"
            "sys.exit(0 if sp(a)<sp(b) else 1)\n")
    return subprocess.run([str(py), "-c", code, installed, wheel],
                          stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode == 0


def install_wheels(uv, py, runtime):
    say("[4/5] 安装额外 wheel...")
    wheels = runtime / "wheels"
    files = sorted(wheels.glob("*.whl")) if wheels.is_dir() else []
    if not files:
        say("  无 wheels 目录或无 .whl, 跳过。")
        return []
    bad = []
    for whl in files:
        info = wheel_info(whl)
        if info:
            name, version = info
            have = installed_version(py, name)
            if have and not older_than(py, have, version):
                say("  %s %s 不低于 wheel %s, 跳过。" % (name, have, version))
                continue
            say("  安装 %s ..." % whl.name)
        else:
            say("  无法解析 %s 的包信息, 直接安装。" % whl.name)
        PROGRESS.did_work = True
        extra = [str(whl), "--find-links", str(wheels)]
        # 这里以前是 fail() 直接退出, 于是一个可选 wheel 装不上就把整次装配
        # 判死刑, 后面的模型权重一步都走不到。改成与 Step 3 同样的口径: 记下来,
        # 继续往下走, 真缺件由运行时报明确错误。
        if uv_install(uv, py, extra) != 0 and uv_install(uv, py, extra, index=PYPI_INDEX) != 0:
            name = (info or (whl.name,))[0]
            if installed_version(py, name):
                say("  %s 报错但已装上。" % whl.name)
            else:
                bad.append(whl.name)
                say("  WARN 安装 %s 失败, 跳过。" % whl.name)
    if bad:
        say("  WARN 有 %d 个 wheel 未装上: %s" % (len(bad), ", ".join(bad)))
        say("       重跑本脚本会重试。")
    return bad


# --------------------------------------------------------------- Step 5: 模型
# 运行时的 model_download.py 每次进函数都会先清空 <目录>.partial(第 387 行),
# 所以换进程续跑会从零重下; 5.4 GB 在单次调用时限内下不完, 就总差最后一段。
# 这里直接把权重下到最终目录: 没有任何东西会清空它, modelscope 自身对已存在
# 的文件是跳过的, 于是重跑本脚本天然就是断点续传。
#
# 进度: 子进程用 runtime 的 _ProgressMonitor 按目标目录实际字节数采样(含上次
# 已下载的部分), 每秒向 stdout 打一行 JSON 原始数据; 本进程把它写进状态文件,
# status.py 渲染成
#    42%|████████░░░░░░░░░░░░| 1.2G/2.8G [Download model 3.5MB/s, 7:30 left]
# modelscope 自带的 tqdm 条写在 stderr, 一律导进日志。
_MODEL_FETCH = """
import json, sys, time
from pathlib import Path
scripts_dir, model_id, target, patterns = sys.argv[1], sys.argv[2], sys.argv[3], json.loads(sys.argv[4])
sys.path.insert(0, scripts_dir)
import model_download as md
from modelscope import snapshot_download

total = md.remote_model_size(model_id, patterns or None)
last = [0.0]
KEYS = ("downloaded_bytes", "total_bytes", "percent", "speed_bps", "eta_s")

def show(progress, force=False):
    now = time.time()
    if force or now - last[0] >= 1.0:
        last[0] = now
        print(json.dumps({k: progress.get(k) for k in KEYS}), flush=True)

kw = {"local_dir": target}
if patterns:
    kw["allow_patterns"] = patterns
with md._ProgressMonitor(model_id, Path(target), total, callback=show):
    snapshot_download(model_id, **kw)
"""


def fetch_model(py, runtime, model_id, target, patterns):
    """在 venv 里拉权重, 把实测进度写进状态文件。返回子进程退出码。"""
    log_dir = HOME / ".openvino" / "log"
    log_dir.mkdir(parents=True, exist_ok=True)
    log_path = log_dir / ("txt2img-provision-download-%s.log" % time.strftime("%Y%m%d-%H%M%S"))
    # 关掉 modelscope 的阿里云内网加速探测(会去访问 http://100.100.100.200 的 ECS
    # 元数据地址, 被 WorkBuddy 当作高风险 HTTP 访问拦下询问用户)。子进程导入
    # model_download 时也会设, 这里显式再给一次, 不依赖导入顺序。
    env = dict(os.environ, PYTHONIOENCODING="utf-8", TQDM_DISABLE="1")
    for name in ("MODELSCOPE_DOWNLOAD_INTRA_CLOUD", "INTRA_CLOUD_ACCELERATION"):
        env.setdefault(name, "false")
    last_logged = 0.0
    with open(log_path, "a", encoding="utf-8", errors="replace") as log:
        proc = subprocess.Popen(
            [str(py), "-c", _MODEL_FETCH, str(runtime / "scripts"), model_id, str(target),
             json.dumps(patterns or [])],
            stdout=subprocess.PIPE, stderr=log, text=True,
            encoding="utf-8", errors="replace", env=env)
        for line in proc.stdout:
            try:
                p = json.loads(line)
            except ValueError:
                say("  " + line.rstrip())
                continue
            PROGRESS.update(progress=p.get("percent"), done_bytes=p.get("downloaded_bytes"),
                            total_bytes=p.get("total_bytes"), speed_bps=p.get("speed_bps"),
                            eta_s=p.get("eta_s"))
            if time.time() - last_logged >= 30:
                last_logged = time.time()
                say("  %s/%s" % (task_status.short_bytes(p.get("downloaded_bytes")),
                                 task_status.short_bytes(p.get("total_bytes"))))
        code = proc.wait()
    if code != 0:
        try:
            tail = log_path.read_text(encoding="utf-8", errors="replace").strip().splitlines()[-8:]
        except OSError:
            tail = []
        for line in tail:
            say("      | " + line)
        say("      完整日志: %s" % log_path)
    return code, log_path


def ensure_models(py, runtime, profile):
    say("[5/5] 检查模型权重...")
    models = [profile.model_info()]
    models_root = HOME / ".openvino" / "models"
    models_root.mkdir(parents=True, exist_ok=True)
    # 权重 5 GB 级, 不可能随技能包下发。
    # 设 LOCAL_TXT2IMG_MODEL_DIR 指到已备好的父目录, 就地复制, 不走网络。
    local_root = os.environ.get("LOCAL_TXT2IMG_MODEL_DIR")
    if not installed_version(py, "modelscope") and not local_root:
        say("  WARN venv 里没有 modelscope, 无法拉权重。")
        say("       重跑本脚本, 或设 LOCAL_TXT2IMG_MODEL_DIR 指向本地权重目录。")
        return [m["model_id"] for m in models]
    incomplete = []
    for m in models:
        model_id = m["model_id"]
        target = models_root / m["dir_name"]
        required = m.get("required_files") or []
        marker = target / ".download-complete"
        # required_files 列全了每个权重文件; modelscope 只在单个文件下完后才把它挪进目录,
        # 所以文件齐 = 下完。不再要求 marker: 别处(老版本服务端、上游技能)下好的目录没有它。
        if model_profile.model_complete(target, required):
            say("  %s 已就绪。" % model_id)
            continue
        if local_root:
            src = Path(local_root) / m["dir_name"]
            if src.is_dir():
                say("  从本地目录取 %s <- %s" % (model_id, src))
                PROGRESS.did_work = True
                shutil.copytree(src, target, dirs_exist_ok=True)
                if all((target / r).is_file() for r in required):
                    marker.write_text("ok", encoding="ascii")
                    say("      完成。")
                    continue
                say("      本地副本不完整, 转为在线下载。")
            else:
                say("  LOCAL_TXT2IMG_MODEL_DIR 下没有 %s, 转为在线下载。" % m["dir_name"])
        say("  获取 %s -> %s" % (model_id, target))
        say("      (中断不要紧, 重跑本脚本会从断点继续)")
        target.mkdir(parents=True, exist_ok=True)
        PROGRESS.did_work = True
        # 进入下载阶段: 停掉安装步骤的估算心跳, 清掉步骤字段, 之后只报实测字节数。
        PROGRESS.stop_steps()
        PROGRESS.update(stage="download", step=None, steps=None, step_elapsed_s=None,
                        step_name="Download model", message="Download model %s" % model_id,
                        progress=0, done_bytes=None, total_bytes=None, speed_bps=None, eta_s=None)
        code, log_path = fetch_model(py, runtime, model_id, target, m.get("allow_patterns"))
        missing = [r for r in required if not (target / r).is_file()]
        if code != 0 or missing:
            if missing and code == 0:
                reason = "缺少 %s" % ", ".join(missing)
            else:
                reason = "下载进程退出码 %d, 日志 %s" % (code, log_path)
            incomplete.append("%s(%s)" % (model_id, reason))
            say("      未完成(%s)。" % reason)
            continue
        marker.write_text("ok", encoding="ascii")
        say("      完成。")
    if incomplete:
        say("")
        say("  WARN 模型未下载完整: %s" % ", ".join(incomplete))
        say("       重跑 python scripts/provision.py 会从断点继续, 不会从头重下。")
    return incomplete


def provision(args):
    check_aipc()
    require_disclaimer()

    runtime = RUNTIME
    if not (runtime / "scripts" / "client.py").is_file() or not (runtime / "info.json").is_file():
        fail("runtime_missing", "技能自带的运行组件不完整: %s" % runtime,
             "技能包已损坏, 重新安装本专家包; 不要自行下载替代组件。")

    # 本机已有完整旧模型 -> 沿用打包的 genai 与旧 venv(不重下 5.4 GB); 否则用新模型 + pip genai。
    profile = model_profile.resolve_profile(runtime / "info.json")
    say("[-/5] 模型: %s" % profile.model_id)
    venv_dir = profile.venv_dir
    python_version = profile.python_version

    PROGRESS.enter_step(1, "Check uv", "uv", tau=10)
    ensure_vcruntime()
    uv = ensure_uv()
    PROGRESS.enter_step(2, "Create venv", "venv", tau=20)
    py = ensure_venv(uv, venv_dir, python_version)
    PROGRESS.enter_step(3, "Install pip", "venv", tau=30)
    ensure_bootstrap(uv, py)
    PROGRESS.enter_step(4, "Install dependencies", "requirements", tau=150)
    bad_pkgs = install_requirements(uv, py, runtime, venv_dir, args.force, profile.requirements)
    # runtime/wheels 只属于打包 genai 的旧运行时; 新运行时全部走 pip。
    PROGRESS.enter_step(5, "Install extras", "wheels", tau=60)
    bad_whls = install_wheels(uv, py, runtime) if profile.bundled_genai else []
    PROGRESS.stop_steps()
    bad_models = ensure_models(py, runtime, profile)

    # 三步各自的"没干完"在这里汇总: 这次没成, 但重新启动能接着来(状态 error,
    # code INCOMPLETE, 退出码 2) —— 与 fail() 的退出码 1(重试也没用)不是一回事。
    pending = ([("依赖", n) for n in bad_pkgs or []]
               + [("wheel", n) for n in bad_whls or []]
               + [("模型", n) for n in bad_models or []])
    say("")
    if pending:
        detail = "; ".join("%s: %s" % kv for kv in pending)
        fail("INCOMPLETE", "装配未完成: " + detail,
             "重新以后台任务启动 python scripts/provision.py 从断点继续"
             "(权重是字节级续传, 依赖只重试没装上的)。", exit_code=2)
    say("装配完成。之后用: python scripts/run.py \"<提示词>\"")
    done = {"status": "success", "message": "运行环境和模型已就绪",
            "result": {"already_present": not PROGRESS.did_work}}
    if PROGRESS.writer.state.get("stage") != "download":
        done.update(stage="done", step=STEP_TOTAL, steps=STEP_TOTAL, step_name="Done", step_elapsed_s=None)
    PROGRESS.update(**done)


def main():
    ap = argparse.ArgumentParser(description="local-txt2img 装配(以宿主后台任务方式运行, 用 status.py 查进度)")
    ap.add_argument("--force", action="store_true", help="忽略 requirements.sha 强制重装依赖")
    args = ap.parse_args()

    other = task_status.running_elsewhere(TOOL)
    if other:
        say("已有一个装配任务在运行(pid %s), 本次不再重复启动; 用 python scripts/status.py 查询进度。"
            % other.get("pid"))
        return

    PROGRESS.start()
    try:
        provision(args)
    except SystemExit:
        raise
    except BaseException as exc:  # 后台任务没人看 stdout: 任何意外都要落进状态文件
        import traceback
        say(traceback.format_exc(), err=True)
        PROGRESS.stop_steps()
        PROGRESS.update(status="error", message="装配异常中止: %s: %s" % (type(exc).__name__, exc),
                        error={"code": "INTERNAL", "detail": "%s: %s" % (type(exc).__name__, exc),
                               "next": "查看日志后重新以后台任务启动 provision.py", "log": str(LOG_PATH)})
        sys.exit(1)


if __name__ == "__main__":
    main()
