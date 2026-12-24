#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Unity 工程离线自检：不打开编辑器即可核对工程结构、资源引用与设计可追溯性。

设计要点：
  * 检查项插件化 —— 每个检查是注册表里的一条，可用 --only / --skip 选子集；
  * 单次遍历 —— Assets 只走一遍并缓存索引，文本资产只读一次供多个检查复用；
  * 退出码三分 —— 「项目有问题」「参数有问题」「工具自己有错」互不混淆；
  * 反幻觉 —— 不臆造 Unity 版本与包版本，无法判定的引用归类为待确认而非直接定论。

检查项：
  layout          工程根目录、必需目录与必需文件（建议目录仅告警）
  projectVersion  ProjectSettings/ProjectVersion.txt 版本字段
  manifest        Packages/manifest.json 依赖清单
  metaPairing     Assets 下资源与目录的元数据配对，以及孤儿元数据
  guidUnique      元数据 GUID 格式与唯一性
  scenes          磁盘场景是否写入构建列表
  buildSettings   构建列表是否引用了缺失或被禁用的场景
  asmdef          程序集定义合法性
  csharp          C# 编码、字面量闭合、括号配平
  danglingGuids   序列化资产是否引用了 Assets 中不存在的 GUID（悬空引用）
  absolutePaths   文本资产是否残留机器绝对路径
  traceability    工程对「设计冻结清单」的引用覆盖率与编号合法性
  compileLog      解析真实编译日志（--compile-log）
  dotnetBuild     调用 dotnet build 做真实编译（--dotnet-build）

退出码：
  0 全部通过
  1 发现问题（加 --fail-on-warn 时警告也算）
  2 参数、规格文件或环境问题
  3 脚本内部错误或自检失败

用法：
  python check_unity_project.py <unity-project-dir> [选项]
  python check_unity_project.py --scan-root <dir> [选项]
  python check_unity_project.py --selftest

常用选项：
  --spec spec.json            规格文件（规则可全部下沉到这里）
  --freeze design-freeze.json 设计冻结清单，用于可追溯性检查与阶段门禁
  --json report.json          输出 JSON 报告
  --only a,b / --skip a,b     只跑 / 跳过指定检查项
  --compile-log build.log     解析编译日志里的 error CS 与构建结果
  --dotnet-build              若存在解决方案且 dotnet 可用，做真实编译
  --emit-guid-allowlist f.json 导出未解析的 GUID，便于收敛白名单
  --scan-root <dir>           批量扫描根目录下的所有 Unity 工程
  --fail-on-warn              警告也计入失败（适合 CI）
  --version                   打印脚本版本
"""

import argparse
import hashlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import traceback
from contextlib import redirect_stdout

SCRIPT_VERSION = "1.1.0"

ERROR = "error"
WARN = "warn"
INFO = "info"

EXIT_OK = 0
EXIT_FINDINGS = 1
EXIT_USAGE = 2
EXIT_INTERNAL = 3

DEFAULT_SPEC = {
    "requiredDirs": [
        "Assets",
        "Assets/Scenes",
        "Assets/Scripts",
        "Assets/Art",
        "Assets/Audio",
        "Assets/Prefabs",
        "Assets/Settings",
        "Packages",
        "ProjectSettings",
    ],
    "recommendedDirs": [],
    "requiredFiles": [
        "ProjectSettings/ProjectVersion.txt",
        "Packages/manifest.json",
    ],
    "requireMetaForEveryAsset": True,
    "requireScenesInBuildSettings": True,
    "scanAbsolutePaths": True,
    "scanDanglingGuids": True,
    "danglingGuidLevel": "warn",
    "builtinGuidAllowlist": [],
    "extraGuidDirs": [],
    "requireFrozenDesign": False,
    "traceMarker": "@trace",
    "compileLogPath": "",
    "ignore": [],
}

SUB_CHECK_NAMES = ("metaOrphan", "guidFormat")

LIST_KEYS = ("requiredDirs", "recommendedDirs", "requiredFiles",
             "builtinGuidAllowlist", "extraGuidDirs")
BOOL_KEYS = ("requireMetaForEveryAsset", "requireScenesInBuildSettings",
             "scanAbsolutePaths", "scanDanglingGuids", "requireFrozenDesign")
STR_KEYS = ("danglingGuidLevel", "traceMarker", "compileLogPath")

GUID_DEF_RE = re.compile(r"^\s*guid:\s*([0-9a-fA-F]{32})\s*$", re.M)
GUID_REF_RE = re.compile(r"guid:\s*([0-9a-fA-F]{32})")
NON_ALLOWED_GUID_RE = re.compile(r"^[0-9a-fA-F]{32}$")

ABSOLUTE_PATH_PATTERNS = [
    re.compile(r"[A-Za-z]:\\Users\\"),
    re.compile(r"[A-Za-z]:/Users/"),
    re.compile(r"[A-Za-z]:\\\\Users\\\\"),
    re.compile(r"/Users/[A-Za-z0-9_.-]+/"),
    re.compile(r"/home/[A-Za-z0-9_.-]+/"),
]

TEXT_SCAN_EXTS = (
    ".cs", ".json", ".asmdef", ".asset", ".prefab", ".unity", ".mat",
    ".controller", ".anim", ".shader", ".txt", ".xml", ".yaml", ".yml",
)
DANGLE_SCAN_EXTS = (
    ".unity", ".prefab", ".asset", ".mat", ".controller", ".anim",
    ".playable", ".mixer", ".overridecontroller", ".preset",
)
TRACE_SCAN_EXTS = (".cs", ".json", ".asset", ".prefab", ".unity", ".txt")

CS_ERROR_RE = re.compile(r"error\s+(CS\d+)\s*:\s*(.*)$")
CS_WARN_RE = re.compile(r"warning\s+(CS\d+)\s*:\s*(.*)$")
BUILD_FAIL_RE = re.compile(r"Build completed with a result of 'Failed'|BuildFailedException|\*\* BUILD FAILED")

SCAN_SIZE_LIMIT = 4 * 1024 * 1024
SKIP_DIR_NAMES = {"Library", "Temp", "obj", "Obj", "Build", "Builds", "Logs", "UserSettings",
                  "node_modules", ".git", ".vs", ".idea", "PackageCache"}


# ------------------------------------------------------------------ 基础工具

def read_bytes(path):
    with io.open(path, "rb") as fh:
        return fh.read()


def read_text(path):
    """宽松读取：编码异常不抛错，用于非 JSON 的文本核对。"""
    return read_bytes(path).decode("utf-8-sig", errors="replace")


def try_read_bytes(path):
    """读取文件字节；IO 失败不抛异常，返回 (数据, 异常)。"""
    try:
        return read_bytes(path), None
    except OSError as exc:
        return None, exc


def rel(project_dir, path):
    return os.path.relpath(path, project_dir).replace("\\", "/")


def join_rel(project_dir, rel_path):
    return os.path.join(project_dir, rel_path.replace("/", os.sep))


def should_ignore_asset(name):
    """Unity 会忽略以点开头的文件/目录，以及以 ~ 结尾的文件/目录。"""
    return name.startswith(".") or name.endswith("~")


def glob_to_re(pattern):
    """把路径通配符转成正则：**/ 表示任意层级目录，** 表示任意字符，* 不跨目录。"""
    out = []
    i = 0
    n = len(pattern)
    while i < n:
        ch = pattern[i]
        if ch == "*":
            if pattern[i:i + 3] == "**/":
                out.append("(?:.*/)?")
                i += 3
                continue
            if pattern[i:i + 2] == "**":
                out.append(".*")
                i += 2
                continue
            out.append("[^/]*")
        elif ch == "?":
            out.append("[^/]")
        else:
            out.append(re.escape(ch))
        i += 1
    return re.compile("^" + "".join(out) + "$")


class Report(object):
    """收集检查结论。"""

    def __init__(self):
        self.items = []

    def add(self, level, check, message, path="", hint="", files=None):
        self.items.append({"level": level, "check": check, "message": message,
                           "path": path, "hint": hint,
                           "files": sorted(set(files)) if files else []})

    def error(self, check, message, path="", hint="", files=None):
        self.add(ERROR, check, message, path, hint, files)

    def warn(self, check, message, path="", hint="", files=None):
        self.add(WARN, check, message, path, hint, files)

    def info(self, check, message, path="", hint="", files=None):
        self.add(INFO, check, message, path, hint, files)

    def errors(self):
        return [i for i in self.items if i["level"] == ERROR]

    def warnings(self):
        return [i for i in self.items if i["level"] == WARN]

    def to_dict(self, project_dir):
        return {
            "projectDir": project_dir,
            "errorCount": len(self.errors()),
            "warningCount": len(self.warnings()),
            "items": self.items,
        }


class AssetIndex(object):
    """Assets 目录的一次性索引：避免多个检查各自全量遍历。"""

    def __init__(self, ctx):
        self.ctx = ctx
        self.project = ctx.project
        self.files = []
        self.dirs = []
        self.meta_paths = set()
        self.guid_owner = {}
        self.guid_of = {}
        self.malformed_meta = []
        self.scenes = []
        self.asmdefs = []
        self.cs_files = []
        self.build()

    def build(self):
        root = os.path.join(self.project, "Assets")
        if not os.path.isdir(root):
            return
        for dirpath, dirnames, filenames in os.walk(root):
            dirnames[:] = [d for d in dirnames if not should_ignore_asset(d)]
            for d in dirnames:
                self.dirs.append(rel(self.project, os.path.join(dirpath, d)))
            for f in filenames:
                if should_ignore_asset(f):
                    continue
                r = rel(self.project, os.path.join(dirpath, f))
                if f.endswith(".meta"):
                    self.meta_paths.add(r)
                    continue
                self.files.append(r)
                low = f.lower()
                if low.endswith(".unity"):
                    self.scenes.append(r)
                elif low.endswith(".asmdef"):
                    self.asmdefs.append(r)
                elif low.endswith(".cs"):
                    self.cs_files.append(r)
        for r in sorted(self.meta_paths):
            text, err = self.ctx.read(r)
            if text is None:
                # 读取失败或编码异常：不进入 GUID 池，由 readability 结论统一说明
                self.malformed_meta.append(r)
                continue
            m = GUID_DEF_RE.search(text)
            if not m:
                self.malformed_meta.append(r)
                continue
            owner = r[:-5] if r.endswith(".meta") else r
            g = m.group(1).lower()
            self.guid_owner.setdefault(g, []).append(owner)
            self.guid_of[owner] = g
        # 排序：os.walk 与 set 的遍历顺序不保证稳定，会让同一工程的结论顺序在多次运行间漂移，
        # 破坏「改前改后对照」与「可复现证据」。
        self.files.sort()
        self.dirs.sort()
        self.scenes.sort()
        self.asmdefs.sort()
        self.cs_files.sort()
        self.malformed_meta.sort()

    @property
    def asset_set(self):
        return set(self.files) | set(self.dirs)

    @property
    def duplicate_guids(self):
        return {g: o for g, o in self.guid_owner.items() if len(o) > 1}

    @property
    def guids(self):
        return set(self.guid_owner.keys())


class Context(object):
    """一次运行的全部状态：工程、规格、报告与各类缓存。"""

    def __init__(self, project_dir, spec, rep, options=None):
        self.project = project_dir
        self.spec = spec
        self.rep = rep
        self.options = options or {}
        self._index = None
        self._text_scan = None
        self._build_entries = None
        self._freeze = None
        self.guid_allowlist_written = None
        self.ignored = {}
        self._ignore_rules = None
        self.read_failures = {}

    @property
    def index(self):
        if self._index is None:
            self._index = AssetIndex(self)
        return self._index

    def note_read_failure(self, rel_path, exc):
        self.read_failures.setdefault(rel_path, str(exc))

    def read(self, rel_path, strict=True):
        """读取工程内文件：IO 失败不抛异常，返回 (文本, 错误说明)。

        读取失败会记入 read_failures，由 run_checks 结束后统一汇报——
        避免「某个文件没读到」被当成「这个文件没问题」。
        """
        raw, exc = try_read_bytes(join_rel(self.project, rel_path))
        if exc is not None:
            self.note_read_failure(rel_path, exc)
            return None, "读取失败: %s" % exc
        try:
            return raw.decode("utf-8-sig"), None
        except UnicodeDecodeError as e:
            if strict:
                return None, "不是合法 UTF-8（%s）" % e
            return raw.decode("utf-8-sig", errors="replace"), None

    def ignored_note(self, check):
        n = self.ignored.get(check, 0)
        return "（另有 %d 条按规格抑制）" % n if n else ""

    def ignore_rules(self):
        """编译抑制规则：具体检查项优先于通配 *。"""
        if self._ignore_rules is None:
            rules = []
            for rule in self.spec.get("ignore", []):
                rules.append((rule.get("check", "*"), glob_to_re(rule.get("path", ""))))
            rules.sort(key=lambda r: r[0] == "*")
            self._ignore_rules = rules
        return self._ignore_rules

    def is_ignored(self, check, rel_path):
        if not rel_path:
            return False
        for chk, pat in self.ignore_rules():
            if chk != "*" and chk != check:
                continue
            if pat.match(rel_path):
                return True
        return False

    def count_ignored(self, check, count):
        if count:
            self.ignored[check] = self.ignored.get(check, 0) + count

    def skip_if_ignored(self, check, rel_path):
        """整文件级检查用：该文件被抑制时返回 True。"""
        if self.is_ignored(check, rel_path):
            self.count_ignored(check, 1)
            return True
        return False

    def filter_paths(self, check, paths):
        """列表级检查用：先剔掉被抑制的路径，再交给检查项聚合。"""
        kept = []
        ignored = 0
        for p in paths:
            if self.is_ignored(check, p):
                ignored += 1
            else:
                kept.append(p)
        self.count_ignored(check, ignored)
        return kept

    def ignored_summary(self):
        if not self.ignored:
            return ""
        parts = ", ".join("%s×%d" % (k, self.ignored[k]) for k in sorted(self.ignored))
        return "已按规格抑制 %d 条结论: %s" % (sum(self.ignored.values()), parts)

    def text_scan(self):
        """一次读取全部候选文本资产，供绝对路径、悬空 GUID、追溯标记三处复用。"""
        if self._text_scan is not None:
            return self._text_scan
        spec = self.spec
        abs_hits = []
        guid_refs = {}
        trace_refs = {}
        skipped_big = []
        marker = str(spec.get("traceMarker") or "@trace")
        trace_re = re.compile(re.escape(marker) + r"[ \t]+([^\r\n#*]+)")
        for r in self.index.files:
            ext = os.path.splitext(r)[1].lower()
            need_abs = bool(spec.get("scanAbsolutePaths", True)) and ext in TEXT_SCAN_EXTS
            need_guid = bool(spec.get("scanDanglingGuids", True)) and ext in DANGLE_SCAN_EXTS
            need_trace = ext in TRACE_SCAN_EXTS
            if not (need_abs or need_guid or need_trace):
                continue
            full = join_rel(self.project, r)
            try:
                if os.path.getsize(full) > SCAN_SIZE_LIMIT:
                    skipped_big.append(r)
                    continue
            except OSError as exc:
                self.note_read_failure(r, exc)
                continue
            text, _err = self.read(r)
            if text is None:
                continue
            if need_abs:
                for pat in ABSOLUTE_PATH_PATTERNS:
                    if pat.search(text):
                        abs_hits.append(r)
                        break
            if need_guid:
                for g in GUID_REF_RE.findall(text):
                    guid_refs.setdefault(g.lower(), []).append(r)
            if need_trace:
                for chunk in trace_re.findall(text):
                    for token in re.split(r"[\s,;]+", chunk.strip()):
                        if re.fullmatch(r"[A-Za-z][A-Za-z0-9._\-]*", token):
                            trace_refs.setdefault(token, []).append(r)
        self._text_scan = {
            "absHits": abs_hits,
            "guidRefs": guid_refs,
            "traceRefs": trace_refs,
            "skippedBig": skipped_big,
        }
        return self._text_scan


# ------------------------------------------------------------------ 检查注册表

CHECKS = []


def register(name, summary):
    def deco(fn):
        CHECKS.append({"name": name, "fn": fn, "summary": summary})
        return fn
    return deco


def _unknown_check_message(unknown, names):
    extra = ""
    sub = [x for x in unknown if x in SUB_CHECK_NAMES]
    if sub:
        extra = ("；%s 是某个检查项产出的结论名，不能用于 --only / --skip，"
                 "但可以写进规格的抑制规则里" % ", ".join(sub))
    return "未知检查项: %s（可用: %s）%s" % (", ".join(unknown), ", ".join(names), extra)


def select_checks(only, skip, rep):
    names = [c["name"] for c in CHECKS]
    if only:
        want = [x.strip() for x in only.split(",") if x.strip()]
        unknown = [x for x in want if x not in names]
        if unknown:
            rep.error("cli", _unknown_check_message(unknown, names))
            return None
        return [c for c in CHECKS if c["name"] in want]
    if skip:
        drop = [x.strip() for x in skip.split(",") if x.strip()]
        unknown = [x for x in drop if x not in names]
        if unknown:
            rep.error("cli", _unknown_check_message(unknown, names))
            return None
        return [c for c in CHECKS if c["name"] not in drop]
    return list(CHECKS)


def known_finding_checks():
    """可用于抑制规则的检查项名（含由检查项派生出的子名，如 metaOrphan）。"""
    return {c["name"] for c in CHECKS} | set(SUB_CHECK_NAMES)


# ------------------------------------------------------------------ 规格与冻结

def load_spec(spec_path, rep):
    """读取并校验规格文件；不合法返回 None，绝不让后续代码崩掉。"""
    if not spec_path:
        return dict(DEFAULT_SPEC)
    if not os.path.isfile(spec_path):
        rep.error("spec", "规格文件不存在: %s" % spec_path)
        return None
    raw, exc = try_read_bytes(spec_path)
    if exc is not None:
        rep.error("spec", "规格文件无法读取: %s" % exc)
        return None
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError as e:
        rep.error("spec", "规格文件不是合法 UTF-8（%s）" % e)
        return None
    try:
        data = json.loads(text)
    except ValueError as exc:
        rep.error("spec", "规格文件不是合法 JSON: %s" % exc)
        return None
    if not isinstance(data, dict):
        rep.error("spec", "规格文件顶层必须是 JSON 对象，实际为 %s" % type(data).__name__)
        return None
    unknown = sorted(set(data) - set(DEFAULT_SPEC))
    if unknown:
        rep.warn("spec", "规格文件包含未识别的键（已忽略）: %s" % ", ".join(unknown))
    spec = dict(DEFAULT_SPEC)
    spec.update(data)
    for key in LIST_KEYS:
        val = spec.get(key)
        if not isinstance(val, list) or not all(isinstance(x, str) and x.strip() for x in val):
            rep.error("spec", "%s 必须是非空字符串数组，实际为 %s" % (key, type(val).__name__))
            return None
    for key in BOOL_KEYS:
        if not isinstance(spec.get(key), bool):
            rep.error("spec", "%s 必须是布尔值，实际为 %s" % (key, type(spec.get(key)).__name__))
            return None
    for key in STR_KEYS:
        if not isinstance(spec.get(key), str):
            rep.error("spec", "%s 必须是字符串，实际为 %s" % (key, type(spec.get(key)).__name__))
            return None
    rules = spec.get("ignore")
    if not isinstance(rules, list):
        rep.error("spec", "ignore 必须是数组，实际为 %s" % type(rules).__name__)
        return None
    valid_checks = known_finding_checks() | {"*"}
    for i, rule in enumerate(rules):
        if not isinstance(rule, dict):
            rep.error("spec", "ignore[%d] 必须是对象，实际为 %s" % (i, type(rule).__name__))
            return None
        chk = rule.get("check", "*")
        pat = rule.get("path", "")
        if not isinstance(chk, str) or chk not in valid_checks:
            rep.error("spec", "ignore[%d].check 非法: %s（可用检查项名或 *）" % (i, chk))
            return None
        if not isinstance(pat, str) or not pat.strip():
            rep.error("spec", "ignore[%d].path 必须是非空字符串" % i)
            return None
        if not str(rule.get("reason", "")).strip():
            rep.warn("spec", "ignore[%d] 未写 reason，建议写明抑制理由以便日后清理" % i)
    if spec["danglingGuidLevel"] not in (ERROR, WARN, INFO):
        rep.error("spec", "danglingGuidLevel 只能是 error / warn / info，实际为 %s"
                  % spec["danglingGuidLevel"])
        return None
    rep.info("spec", "已加载规格文件: %s" % os.path.basename(spec_path))
    return spec


def resolve_freeze_path(ctx):
    """冻结清单路径：显式指定优先，其次按门禁要求在约定位置自动发现。"""
    explicit = ctx.options.get("freeze")
    if explicit:
        return explicit if os.path.isabs(explicit) else os.path.abspath(explicit)
    if not ctx.spec.get("requireFrozenDesign"):
        return None
    for cand in ("docs/design-freeze.json", "design-freeze.json"):
        p = join_rel(ctx.project, cand)
        if os.path.isfile(p):
            return p
    return join_rel(ctx.project, "docs/design-freeze.json")


def load_freeze(ctx):
    """加载设计冻结清单；返回 dict 或 None。"""
    if ctx._freeze is not None:
        return ctx._freeze
    path = resolve_freeze_path(ctx)
    explicit = bool(ctx.options.get("freeze"))
    ctx._freeze = {"path": path, "data": None, "error": None, "explicit": explicit}
    if not path:
        return ctx._freeze
    if not os.path.isfile(path):
        ctx._freeze["error"] = "设计冻结清单不存在: %s" % path
        return ctx._freeze
    raw, exc = try_read_bytes(path)
    if exc is not None:
        ctx._freeze["error"] = "设计冻结清单无法读取: %s" % exc
        return ctx._freeze
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError as e:
        ctx._freeze["error"] = "设计冻结清单不是合法 UTF-8（%s）" % e
        return ctx._freeze
    try:
        data = json.loads(text)
    except ValueError as exc:
        ctx._freeze["error"] = "设计冻结清单不是合法 JSON: %s" % exc
        return ctx._freeze
    if not isinstance(data, dict) or not isinstance(data.get("items"), list):
        ctx._freeze["error"] = "设计冻结清单必须是对象且含 items 数组"
        return ctx._freeze
    ctx._freeze["data"] = data
    return ctx._freeze


# ------------------------------------------------------------------ 各检查项

@register("layout", "工程根目录、必需目录与必需文件")
def check_layout(ctx):
    rep, spec = ctx.rep, ctx.spec
    for d in ctx.filter_paths("layout", spec["requiredDirs"]):
        if not os.path.isdir(join_rel(ctx.project, d)):
            rep.error("layout", "缺少必需目录: %s" % d, d)
    for d in ctx.filter_paths("layout", spec["recommendedDirs"]):
        if not os.path.isdir(join_rel(ctx.project, d)):
            rep.warn("layout", "缺少建议目录: %s（不阻塞，但按规范应有）" % d, d)
    for f in ctx.filter_paths("layout", spec["requiredFiles"]):
        if not os.path.isfile(join_rel(ctx.project, f)):
            rep.error("layout", "缺少必需文件: %s" % f, f)
    if not [i for i in rep.items if i["check"] == "layout"]:
        rep.info("layout", "必需目录与文件齐全（%d 个必需目录 / %d 个必需文件）%s"
                 % (len(spec["requiredDirs"]), len(spec["requiredFiles"]),
                    ctx.ignored_note("layout")))


@register("projectVersion", "编辑器版本字段")
def check_project_version(ctx):
    rep = ctx.rep
    rel_path = "ProjectSettings/ProjectVersion.txt"
    if ctx.skip_if_ignored("projectVersion", rel_path):
        return
    full = join_rel(ctx.project, rel_path)
    if not os.path.isfile(full):
        rep.error("projectVersion", "找不到工程版本文件，无法确认编辑器版本", rel_path)
        return
    text, err = ctx.read(rel_path)
    if text is None:
        if err.startswith("读取失败"):
            return
        rep.error("projectVersion", "版本文件 %s" % err, rel_path)
        return
    m = re.search(r"^\s*m_EditorVersion:\s*(\S+)\s*$", text, re.M)
    if not m:
        rep.error("projectVersion", "版本文件缺少 m_EditorVersion 字段", rel_path)
        return
    version = m.group(1)
    if re.match(r"^\d+(\.\d+){1,3}[a-z]?\d*$", version):
        rep.info("projectVersion", "编辑器版本: %s" % version, rel_path)
    else:
        rep.warn("projectVersion", "版本号格式不常见，请人工确认: %s" % version, rel_path)


def load_json_asset(ctx, rel_path, check):
    if not os.path.isfile(join_rel(ctx.project, rel_path)):
        return None
    text, err = ctx.read(rel_path)
    if text is None:
        if not err.startswith("读取失败"):
            ctx.rep.error(check, "%s %s" % (rel_path, err), rel_path)
        return None
    try:
        return json.loads(text)
    except ValueError as exc:
        ctx.rep.error(check, "%s 不是合法 JSON: %s" % (rel_path, exc), rel_path)
        return None


@register("manifest", "包依赖清单")
def check_manifest(ctx):
    rep = ctx.rep
    rel_path = "Packages/manifest.json"
    if ctx.skip_if_ignored("manifest", rel_path):
        return
    if not os.path.isfile(join_rel(ctx.project, rel_path)):
        rep.error("manifest", "找不到包清单文件", rel_path)
        return
    data = load_json_asset(ctx, rel_path, "manifest")
    if data is None:
        return
    if not isinstance(data, dict):
        rep.error("manifest", "包清单顶层必须是 JSON 对象", rel_path)
        return
    deps = data.get("dependencies")
    if not isinstance(deps, dict) or not deps:
        rep.error("manifest", "包清单缺少非空的 dependencies", rel_path)
        return
    bad = [k for k, v in deps.items() if not isinstance(v, str) or not v.strip()]
    if bad:
        rep.error("manifest", "依赖项版本为空: %s" % ", ".join(sorted(bad)), rel_path)
    else:
        rep.info("manifest", "包依赖 %d 项，格式合法" % len(deps), rel_path)


@register("metaPairing", "元数据配对与孤儿元数据")
def check_meta_pairing(ctx):
    rep, spec, idx = ctx.rep, ctx.spec, ctx.index
    if not spec.get("requireMetaForEveryAsset", True):
        rep.info("metaPairing", "按规格设置跳过元数据配对检查")
        return
    if not os.path.isdir(join_rel(ctx.project, "Assets")):
        return
    missing_candidates = [r for r in idx.files + idx.dirs if (r + ".meta") not in idx.meta_paths]
    missing = ctx.filter_paths("metaPairing", missing_candidates)
    if missing:
        shown = missing[:12]
        rep.error(
            "metaPairing",
            "有 %d 个资源缺少配对元数据文件（前 %d 个: %s）"
            % (len(missing), len(shown), ", ".join(shown)),
            hint="在编辑器里对相关资源执行重新导入，或确认资源与元数据是一起搬运的",
            files=missing,
        )
    else:
        rep.info("metaPairing", "%d 个文件与 %d 个目录的元数据配对完整%s"
                 % (len(idx.files), len(idx.dirs), ctx.ignored_note("metaPairing")))
    orphan = ctx.filter_paths(
        "metaOrphan", sorted(idx.meta_paths - {(r + ".meta") for r in idx.files + idx.dirs}))
    if orphan:
        rep.warn("metaOrphan", "有 %d 个孤儿元数据（无对应资源，通常是删了资源没删元数据）: %s"
                 % (len(orphan), ", ".join(orphan[:12])), hint="可安全删除对应的元数据文件",
                 files=orphan)


@register("guidUnique", "GUID 格式与唯一性")
def check_guids(ctx):
    rep, idx = ctx.rep, ctx.index
    if not os.path.isdir(join_rel(ctx.project, "Assets")):
        return
    malformed = ctx.filter_paths("guidFormat", idx.malformed_meta)
    if malformed:
        rep.warn("guidFormat", "有 %d 个元数据文件不含合法 32 位 GUID 字段" % len(malformed))
    dups = {}
    for guid in sorted(idx.duplicate_guids):
        kept = ctx.filter_paths("guidUnique", sorted(idx.duplicate_guids[guid]))
        if len(kept) > 1:
            dups[guid] = kept
    if dups:
        for guid in sorted(dups)[:8]:
            owners = dups[guid]
            rep.error("guidUnique", "GUID 重复 %s：%s（重复 GUID 会导致资源引用错乱）"
                      % (guid, " | ".join(owners[:4])), files=owners)
    elif idx.guid_owner:
        rep.info("guidUnique", "%d 个 GUID 全部唯一%s"
                 % (len(idx.guid_owner), ctx.ignored_note("guidUnique")))


def build_entries(ctx):
    """解析 EditorBuildSettings 的 m_Scenes，返回条目列表；文件缺失返回 None。"""
    if ctx._build_entries is not None:
        return ctx._build_entries
    rel_path = "ProjectSettings/EditorBuildSettings.asset"
    full = join_rel(ctx.project, rel_path)
    if not os.path.isfile(full):
        ctx.rep.warn("buildSettings", "找不到构建设置文件，无法核对场景列表", rel_path)
        ctx._build_entries = None
        return None
    text, _err = ctx.read(rel_path)
    if text is None:
        ctx._build_entries = None
        return None
    m = re.search(r"m_Scenes:(.*?)(?=\n\s*m_\w+:|\Z)", text, re.S)
    block = m.group(1) if m else ""
    entries = []
    cur = None
    for raw_line in block.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        if line.startswith("-"):
            if cur is not None:
                entries.append(cur)
            cur = {}
            line = line[1:].strip()
            if not line:
                continue
        if cur is None:
            continue
        key, _, val = line.partition(":")
        key = key.strip()
        val = val.strip().strip('"').strip("'")
        if key == "enabled":
            cur["enabled"] = val.lower() not in ("0", "false", "")
        elif key == "path":
            cur["path"] = val.replace("\\", "/")
        elif key == "guid" and NON_ALLOWED_GUID_RE.match(val):
            cur["guid"] = val.lower()
    if cur is not None:
        entries.append(cur)
    ctx._build_entries = entries
    return entries


@register("scenes", "磁盘场景是否写入构建列表")
def check_scenes(ctx):
    rep, spec, idx = ctx.rep, ctx.spec, ctx.index
    if not spec.get("requireScenesInBuildSettings", True):
        rep.info("scenes", "按规格设置跳过场景入列表检查")
        return
    if not os.path.isdir(join_rel(ctx.project, "Assets")):
        return
    if not idx.scenes:
        rep.error("scenes", "Assets 下没有任何场景文件，构建产物会是一片空白",
                  hint="至少创建一个场景，并加入构建列表")
        return
    entries = build_entries(ctx)
    if entries is None:
        return
    by_path = {}
    by_guid = {}
    for e in entries:
        if e.get("path"):
            by_path[e["path"]] = e
        if e.get("guid"):
            by_guid[e["guid"]] = e
    unlisted_candidates = []
    for scene in sorted(idx.scenes):
        entry = by_path.get(scene)
        if entry is None:
            g = idx.guid_of.get(scene)
            entry = by_guid.get(g) if g else None
        if entry is None:
            unlisted_candidates.append(scene)
    unlisted = ctx.filter_paths("scenes", unlisted_candidates)
    if unlisted:
        rep.error("scenes", "有 %d 个场景未写入构建列表（构建后不会被打包）: %s"
                  % (len(unlisted), ", ".join(unlisted)),
                  hint="在编辑器的构建设置里把场景加进 Scenes In Build", files=unlisted)
    else:
        rep.info("scenes", "%d 个场景均已写入构建列表%s"
                 % (len(idx.scenes), ctx.ignored_note("scenes")))


@register("buildSettings", "构建列表条目是否有效")
def check_build_settings(ctx):
    rep, spec = ctx.rep, ctx.spec
    if not spec.get("requireScenesInBuildSettings", True):
        rep.info("buildSettings", "按规格设置跳过构建列表条目检查")
        return
    entries = build_entries(ctx)
    if entries is None:
        return
    missing = []
    disabled = []
    for e in entries:
        p = e.get("path", "")
        if not p or not p.lower().endswith(".unity"):
            continue
        if not os.path.isfile(join_rel(ctx.project, p)):
            missing.append(p)
        elif not e.get("enabled", True):
            disabled.append(p)
    if missing:
        missing = ctx.filter_paths("buildSettings", missing)
    if disabled:
        disabled = ctx.filter_paths("buildSettings", disabled)
    if missing:
        rep.error("buildSettings", "构建列表引用了磁盘上不存在的场景（打包会失败或产生空条目）: %s"
                  % ", ".join(sorted(set(missing))),
                  hint="从构建设置里移除该条目，或把丢失的场景文件找回", files=missing)
    if disabled:
        rep.warn("buildSettings", "以下场景已列入构建列表但处于禁用状态，打包时不会被包含: %s"
                 % ", ".join(disabled), hint="确认是刻意禁用，否则勾选启用", files=disabled)
    if not missing and not disabled:
        rep.info("buildSettings", "构建列表 %d 个条目均有效且启用%s"
                 % (len(entries), ctx.ignored_note("buildSettings")))


@register("asmdef", "程序集定义合法性")
def check_asmdef(ctx):
    rep, idx = ctx.rep, ctx.index
    asmdefs = ctx.filter_paths("asmdef", idx.asmdefs)
    for r in asmdefs:
        data = load_json_asset(ctx, r, "asmdef")
        if data is None:
            continue
        if not isinstance(data, dict) or not str(data.get("name", "")).strip():
            rep.error("asmdef", "程序集定义缺少 name 字段", r)
    if asmdefs:
        rep.info("asmdef", "检查了 %d 个程序集定义" % len(asmdefs))


def strip_cs_noise(text):
    """去掉注释与字符串/字符字面量。返回 (结果, 是否存在未闭合字面量)。"""
    out = []
    i = 0
    n = len(text)
    unterminated = False
    while i < n:
        ch = text[i]
        nxt = text[i + 1] if i + 1 < n else ""
        if ch == "/" and nxt == "/":
            while i < n and text[i] != "\n":
                i += 1
            continue
        if ch == "/" and nxt == "*":
            i += 2
            closed = False
            while i < n - 1:
                if text[i] == "*" and text[i + 1] == "/":
                    closed = True
                    i += 2
                    break
                i += 1
            if not closed:
                unterminated = True
                i = n
            continue
        if ch == "@" and nxt == '"':
            i += 2
            closed = False
            while i < n:
                if text[i] == '"':
                    if i + 1 < n and text[i + 1] == '"':
                        i += 2
                        continue
                    i += 1
                    closed = True
                    break
                i += 1
            if not closed:
                unterminated = True
            continue
        if ch in ('"', "'"):
            quote = ch
            i += 1
            closed = False
            while i < n:
                if text[i] == "\\":
                    i += 2
                    continue
                if text[i] == quote:
                    i += 1
                    closed = True
                    break
                if text[i] == "\n":
                    break
                i += 1
            if not closed:
                unterminated = True
            continue
        out.append(ch)
        i += 1
    return "".join(out), unterminated


@register("csharp", "C# 编码、字面量闭合与括号配平")
def check_csharp(ctx):
    rep, idx = ctx.rep, ctx.index
    undecodable = []
    unbalanced = []
    unterminated = []
    cs_files = ctx.filter_paths("csharp", idx.cs_files)
    for r in cs_files:
        text, err = ctx.read(r)
        if text is None:
            if not err.startswith("读取失败"):
                undecodable.append(r)
            continue
        clean, has_unterminated = strip_cs_noise(text)
        if has_unterminated:
            unterminated.append(r)
            continue
        stack = []
        pairs = {")": "(", "]": "[", "}": "{"}
        broken = False
        for ch in clean:
            if ch in "([{":
                stack.append(ch)
            elif ch in ")]}":
                if not stack or stack.pop() != pairs[ch]:
                    broken = True
                    break
        if broken or stack:
            unbalanced.append(r)
    if undecodable:
        rep.error("csharp", "以下脚本不是合法 UTF-8: %s" % ", ".join(undecodable[:10]), files=undecodable)
    if unterminated:
        rep.warn("csharp", "以下脚本存在未闭合的字符串/字符/块注释，括号配平无法判断（应先修这个）: %s"
                 % ", ".join(unterminated[:10]), files=unterminated)
    if unbalanced:
        rep.warn("csharp", "以下脚本括号可能不配平（建议人工确认）: %s" % ", ".join(unbalanced[:10]),
                 files=unbalanced)
    if cs_files:
        rep.info("csharp", "检查了 %d 个 C# 脚本" % len(cs_files))


def resolve_guid_pool(ctx):
    """可解析的 GUID 集合：Assets 内 + 规格白名单 + 额外目录。"""
    pool = set(ctx.index.guids)
    for g in ctx.spec.get("builtinGuidAllowlist", []):
        if NON_ALLOWED_GUID_RE.match(g):
            pool.add(g.lower())
    for d in ctx.spec.get("extraGuidDirs", []):
        base = join_rel(ctx.project, d)
        if not os.path.isdir(base):
            continue
        for dirpath, dirnames, filenames in os.walk(base):
            for f in filenames:
                if not f.endswith(".meta"):
                    continue
                rel_meta = rel(ctx.project, os.path.join(dirpath, f))
                text, _err = ctx.read(rel_meta, strict=False)
                if text is None:
                    continue
                m = GUID_DEF_RE.search(text)
                if m:
                    pool.add(m.group(1).lower())
    return pool


@register("danglingGuids", "序列化资产的悬空 GUID 引用")
def check_dangling_guids(ctx):
    rep, spec = ctx.rep, ctx.spec
    if not spec.get("scanDanglingGuids", True):
        rep.info("danglingGuids", "按规格设置跳过悬空引用检查")
        return
    if not os.path.isdir(join_rel(ctx.project, "Assets")):
        return
    refs = {}
    for g, files in ctx.text_scan()["guidRefs"].items():
        kept = ctx.filter_paths("danglingGuids", files)
        if kept:
            refs[g] = kept
    if not refs:
        rep.info("danglingGuids", "未发现 GUID 引用（或引用所在文件已被抑制）")
        return
    pool = resolve_guid_pool(ctx)
    unresolved = {g: files for g, files in refs.items() if g not in pool}
    level = spec.get("danglingGuidLevel", WARN)
    if not unresolved:
        rep.info("danglingGuids", "%d 个被引用的 GUID 全部可在 Assets 中解析" % len(refs))
        return
    total_refs = sum(len(v) for v in unresolved.values())
    involved_files = sorted({f for v in unresolved.values() for f in v})
    rep.add(
        level,
        "danglingGuids",
        "有 %d 个 GUID（共 %d 处引用）在 Assets 中找不到归属资源，疑似引用已删除资源或指向内置/包内资源。涉及文件示例: %s"
        % (len(unresolved), total_refs, ", ".join(involved_files[:8])),
        hint="若确认是内置或包内资源，把它的 GUID 写入规格文件 builtinGuidAllowlist 即可消除噪音；"
             "否则说明有资源被误删，需要在编辑器里重新指派引用",
        files=involved_files,
    )
    if ctx.options.get("emitGuidAllowlist"):
        out = ctx.options["emitGuidAllowlist"]
        if not os.path.isabs(out):
            out = os.path.abspath(out)
        payload = {
            "generatedAt": time.strftime("%Y-%m-%d %H:%M:%S"),
            "projectDir": ctx.project,
            "unresolvedGuidCount": len(unresolved),
            "unresolvedReferenceCount": total_refs,
            "candidates": [
                {"guid": g, "refCount": len(v), "sampleFiles": sorted(set(v))[:5]}
                for g, v in sorted(unresolved.items(), key=lambda kv: -len(kv[1]))
            ],
        }
        try:
            with io.open(out, "w", encoding="utf-8") as fh:
                fh.write(json.dumps(payload, ensure_ascii=False, indent=2))
            ctx.guid_allowlist_written = out
        except OSError as exc:
            rep.error("danglingGuids", "GUID 候选清单写入失败: %s" % exc)


@register("absolutePaths", "文本资产中的机器绝对路径")
def check_absolute_paths(ctx):
    rep, spec = ctx.rep, ctx.spec
    if not spec.get("scanAbsolutePaths", True):
        rep.info("absolutePaths", "按规格设置跳过绝对路径扫描")
        return
    scan = ctx.text_scan()
    hits = ctx.filter_paths("absolutePaths", scan["absHits"])
    if hits:
        rep.warn("absolutePaths", "以下文件疑似含机器绝对路径（换机后会失效）: %s"
                 % ", ".join(sorted(hits)[:10]),
                 hint="改为相对路径或使用工程内的资源引用", files=sorted(hits))
    else:
        rep.info("absolutePaths", "未发现机器绝对路径%s" % ctx.ignored_note("absolutePaths"))
    if scan["skippedBig"]:
        rep.warn("absolutePaths", "有 %d 个文本资产超过扫描体积上限，已跳过" % len(scan["skippedBig"]))


@register("traceability", "设计冻结清单的引用覆盖率")
def check_traceability(ctx):
    rep, spec = ctx.rep, ctx.spec
    freeze = load_freeze(ctx)
    path = freeze["path"]
    if freeze["error"]:
        if spec.get("requireFrozenDesign"):
            rep.error("traceability", freeze["error"],
                      hint="阶段一收尾时必须产出设计冻结清单，阶段二才允许开工")
        elif freeze.get("explicit"):
            # 用户明确指定了 --freeze 却没读到：必须说清是路径问题，不能报成「未提供」
            rep.warn("traceability", "%s（--freeze 指定的路径不可用，本轮未做可追溯性检查）"
                     % freeze["error"],
                     hint="核对 --freeze 的路径；文件不存在时请先产出设计冻结清单")
        else:
            rep.info("traceability", "未提供设计冻结清单，跳过可追溯性检查（加 --freeze 启用）")
        return
    if path is None:
        rep.info("traceability", "未提供设计冻结清单，跳过可追溯性检查（加 --freeze 启用）")
        return
    data = freeze["data"]
    status = str(data.get("status", "")).strip().lower()
    items = []
    bad_items = []
    for it in data.get("items", []):
        if not isinstance(it, dict) or not str(it.get("id", "")).strip():
            bad_items.append(it)
            continue
        items.append({
            "id": str(it["id"]).strip(),
            "name": str(it.get("name", "")).strip(),
            "type": str(it.get("type", "")).strip(),
            "confirmed": bool(it.get("confirmed", False)),
        })
    if bad_items:
        rep.error("traceability", "设计冻结清单有 %d 个条目缺少 id" % len(bad_items))
    id_counts = {}
    for it in items:
        id_counts[it["id"]] = id_counts.get(it["id"], 0) + 1
    dup_ids = sorted([x for x, c in id_counts.items() if c > 1])
    if dup_ids:
        rep.error("traceability",
                  "设计冻结清单存在重复编号: %s（编号一经使用不得复用，重复会让覆盖率统计失真）"
                  % ", ".join(dup_ids[:10]), path=path,
                  hint="给重复的条目分配新编号，或把它们合并成一条")
    if not items:
        rep.error("traceability", "设计冻结清单 items 为空，无法做可追溯性检查")
        return
    if status != "frozen":
        if spec.get("requireFrozenDesign"):
            rep.error("traceability", "设计冻结清单状态为 %s，未冻结不允许进入工程阶段"
                      % (status or "空"),
                      hint="阶段一确认完成后把 status 改为 frozen，并记录确认日期")
        else:
            rep.warn("traceability", "设计冻结清单状态为 %s，尚未冻结" % (status or "空"))

    frozen_ids = {i["id"] for i in items}
    confirmed_ids = {i["id"] for i in items if i["confirmed"]}
    unconfirmed = sorted(frozen_ids - confirmed_ids)
    trace = ctx.text_scan()["traceRefs"]
    referenced = set(trace.keys())

    unknown = sorted(referenced - frozen_ids)
    if unknown:
        shown = ["%s（出现在 %s）" % (u, trace[u][0]) for u in unknown[:8]]
        unknown_files = sorted({f for u in unknown for f in trace[u]})
        rep.error("traceability", "工程引用了不在冻结清单中的需求编号: %s" % "; ".join(shown),
                  hint="要么补齐冻结清单条目，要么修正代码/资产里写错的编号", files=unknown_files)
    uncovered = sorted(confirmed_ids - referenced)
    if uncovered:
        rep.warn(
            "traceability",
            "有 %d 个已确认条目在工程中未被任何文件引用（覆盖缺口）: %s"
            % (len(uncovered), ", ".join(uncovered[:10])),
            hint="在对应脚本或数据资产里加一行标记，如 // @trace MECH-001",
        )
    if unconfirmed:
        rep.warn("traceability", "有 %d 个条目尚未确认，不应据此开发: %s"
                 % (len(unconfirmed), ", ".join(unconfirmed[:10])))
    total = len(confirmed_ids)
    covered = len(confirmed_ids & referenced)
    ratio = (100.0 * covered / total) if total else 0.0
    rep.info("traceability", "冻结条目 %d 个（已确认 %d），工程引用覆盖率 %d/%d = %.0f%%"
             % (len(items), total, covered, total, ratio), path)


@register("compileLog", "真实编译日志解析")
def check_compile_log(ctx):
    rep, spec = ctx.rep, ctx.spec
    log_path = ctx.options.get("compileLog") or spec.get("compileLogPath") or ""
    if not log_path:
        rep.info("compileLog", "未提供编译日志，跳过（加 --compile-log 可校验真实编译结果）")
        return
    if not os.path.isabs(log_path):
        log_path = os.path.abspath(log_path)
    if not os.path.isfile(log_path):
        rep.error("compileLog", "编译日志不存在: %s" % log_path)
        return
    errors = []
    warnings = []
    error_count = 0
    warning_count = 0
    build_failed = False
    line_no = 0
    try:
        # 逐行流式读取，且只保留少量样本：编译日志可达上百 MB，整文件读入 + 逐条留存
        # 会让峰值内存数倍于文件体积（实测 35 MB 日志峰值 144 MB）。
        with io.open(log_path, "r", encoding="utf-8-sig", errors="replace") as fh:
            for line in fh:
                line_no += 1
                s = line.strip()
                if not s:
                    continue
                if BUILD_FAIL_RE.search(s):
                    build_failed = True
                    error_count += 1
                    if len(errors) < 20:
                        errors.append("第 %d 行: %s" % (line_no, s[:200]))
                    continue
                m = CS_ERROR_RE.search(s)
                if m:
                    error_count += 1
                    if len(errors) < 20:
                        errors.append("第 %d 行: %s %s" % (line_no, m.group(1), m.group(2)[:160]))
                    continue
                m = CS_WARN_RE.search(s)
                if m:
                    warning_count += 1
                    if len(warnings) < 5:
                        warnings.append("第 %d 行: %s %s" % (line_no, m.group(1), m.group(2)[:120]))
    except OSError as exc:
        rep.error("compileLog", "编译日志无法读取: %s" % exc)
        return
    if error_count:
        for e in errors[:10]:
            rep.error("compileLog", e)
        if error_count > 10:
            rep.error("compileLog", "另有 %d 条编译错误未展开" % (error_count - 10))
    else:
        rep.info("compileLog", "未在日志中发现编译错误（解析 %s）" % os.path.basename(log_path))
    if warning_count:
        rep.info("compileLog", "日志中有 %d 条编译警告（未计入失败）" % warning_count)


@register("dotnetBuild", "调用 dotnet 做真实编译")
def check_dotnet_build(ctx):
    rep = ctx.rep
    if not ctx.options.get("dotnetBuild"):
        rep.info("dotnetBuild", "未启用真实编译（加 --dotnet-build 启用，需要解决方案文件与 dotnet）")
        return
    slns = [f for f in sorted(os.listdir(ctx.project))
            if f.lower().endswith(".sln")] if os.path.isdir(ctx.project) else []
    if not slns:
        rep.warn("dotnetBuild", "工程根目录没有解决方案文件，跳过真实编译"
                 "（Unity 生成的解决方案通常不入版本管理，可由编辑器重新生成）")
        return
    dotnet = shutil.which("dotnet")
    if not dotnet:
        rep.warn("dotnetBuild", "未找到 dotnet 命令，跳过真实编译")
        return
    cmd = [dotnet, "build", slns[0], "-nologo", "-v", "minimal"]
    try:
        proc = subprocess.run(cmd, cwd=ctx.project, capture_output=True, text=True,
                              encoding="utf-8", errors="replace", timeout=900)
    except subprocess.TimeoutExpired:
        rep.error("dotnetBuild", "dotnet build 超过 15 分钟未结束，已中止")
        return
    except OSError as exc:
        rep.error("dotnetBuild", "dotnet build 无法执行: %s" % exc)
        return
    out = (proc.stdout or "") + "\n" + (proc.stderr or "")
    errs = [l.strip() for l in out.splitlines() if CS_ERROR_RE.search(l)]
    if errs:
        for e in errs[:10]:
            rep.error("dotnetBuild", e[:220])
        if len(errs) > 10:
            rep.error("dotnetBuild", "另有 %d 条编译错误未展开" % (len(errs) - 10))
    elif proc.returncode != 0:
        rep.error("dotnetBuild", "dotnet build 以退出码 %s 结束，但未解析到 error CS 行"
                  % proc.returncode, hint="查看完整输出定位失败原因")
    else:
        rep.info("dotnetBuild", "dotnet build 通过（%s）" % slns[0])


def emit_read_failures(ctx):
    """读取失败的文件必须显式汇报：「没读到」不等于「没问题」。"""
    if not ctx.read_failures:
        return
    files = sorted(ctx.read_failures)
    detail = "; ".join("%s（%s）" % (f, ctx.read_failures[f]) for f in files[:5])
    ctx.rep.warn(
        "readability",
        "有 %d 个文件无法读取，其内容本轮未被校验（常见原因：被编辑器或其他进程占用）: %s"
        % (len(files), detail),
        hint="关闭占用该文件的程序后重跑；这些文件不在本轮结论里，不等于它们没问题",
        files=files,
    )


def run_checks(ctx, checks):
    for entry in checks:
        entry["fn"](ctx)
    emit_read_failures(ctx)


# ------------------------------------------------------------------ 呈现

def item_tokens(item):
    """把一条结论拆成可比较的指纹：有文件时按文件拆，无文件时按归一化消息拆。"""
    files = item.get("files") or []
    if files:
        return ["%s|%s|%s" % (item["check"], item["level"], f) for f in sorted(set(files))]
    msg = re.sub(r"\d+", "#", item.get("message", ""))[:200]
    return ["%s|%s|%s" % (item["check"], item["level"], msg)]


def collect_tokens(rep):
    """只把「要处理的问题」计入基线指纹；info 级是过程说明，不该影响基线统计。"""
    toks = set()
    for it in rep.items:
        if it["level"] == INFO:
            continue
        toks.update(item_tokens(it))
    return toks


def load_baseline(path, rep):
    if not os.path.isfile(path):
        rep.error("baseline", "基线文件不存在: %s" % path)
        return None
    raw, exc = try_read_bytes(path)
    if exc is not None:
        rep.error("baseline", "基线文件无法读取: %s" % exc)
        return None
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError as e:
        rep.error("baseline", "基线文件不是合法 UTF-8（%s）" % e)
        return None
    try:
        data = json.loads(text)
    except ValueError as exc:
        rep.error("baseline", "基线文件不是合法 JSON: %s" % exc)
        return None
    toks = data.get("tokens") if isinstance(data, dict) else data
    if not isinstance(toks, list) or not all(isinstance(t, str) for t in toks):
        rep.error("baseline", "基线文件缺少 tokens 字符串数组")
        return None
    return set(toks)


def apply_baseline(rep, base_tokens):
    """把当前结论与基线比对：只把「基线里没有的」算作新增。"""
    cur = collect_tokens(rep)
    new_tokens = cur - base_tokens
    resolved = base_tokens - cur
    for it in rep.items:
        if it["level"] == INFO:
            it["isNew"] = False
            continue
        it["isNew"] = any(t in new_tokens for t in item_tokens(it))
    stats = {
        "newTokens": len(new_tokens),
        "resolvedTokens": len(resolved),
        "persistedTokens": len(cur & base_tokens),
        "newErrors": len([i for i in rep.items if i["level"] == ERROR and i.get("isNew")]),
        "persistedErrors": len([i for i in rep.items if i["level"] == ERROR and not i.get("isNew")]),
        "newWarnings": len([i for i in rep.items if i["level"] == WARN and i.get("isNew")]),
        "persistedWarnings": len([i for i in rep.items if i["level"] == WARN and not i.get("isNew")]),
    }
    return stats


def save_baseline(path, rep):
    payload = {
        "generatedAt": time.strftime("%Y-%m-%d %H:%M:%S"),
        "scriptVersion": SCRIPT_VERSION,
        "tokenCount": len(collect_tokens(rep)),
        "tokens": sorted(collect_tokens(rep)),
    }
    with io.open(path, "w", encoding="utf-8") as fh:
        fh.write(json.dumps(payload, ensure_ascii=False, indent=2))
    return payload["tokenCount"]


def print_report(project_dir, rep, fail_on_warn=False, title="Unity 工程自检",
                 baseline=None, extra_lines=()):
    print("===== %s =====" % title)
    print("工程目录: %s" % project_dir)
    print()
    icons = {ERROR: "[错误]", WARN: "[警告]", INFO: "[通过]"}
    for level in (ERROR, WARN, INFO):
        for item in [i for i in rep.items if i["level"] == level]:
            suffix = ""
            if baseline is not None and level != INFO:
                suffix = "（新增）" if item.get("isNew") else "（遗留）"
            print("%s %s%s: %s" % (icons[level], item["check"], suffix, item["message"]))
            if item.get("hint"):
                print("      → %s" % item["hint"])
    print()
    if baseline is None:
        print("错误 %d 项 / 警告 %d 项" % (len(rep.errors()), len(rep.warnings())))
        blocked = bool(rep.errors()) or (fail_on_warn and bool(rep.warnings()))
    else:
        print("错误 %d 项（新增 %d / 遗留 %d） / 警告 %d 项（新增 %d / 遗留 %d）"
              % (len(rep.errors()), baseline["newErrors"], baseline["persistedErrors"],
                 len(rep.warnings()), baseline["newWarnings"], baseline["persistedWarnings"]))
        print("基线对比: 新增指纹 %d 个 / 已修复 %d 个 / 历史遗留 %d 个"
              % (baseline["newTokens"], baseline["resolvedTokens"], baseline["persistedTokens"]))
        blocked = baseline["newErrors"] > 0 or (fail_on_warn and baseline["newWarnings"] > 0)
    for line in extra_lines:
        if line:
            print(line)
    print("结论: %s" % ("未通过" if blocked else "通过"))
    return blocked


# ------------------------------------------------------------------ 自检夹具

SAMPLE_CS = (
    "using UnityEngine;\n"
    "namespace Game.Boot\n"
    "{\n"
    "    public sealed class GameBootstrap : MonoBehaviour\n"
    "    {\n"
    "        // @trace MECH-001, NUM-001\n"
    "        private void Start()\n"
    "        {\n"
    "            Debug.Log(\"[GameBootstrap] start\");\n"
    "        }\n"
    "    }\n"
    "}\n"
)

FOLDER_META = "fileFormatVersion: 2\nguid: %s\nfolderAsset: yes\n"
FILE_META = "fileFormatVersion: 2\nguid: %s\n"

FREEZE_TEMPLATE = {
    "version": 1,
    "status": "frozen",
    "frozenAt": "2026-09-28",
    "items": [
        {"id": "MECH-001", "type": "mechanic", "name": "核心循环", "confirmed": True},
        {"id": "NUM-001", "type": "numeric", "name": "伤害公式", "confirmed": True},
    ],
}


def make_guid_gen():
    """确定性 GUID 生成器：不受进程哈希随机化影响，保证夹具可复现。"""
    counter = [0x10000000]

    def nxt():
        counter[0] += 1
        return "%032x" % counter[0]

    return nxt


def build_fixture(root, broken=False, with_freeze=False, freeze_status="frozen",
                  extra_prefab_ref=None):
    guid = make_guid_gen()

    def mkdir(rel_path):
        full = join_rel(root, rel_path)
        os.makedirs(full, exist_ok=True)
        if rel_path.startswith("Assets"):
            with io.open(full + ".meta", "w", encoding="utf-8") as fh:
                fh.write(FOLDER_META % guid())
        return full

    def mkfile(rel_path, content, with_meta=True, meta_guid=None):
        full = join_rel(root, rel_path)
        os.makedirs(os.path.dirname(full), exist_ok=True)
        with io.open(full, "w", encoding="utf-8") as fh:
            fh.write(content)
        if with_meta:
            with io.open(full + ".meta", "w", encoding="utf-8") as fh:
                fh.write(FILE_META % (meta_guid or guid()))
        return full

    for d in ("Assets", "Assets/Scenes", "Assets/Scripts", "Assets/Art",
              "Assets/Audio", "Assets/Prefabs", "Assets/Settings", "Packages", "ProjectSettings"):
        mkdir(d)

    main_scene_guid = guid()
    mkfile("ProjectSettings/ProjectVersion.txt", "m_EditorVersion: 6000.0.23f1\n")
    mkfile("Packages/manifest.json", '{"dependencies": {"com.unity.ugui": "2.0.0"}}\n')
    mkfile("ProjectSettings/EditorBuildSettings.asset",
           "%YAML 1.1\nEditorBuildSettings:\n  m_ObjectHideFlags: 0\n  serializedVersion: 2\n  m_Scenes:\n"
           "  - enabled: 1\n    path: Assets/Scenes/Main.unity\n    guid: " + main_scene_guid + "\n"
           "  m_configObjects: {}\n")
    mkfile("Assets/Scenes/Main.unity", "%YAML 1.1\n", meta_guid=main_scene_guid)
    mkfile("Assets/Scripts/GameBootstrap.cs", SAMPLE_CS)
    mkfile("Assets/Art/pf_placeholder.png", "PNGDATA\n")
    mkfile("Assets/Scripts/Game.Core.asmdef",
           json.dumps({"name": "Game.Core", "rootNamespace": "Game.Core"}) + "\n")
    # 一个引用「确实存在」的资源的预制体，用于确认悬空检查不误报
    sprite_guid = guid()
    mkfile("Assets/Art/hero.png", "PNGDATA\n", meta_guid=sprite_guid)
    mkfile("Assets/Prefabs/Hero.prefab",
           "%YAML 1.1\n  m_Sprite: {fileID: 21300000, guid: " + sprite_guid + ", type: 3}\n")

    if with_freeze:
        freeze = json.loads(json.dumps(FREEZE_TEMPLATE))
        freeze["status"] = freeze_status
        if broken:
            # 未确认条目：用于验证「未确认不得开发」的告警
            freeze["items"].append({"id": "ART-001", "type": "art",
                                    "name": "角色风格锚点", "confirmed": False})
        mkfile("docs/design-freeze.json", json.dumps(freeze, ensure_ascii=False, indent=2))

    if not broken:
        return

    mkfile("Assets/Art/missing_meta.png", "PNGDATA\n", with_meta=False)
    dup = guid()
    mkfile("Assets/Art/dup_a.png", "PNGDATA\n", meta_guid=dup)
    with io.open(join_rel(root, "Assets/Art/dup_b.png.meta"), "w", encoding="utf-8") as fh:
        fh.write(FILE_META % dup.upper())
    mkfile("Assets/Scenes/Unlisted.unity", "%YAML 1.1\n")
    mkfile("Assets/Scripts/Bad.asmdef", "{ not json }\n")
    mkfile("Assets/Scripts/Broken.cs", "class A { void B() { }\n")
    os.remove(join_rel(root, "ProjectSettings/ProjectVersion.txt"))
    os.remove(join_rel(root, "ProjectSettings/ProjectVersion.txt.meta"))
    mkfile("Assets/Scripts/PathLeak.cs", 'class P { string S = "C:/Users/someone/proj"; }\n')
    # 悬空 GUID 引用：指向一个不存在的资源
    mkfile("Assets/Prefabs/Ghost.prefab",
           "%YAML 1.1\n  m_Sprite: {fileID: 21300000, guid: " + ("%032x" % 0xFEEDFACE) + ", type: 3}\n")
    # 引用了不在冻结清单里的编号
    mkfile("Assets/Scripts/TraceBad.cs", "class T { /* @trace MECH-999 */ }\n")
    disabled_guid = guid()
    mkfile("Assets/Scenes/Disabled.unity", "%YAML 1.1\n", meta_guid=disabled_guid)
    with io.open(join_rel(root, "ProjectSettings/EditorBuildSettings.asset"), "w", encoding="utf-8") as fh:
        fh.write(
            "%YAML 1.1\nEditorBuildSettings:\n  m_ObjectHideFlags: 0\n  serializedVersion: 2\n  m_Scenes:\n"
            "  - enabled: 1\n    path: Assets/Scenes/Main.unity\n    guid: " + main_scene_guid + "\n"
            "  - enabled: 1\n    path: Assets/Scenes/Deleted.unity\n    guid: " + ("%032x" % 0xDEADBEEF) + "\n"
            "  - enabled: 0\n    path: Assets/Scenes/Disabled.unity\n    guid: " + disabled_guid + "\n"
            "  m_configObjects: {}\n")
    if extra_prefab_ref:
        mkfile("Assets/Prefabs/Extra.prefab", extra_prefab_ref)


SAMPLE_LOG = (
    "Building Library/Bee...\n"
    "Assets/Scripts/Foo.cs(12,7): error CS0103: The name 'Bar' does not exist\n"
    "Assets/Scripts/Foo.cs(20,9): warning CS0219: variable assigned but never used\n"
    "Assets/Scripts/Baz.cs(3,1): error CS1002: ; expected\n"
    "Build completed with a result of 'Failed'\n"
)


# ------------------------------------------------------------------ 自检

def _silent(func, *args, **kwargs):
    buf = io.StringIO()
    with redirect_stdout(buf):
        return func(*args, **kwargs)


def _capture(func, *args, **kwargs):
    buf = io.StringIO()
    with redirect_stdout(buf):
        code = func(*args, **kwargs)
    return code, buf.getvalue()


def _spec_file(tmp, name, payload):
    path = os.path.join(tmp, name)
    with io.open(path, "w", encoding="utf-8") as fh:
        fh.write(json.dumps(payload, ensure_ascii=False))
    return path


def selftest():
    tmp = tempfile.mkdtemp(prefix="unity_check_selftest_")
    failures = []

    def expect(cond, msg):
        if not cond:
            failures.append(msg)

    try:
        # ---- 1. 正常工程：零误报 ----
        good = os.path.join(tmp, "GoodProject")
        build_fixture(good, with_freeze=True)
        rep = Report()
        spec = dict(DEFAULT_SPEC)
        ctx = Context(good, spec, rep)
        run_checks(ctx, list(CHECKS))
        expect(not rep.errors(), "正常工程被误报错误：%s" % rep.errors()[:3])
        expect(not rep.warnings(), "正常工程被误报警告：%s" % rep.warnings()[:3])
        expect(_silent(main, [good, "--freeze", os.path.join(good, "docs/design-freeze.json")])
               == EXIT_OK, "正常工程退出码不是 0")

        # ---- 2. 异常工程：错误级与警告级全部命中 ----
        bad = os.path.join(tmp, "BrokenProject")
        build_fixture(bad, broken=True, with_freeze=True)
        broken_freeze = os.path.join(bad, "docs/design-freeze.json")
        rep = Report()
        spec_strict = dict(DEFAULT_SPEC)
        spec_strict["danglingGuidLevel"] = "error"
        ctx = Context(bad, spec_strict, rep, {"freeze": broken_freeze})
        run_checks(ctx, list(CHECKS))
        err_checks = {i["check"] for i in rep.errors()}
        warn_checks = {i["check"] for i in rep.warnings()}
        need_err = {"layout", "projectVersion", "metaPairing", "guidUnique", "scenes",
                    "buildSettings", "asmdef", "danglingGuids", "traceability"}
        need_warn = {"csharp", "absolutePaths"}
        expect(not (need_err - err_checks), "异常工程未捕获错误级检查: %s" % sorted(need_err - err_checks))
        expect(not (need_warn - warn_checks), "异常工程未捕获警告级检查: %s" % sorted(need_warn - warn_checks))
        expect(_silent(main, [bad, "--freeze", os.path.join(bad, "docs/design-freeze.json")])
               == EXIT_FINDINGS, "异常工程退出码不是 1")

        # ---- 3. 悬空引用：不误报已存在资源 ----
        clean_prefab = os.path.join(tmp, "NoDangling")
        build_fixture(clean_prefab, with_freeze=True)
        rep = Report()
        ctx = Context(clean_prefab, dict(DEFAULT_SPEC), rep)
        run_checks(ctx, [c for c in CHECKS if c["name"] == "danglingGuids"])
        expect(not rep.errors() and not rep.warnings(),
               "已存在资源的 GUID 引用被误判为悬空: %s" % rep.items)
        allow = _spec_file(tmp, "allow.json", {"builtinGuidAllowlist": ["000000000000000000000000feedface"]})
        rep2 = Report()
        ctx2 = Context(bad, load_spec(allow, rep2), rep2)
        run_checks(ctx2, [c for c in CHECKS if c["name"] == "danglingGuids"])
        expect(not rep2.errors() and not rep2.warnings(),
               "白名单未生效，悬空引用仍被报告: %s" % rep2.items)

        # ---- 4. 可追溯性：门禁与覆盖率 ----
        draft = os.path.join(tmp, "DraftDesign")
        build_fixture(draft, with_freeze=True, freeze_status="draft")
        gate_spec = _spec_file(tmp, "gate.json", {"requireFrozenDesign": True})
        code = _silent(main, [draft, "--spec", gate_spec, "--json", os.path.join(tmp, "d.json")])
        expect(code == EXIT_FINDINGS, "未冻结设计未触发门禁（退出码 %s）" % code)
        rep = Report()
        ctx = Context(draft, load_spec(gate_spec, rep), rep)
        run_checks(ctx, [c for c in CHECKS if c["name"] == "traceability"])
        expect(any("未冻结" in i["message"] for i in rep.errors()), "未冻结状态未被拦下")

        no_freeze = os.path.join(tmp, "NoFreeze")
        build_fixture(no_freeze)
        code = _silent(main, [no_freeze, "--spec", gate_spec])
        expect(code == EXIT_FINDINGS, "缺少冻结清单时门禁未生效（退出码 %s）" % code)

        # ---- 5. 编译日志解析 ----
        log_path = os.path.join(tmp, "build.log")
        with io.open(log_path, "w", encoding="utf-8") as fh:
            fh.write(SAMPLE_LOG)
        rep = Report()
        ctx = Context(good, dict(DEFAULT_SPEC), rep, {"compileLog": log_path})
        run_checks(ctx, [c for c in CHECKS if c["name"] == "compileLog"])
        expect(len(rep.errors()) >= 3, "编译日志错误未被完整解析: %s" % rep.items)
        expect(any("CS0103" in i["message"] for i in rep.errors()), "未解析出 CS0103")

        clean_log = os.path.join(tmp, "clean.log")
        with io.open(clean_log, "w", encoding="utf-8") as fh:
            fh.write("Compilation succeeded\n")
        rep = Report()
        ctx = Context(good, dict(DEFAULT_SPEC), rep, {"compileLog": clean_log})
        run_checks(ctx, [c for c in CHECKS if c["name"] == "compileLog"])
        expect(not rep.errors(), "干净日志被误报错误: %s" % rep.errors())

        # ---- 6. 插件化选择：--only / --skip ----
        rep = Report()
        chosen = select_checks("manifest,csharp", None, rep)
        expect([c["name"] for c in chosen] == ["manifest", "csharp"], "--only 结果不正确")
        rep = Report()
        chosen = select_checks(None, "layout,csharp", rep)
        expect("layout" not in [c["name"] for c in chosen], "--skip 未生效")
        rep = Report()
        expect(select_checks("nope", None, rep) is None, "未知检查项未被拦下")

        # ---- 7. 批量模式 ----
        batch_root = os.path.join(tmp, "Batch")
        build_fixture(os.path.join(batch_root, "ProjA"), with_freeze=True)
        build_fixture(os.path.join(batch_root, "ProjB"), broken=True, with_freeze=True)
        os.makedirs(os.path.join(batch_root, "not-a-project"), exist_ok=True)
        code = _silent(main, ["--scan-root", batch_root,
                              "--json", os.path.join(tmp, "batch.json")])
        expect(code == EXIT_FINDINGS, "批量模式未识别出失败工程（退出码 %s）" % code)
        payload = json.loads(read_text(os.path.join(tmp, "batch.json")))
        expect(len(payload.get("projects", [])) == 2, "批量模式发现的工程数不正确: %s"
               % len(payload.get("projects", [])))

        # ---- 8. 规格文件与参数矩阵 ----
        for label, payload in (
            ("字段为 null", {"requiredDirs": None}),
            ("字符串代替数组", {"requiredDirs": "Assets"}),
            ("布尔位传字符串", {"requireMetaForEveryAsset": "yes"}),
            ("顶层非对象", ["Assets"]),
            ("级别非法", {"danglingGuidLevel": "fatal"}),
        ):
            spec_path = _spec_file(tmp, "bad_%d.json" % (abs(hash(label)) % 10 ** 6), payload)
            expect(_silent(main, [good, "--spec", spec_path]) == EXIT_USAGE,
                   "非法规格（%s）退出码不是 2" % label)
        broken_spec = os.path.join(tmp, "broken_spec.json")
        with io.open(broken_spec, "w", encoding="utf-8") as fh:
            fh.write("{ not json }")
        expect(_silent(main, [good, "--spec", broken_spec]) == EXIT_USAGE, "损坏规格退出码不是 2")
        expect(_silent(main, [good, "--spec", os.path.join(tmp, "nope.json")]) == EXIT_USAGE,
               "规格缺失退出码不是 2")
        expect(_silent(main, [os.path.join(tmp, "NotExist")]) == EXIT_USAGE, "不存在目录退出码不是 2")
        expect(_silent(main, [tmp]) == EXIT_USAGE, "非 Unity 工程退出码不是 2")
        expect(_silent(main, ["--scan-root", os.path.join(tmp, "NotExist")]) == EXIT_USAGE,
               "批量根目录不存在退出码不是 2")
        expect(_silent(main, [good, "--json", os.path.join(tmp, "nodir", "r.json")]) == EXIT_USAGE,
               "JSON 目录不存在退出码不是 2")
        expect(_silent(main, [good, "--only", "nope"]) == EXIT_USAGE, "未知检查项退出码不是 2")

        # ---- 9. fail-on-warn 与 JSON 结构 ----
        expect(_silent(main, [good, "--fail-on-warn"]) == EXIT_OK,
               "--fail-on-warn 在无警告工程上误判")
        expect(_silent(main, [bad, "--fail-on-warn",
                              "--freeze", os.path.join(bad, "docs/design-freeze.json")])
               == EXIT_FINDINGS, "--fail-on-warn 未把警告计入失败")
        rep_out = os.path.join(tmp, "report.json")
        _silent(main, [bad, "--json", rep_out, "--freeze", os.path.join(bad, "docs/design-freeze.json")])
        payload = json.loads(read_text(rep_out))
        expect(payload.get("errorCount", 0) > 0, "JSON 报告的 errorCount 不正确")
        expect("items" in payload, "JSON 报告缺少 items")
        expect(all("hint" in i for i in payload.get("items", [])), "JSON 报告条目缺少 hint 字段")

        # ---- 10. 版本号与 GUID 候选导出 ----
        expect(_silent(main, ["--version"]) == EXIT_OK, "--version 退出码不是 0")
        allow_out = os.path.join(tmp, "guids.json")
        _silent(main, [bad, "--emit-guid-allowlist", allow_out,
                       "--only", "danglingGuids", "--fail-on-warn"])
        expect(os.path.isfile(allow_out), "GUID 候选清单未生成")
        if os.path.isfile(allow_out):
            cand = json.loads(read_text(allow_out))
            expect(cand.get("unresolvedGuidCount", 0) >= 1, "GUID 候选清单内容不正确")

        # ---- 11. 抑制规则 ----
        ignore_spec = _spec_file(tmp, "ignore.json", {
            "ignore": [
                {"check": "absolutePaths", "path": "Assets/Scripts/**",
                 "reason": "第三方脚本自带绝对路径"},
                {"check": "metaPairing", "path": "Assets/Art/**",
                 "reason": "美术目录由外部工具产出"},
            ]})
        code, out = _capture(main, [bad, "--spec", ignore_spec, "--only", "absolutePaths"])
        expect("未发现机器绝对路径" in out, "抑制规则未生效：绝对路径仍在报")
        expect("已按规格抑制" in out, "未汇报被抑制的条目数")
        code, out = _capture(main, [bad, "--spec", ignore_spec, "--only", "metaPairing"])
        expect("缺少配对元数据" not in out, "metaPairing 抑制规则未生效")
        code, out = _capture(main, [bad, "--spec", ignore_spec, "--only", "absolutePaths", "--no-ignore"])
        expect("疑似含机器绝对路径" in out, "--no-ignore 未绕过抑制规则")
        code, out = _capture(main, [bad, "--only", "absolutePaths", "--spec", _spec_file(
            tmp, "ignore_noreason.json", {"ignore": [{"check": "*", "path": "Assets/**"}]})])
        expect(code == EXIT_OK, "缺 reason 的抑制规则不应直接判失败")
        expect(_silent(main, [good, "--spec", _spec_file(tmp, "ignore_bad.json", {
            "ignore": [{"check": "nope", "path": "Assets/**", "reason": "x"}]})]) == EXIT_USAGE,
            "非法 check 名的抑制规则未被拦下")
        expect(_silent(main, [good, "--spec", _spec_file(tmp, "ignore_bad2.json", {
            "ignore": [{"check": "*", "path": "", "reason": "x"}]})]) == EXIT_USAGE,
            "空 path 的抑制规则未被拦下")
        expect(_silent(main, [good, "--spec", _spec_file(tmp, "ignore_bad3.json", {
            "ignore": "Assets/**"})]) == EXIT_USAGE, "ignore 非数组时未被拦下")

        # ---- 12. 基线对比 ----
        base_path = os.path.join(tmp, "baseline.json")
        code, out = _capture(main, [bad, "--only", "absolutePaths",
                                    "--write-baseline", base_path])
        expect(os.path.isfile(base_path), "基线文件未生成")
        code, out = _capture(main, [bad, "--only", "absolutePaths", "--baseline", base_path,
                                    "--fail-on-warn"])
        expect(code == EXIT_OK, "基线内的历史问题在严格模式下仍被判失败（退出码 %s）" % code)
        expect("（遗留）" in out, "基线模式下未标注遗留项")
        leak2 = os.path.join(bad, "Assets", "Scripts", "Leak2.cs")
        with io.open(leak2, "w", encoding="utf-8") as fh:
            fh.write('class L2 { string s = "C:/Users/other/x"; }\n')
        with io.open(leak2 + ".meta", "w", encoding="utf-8") as fh:
            fh.write(FILE_META % ("%032x" % 0x777777))
        code, out = _capture(main, [bad, "--only", "absolutePaths", "--baseline", base_path,
                                    "--fail-on-warn"])
        expect(code == EXIT_FINDINGS, "新增问题未被识别为新增（退出码 %s）" % code)
        expect("（新增）" in out, "基线模式下未标注新增项")
        expect(_silent(main, [good, "--baseline", os.path.join(tmp, "nope-base.json")]) == EXIT_USAGE,
               "基线文件缺失时退出码不是 2")
        broken_base = os.path.join(tmp, "broken-base.json")
        with io.open(broken_base, "w", encoding="utf-8") as fh:
            fh.write("{ not json }")
        expect(_silent(main, [good, "--baseline", broken_base]) == EXIT_USAGE,
               "基线文件损坏时退出码不是 2")

        # ---- 13. 规格初始化向导 ----
        init_path = os.path.join(tmp, "init-spec.json")
        expect(_silent(main, [good, "--init-spec", init_path]) == EXIT_OK, "init-spec 未正常返回")
        expect(os.path.isfile(init_path), "init-spec 未生成规格文件")
        if os.path.isfile(init_path):
            data = json.loads(read_text(init_path))
            dirs = data.get("requiredDirs", [])
            expect("Assets" in dirs and "Assets/Scenes" in dirs, "init-spec 生成的必需目录不合理")
            expect(isinstance(data.get("ignore"), list), "init-spec 未包含 ignore 键")
            code = _silent(main, [good, "--spec", init_path])
            expect(code == EXIT_OK, "init-spec 生成的规格无法直接使用（退出码 %s）" % code)
        expect(_silent(main, [good, "--init-spec", "-"]) == EXIT_OK, "init-spec 输出到标准输出失败")

        # ---- 14. 文件读取失败：不崩溃、不静默 ----
        r14 = os.path.join(tmp, "Unreadable")
        build_fixture(r14)
        locked_tail = "Assets/Scripts/GameBootstrap.cs"
        real_try_read = try_read_bytes

        def fake_try_read(path, _real=real_try_read):
            if str(path).replace("\\", "/").endswith(locked_tail):
                return None, PermissionError("simulated lock")
            return _real(path)

        globals()["try_read_bytes"] = fake_try_read
        try:
            code, out = _capture(main, [r14, "--only", "csharp"])
        finally:
            globals()["try_read_bytes"] = real_try_read
        expect("Traceback" not in out, "文件读取失败导致整体崩溃（出现 Traceback）")
        expect("无法读取" in out, "文件读取失败未被汇报（静默跳过）")
        expect(code == EXIT_OK, "读取失败属警告级，不应判失败，实际退出码 %s" % code)

        # ---- 15. 冻结清单：重复编号 与 --freeze 路径写错 ----
        dup_freeze = os.path.join(tmp, "dup-freeze.json")
        with io.open(dup_freeze, "w", encoding="utf-8") as fh:
            fh.write(json.dumps({
                "version": 1, "status": "frozen", "frozenAt": "2026-09-28", "project": "Dup",
                "items": [
                    {"id": "MECH-001", "type": "mechanic", "name": "核心循环", "confirmed": True},
                    {"id": "MECH-001", "type": "mechanic", "name": "重复编号", "confirmed": False},
                ]}, ensure_ascii=False))
        rep = Report()
        ctx = Context(good, dict(DEFAULT_SPEC), rep, {"freeze": dup_freeze})
        run_checks(ctx, [c for c in CHECKS if c["name"] == "traceability"])
        expect(any("重复编号" in i["message"] for i in rep.errors()),
               "冻结清单里的重复编号未被检出")
        code, out = _capture(main, [good, "--only", "traceability",
                                    "--freeze", os.path.join(tmp, "no-such-freeze.json")])
        expect("未提供设计冻结清单" not in out,
               "--freeze 路径写错被报成「未提供设计冻结清单」（错误原因不符）")
        expect("不存在" in out, "--freeze 路径写错时未说明原因")

        # ---- 16. 互相冲突的参数组合必须显式拒绝，不得静默忽略 ----
        expect(_silent(main, ["--scan-root", tmp, "--baseline", base_path]) == EXIT_USAGE,
               "--baseline 与 --scan-root 同用未被拒绝")
        expect(_silent(main, ["--scan-root", tmp,
                              "--write-baseline", os.path.join(tmp, "y.json")]) == EXIT_USAGE,
               "--write-baseline 与 --scan-root 同用未被拒绝")
        expect(_silent(main, ["--scan-root", tmp,
                              "--init-spec", os.path.join(tmp, "x.json")]) == EXIT_USAGE,
               "--init-spec 与 --scan-root 同用未被拒绝")

        # ---- 17. 抑制之后不得谎报「干净」 ----
        ig = _spec_file(tmp, "p5-ignore.json", {
            "ignore": [{"check": "absolutePaths", "path": "Assets/**", "reason": "验证用"}]})
        code, out = _capture(main, [bad, "--spec", ig, "--only", "absolutePaths"])
        expect("按规格抑制" in out, "抑制之后未说明被抑制的条数（会让人误以为干净）")
        expect("另有" in out and "条按规格抑制" in out,
               "抑制条数未写在对应检查项的结论里")

        # ---- 18. 编译日志流式解析：尾部的错误也要解析出来 ----
        big_log = os.path.join(tmp, "big.log")
        with io.open(big_log, "w", encoding="utf-8") as fh:
            fh.write("noise line without markers\n" * 150000)
            fh.write("Assets/Scripts/Foo.cs(9,1): error CS1002: ; expected\n")
        code, out = _capture(main, [good, "--only", "compileLog", "--compile-log", big_log])
        expect("CS1002" in out, "大日志尾部的编译错误未被解析（流式读取有误）")

        # ---- 19. 基线指纹不掺入 info 级结论 ----
        info_proj = os.path.join(tmp, "InfoCount")
        build_fixture(info_proj)
        info_base = os.path.join(tmp, "info-base.json")
        _silent(main, [info_proj, "--only", "csharp", "--write-baseline", info_base])
        token_count = json.loads(read_text(info_base)).get("tokenCount")
        expect(token_count == 0,
               "info 级结论被计入基线指纹（tokenCount=%s，应为 0）" % token_count)
        code, out = _capture(main, [info_proj, "--only", "csharp",
                                    "--baseline", info_base, "--fail-on-warn"])
        expect(code == EXIT_OK, "全 info 的基线不应产生新增判定，实际退出码 %s" % code)
    except Exception:
        failures.append("自检过程抛出异常：%s" % traceback.format_exc().strip().splitlines()[-1])
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    print("===== 脚本自检 =====")
    if failures:
        for f in failures:
            print("[失败] " + f)
        print("自检失败: %d 项" % len(failures))
        return EXIT_INTERNAL
    print("[通过] 正常工程零误报（0 错误 / 0 警告），退出码 0")
    print("[通过] 异常工程 9 类错误级与 2 类警告级缺陷全部命中，退出码 1")
    print("[通过] 悬空引用不误报已存在资源，白名单可收敛噪音")
    print("[通过] 设计冻结门禁：未冻结 / 缺清单均被拦下，覆盖率可统计")
    print("[通过] 编译日志解析：CS0103/CS1002 与构建失败均命中，干净日志零误报")
    print("[通过] 插件化选择 --only / --skip 与未知项拦截正确")
    print("[通过] 批量模式发现 2 个工程并正确判定失败")
    print("[通过] 5 类非法规格 + 6 类路径/参数问题均返回退出码 2")
    print("[通过] fail-on-warn 双向正确；JSON 报告含 hint；GUID 候选清单可导出")
    print("[通过] 抑制规则按检查项与路径生效、对外汇报抑制条数、--no-ignore 可绕过、3 类非法规则被拦下")
    print("[通过] 基线对比：历史问题在严格模式下不阻塞，新增问题被识别；基线缺失/损坏返回退出码 2")
    print("[通过] 规格初始化向导可生成可直接使用的规格文件，支持输出到标准输出")
    print("[通过] 文件读取失败不崩溃、不静默：改为警告并明确说明「本轮未校验」")
    print("[通过] 冻结清单重复编号被检出；--freeze 路径写错时给出真实原因")
    print("[通过] 冲突参数组合（--baseline/--write-baseline/--init-spec 与 --scan-root）被显式拒绝")
    print("[通过] 抑制之后不谎报「干净」，结论里写明被抑制条数")
    print("[通过] 大日志尾部错误可解析（流式读取）；基线指纹不含 info 级结论")
    print("自检通过")
    return EXIT_OK


# ------------------------------------------------------------------ 批量模式

def write_init_spec(project_dir):
    """依据现有工程结构生成一份可用的规格文件内容。"""
    sub_dirs = []
    assets = os.path.join(project_dir, "Assets")
    if os.path.isdir(assets):
        for name in sorted(os.listdir(assets)):
            full = os.path.join(assets, name)
            if os.path.isdir(full) and not should_ignore_asset(name):
                sub_dirs.append("Assets/" + name)
    required = ["Assets"] + sub_dirs + ["Packages", "ProjectSettings"]
    common = ["Assets/Scripts/Editor", "Assets/Resources", "Assets/Plugins"]
    recommended = [d for d in common if not os.path.isdir(join_rel(project_dir, d))]
    return {
        "requiredDirs": required,
        "recommendedDirs": recommended,
        "requiredFiles": ["ProjectSettings/ProjectVersion.txt", "Packages/manifest.json"],
        "requireMetaForEveryAsset": True,
        "requireScenesInBuildSettings": True,
        "scanAbsolutePaths": True,
        "scanDanglingGuids": True,
        "danglingGuidLevel": "warn",
        "builtinGuidAllowlist": [],
        "extraGuidDirs": [],
        "requireFrozenDesign": False,
        "traceMarker": "@trace",
        "compileLogPath": "",
        "ignore": [],
    }


def find_projects(root, max_depth):
    found = []
    root = os.path.abspath(root)
    base_depth = root.rstrip(os.sep).count(os.sep)
    for dirpath, dirnames, _filenames in os.walk(root):
        depth = dirpath.rstrip(os.sep).count(os.sep) - base_depth
        if depth >= max_depth:
            dirnames[:] = []
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIR_NAMES]
        if os.path.isdir(os.path.join(dirpath, "Assets")) and \
                os.path.isdir(os.path.join(dirpath, "ProjectSettings")):
            found.append(dirpath)
            dirnames[:] = []
    return sorted(found)


def run_batch(args, spec, checks, freeze_path):
    root = os.path.abspath(args.scanRoot)
    if not os.path.isdir(root):
        print("[错误] 批量扫描根目录不存在: %s" % root)
        return EXIT_USAGE
    projects = find_projects(root, args.maxDepth)
    if not projects:
        print("[错误] 在 %s 下（深度 %d 内）没有发现 Unity 工程" % (root, args.maxDepth))
        return EXIT_USAGE

    aggregated = {"scanRoot": root, "generatedAt": time.strftime("%Y-%m-%d %H:%M:%S"),
                  "scriptVersion": SCRIPT_VERSION, "projects": []}
    worst = EXIT_OK
    total_ignored = 0
    print("===== 批量自检 =====")
    print("扫描根目录: %s" % root)
    print("发现 %d 个 Unity 工程" % len(projects))
    print()
    for project in projects:
        rep = Report()
        options = {"freeze": freeze_path, "compileLog": args.compileLog,
                   "dotnetBuild": args.dotnetBuild,
                   "emitGuidAllowlist": args.emitGuidAllowlist}
        ctx = Context(project, spec, rep, options)
        if args.noIgnore:
            ctx._ignore_rules = []
        internal_error = None
        try:
            run_checks(ctx, checks)
        except Exception as exc:  # noqa: BLE001 — 单个工程异常不该中断整批
            internal_error = exc
            rep.error("internal",
                      "本工程检查过程中出现内部异常，该工程结论不完整: %s" % exc)
        blocked = print_report(project, rep, args.failOnWarn, title="工程自检",
                               extra_lines=[ctx.ignored_summary()])
        print()
        payload = rep.to_dict(project)
        payload["ignored"] = ctx.ignored
        payload["internalError"] = str(internal_error) if internal_error else ""
        aggregated["projects"].append(payload)
        total_ignored += sum(ctx.ignored.values())
        if internal_error is not None:
            worst = EXIT_INTERNAL
        elif blocked and worst == EXIT_OK:
            worst = EXIT_FINDINGS
    total_err = sum(p["errorCount"] for p in aggregated["projects"])
    total_warn = sum(p["warningCount"] for p in aggregated["projects"])
    print("汇总: %d 个工程，合计错误 %d 项 / 警告 %d 项 / 已抑制 %d 条，结论: %s"
          % (len(projects), total_err, total_warn, total_ignored,
             "未通过" if worst else "通过"))
    internal_projects = [p["projectDir"] for p in aggregated["projects"] if p.get("internalError")]
    if internal_projects:
        print("其中 %d 个工程出现内部异常（结论不完整）: %s"
              % (len(internal_projects), ", ".join(internal_projects)))
    if args.jsonPath:
        out = os.path.abspath(args.jsonPath)
        try:
            with io.open(out, "w", encoding="utf-8") as fh:
                fh.write(json.dumps(aggregated, ensure_ascii=False, indent=2))
            print("JSON 报告已写入: %s" % out)
        except OSError as exc:
            print("[错误] JSON 报告写入失败: %s" % exc)
            return EXIT_USAGE
    return worst


# ------------------------------------------------------------------ 入口

def main(argv=None):
    parser = argparse.ArgumentParser(add_help=True)
    parser.add_argument("projectDir", nargs="?", help="Unity 工程根目录")
    parser.add_argument("--json", dest="jsonPath", default="")
    parser.add_argument("--spec", dest="specPath", default="")
    parser.add_argument("--freeze", dest="freezePath", default="",
                        help="设计冻结清单路径（可追溯性检查与阶段门禁）")
    parser.add_argument("--only", dest="only", default="", help="只跑指定检查项，逗号分隔")
    parser.add_argument("--skip", dest="skip", default="", help="跳过指定检查项，逗号分隔")
    parser.add_argument("--compile-log", dest="compileLog", default="", help="编译日志路径")
    parser.add_argument("--dotnet-build", dest="dotnetBuild", action="store_true",
                        help="若存在解决方案且 dotnet 可用，做真实编译")
    parser.add_argument("--emit-guid-allowlist", dest="emitGuidAllowlist", default="",
                        help="把未解析的 GUID 导出为候选白名单")
    parser.add_argument("--scan-root", dest="scanRoot", default="", help="批量扫描根目录")
    parser.add_argument("--max-depth", dest="maxDepth", type=int, default=3,
                        help="批量扫描的最大递归深度（默认 3）")
    parser.add_argument("--no-ignore", dest="noIgnore", action="store_true",
                        help="忽略规格里的抑制规则（用于审查抑制规则本身是否合理）")
    parser.add_argument("--baseline", dest="baselinePath", default="",
                        help="基线文件：只把基线里没有的问题算作新增并据此判定")
    parser.add_argument("--write-baseline", dest="writeBaselinePath", default="",
                        help="把当前全部结论写为基线文件，供后续对比")
    parser.add_argument("--init-spec", dest="initSpec", default="",
                        help="依据当前工程结构生成规格文件（传 - 表示输出到标准输出）")
    parser.add_argument("--fail-on-warn", dest="failOnWarn", action="store_true",
                        help="存在警告时也以退出码 1 结束（适合 CI）")
    parser.add_argument("--list-checks", dest="listChecks", action="store_true",
                        help="列出全部检查项后退出")
    parser.add_argument("--version", action="store_true")
    parser.add_argument("--selftest", action="store_true")
    args = parser.parse_args(argv)

    if args.version:
        print("unity-game-suite check_unity_project.py %s" % SCRIPT_VERSION)
        return EXIT_OK
    if args.listChecks:
        for c in CHECKS:
            print("%-16s %s" % (c["name"], c["summary"]))
        return EXIT_OK
    if args.selftest:
        return selftest()

    try:
        freeze_path = args.freezePath or None

        # 显式拒绝会静默失效的参数组合，避免使用者以为门禁生效而实际没有
        if args.scanRoot:
            conflicts = [name for name, val in
                         (("--baseline", args.baselinePath),
                          ("--write-baseline", args.writeBaselinePath),
                          ("--init-spec", args.initSpec)) if val]
            if conflicts:
                print("[错误] %s 不能与 --scan-root 同时使用：批量模式下每个工程需要各自的文件，"
                      "请先对单个工程执行，或去掉该参数" % " / ".join(conflicts))
                return EXIT_USAGE
        if args.scanRoot:
            rep = Report()
            spec = load_spec(args.specPath, rep)
            if spec is None:
                print_report(args.scanRoot, rep, args.failOnWarn)
                return EXIT_USAGE
            checks = select_checks(args.only, args.skip, rep)
            if checks is None:
                print_report(args.scanRoot, rep, args.failOnWarn)
                return EXIT_USAGE
            return run_batch(args, spec, checks, freeze_path)

        if not args.projectDir:
            print("用法: python check_unity_project.py <unity-project-dir> [选项]")
            print("      python check_unity_project.py --scan-root <dir> [选项]")
            print("      python check_unity_project.py --list-checks | --selftest | --version")
            return EXIT_USAGE

        project_dir = os.path.abspath(args.projectDir)
        if not os.path.isdir(project_dir):
            print("[错误] 工程目录不存在: %s" % project_dir)
            return EXIT_USAGE
        if not os.path.isdir(os.path.join(project_dir, "Assets")):
            print("[错误] 该目录下没有 Assets 文件夹，看起来不是 Unity 工程根目录: %s" % project_dir)
            return EXIT_USAGE

        rep = Report()
        spec = load_spec(args.specPath, rep)
        if spec is None:
            print_report(project_dir, rep, args.failOnWarn)
            return EXIT_USAGE
        checks = select_checks(args.only, args.skip, rep)
        if checks is None:
            print_report(project_dir, rep, args.failOnWarn)
            return EXIT_USAGE

        if args.initSpec:
            data = write_init_spec(project_dir)
            text = json.dumps(data, ensure_ascii=False, indent=2) + "\n"
            if args.initSpec == "-":
                print(text, end="")
            else:
                out = os.path.abspath(args.initSpec)
                try:
                    with io.open(out, "w", encoding="utf-8") as fh:
                        fh.write(text)
                except OSError as exc:
                    print("[错误] 规格文件写入失败: %s" % exc)
                    return EXIT_USAGE
                print("规格文件已生成: %s" % out)
            print("请人工确认必需目录清单后再使用；建议目录缺失只告警，不影响判定。")
            return EXIT_OK

        t0 = time.time()
        options = {"freeze": freeze_path, "compileLog": args.compileLog,
                   "dotnetBuild": args.dotnetBuild,
                   "emitGuidAllowlist": args.emitGuidAllowlist}
        ctx = Context(project_dir, spec, rep, options)
        if args.noIgnore:
            ctx._ignore_rules = []
        run_checks(ctx, checks)

        baseline_stats = None
        if args.baselinePath:
            base_tokens = load_baseline(os.path.abspath(args.baselinePath), rep)
            if base_tokens is None:
                print_report(project_dir, rep, args.failOnWarn, extra_lines=[ctx.ignored_summary()])
                return EXIT_USAGE
            baseline_stats = apply_baseline(rep, base_tokens)

        blocked = print_report(project_dir, rep, args.failOnWarn, baseline=baseline_stats,
                               extra_lines=[ctx.ignored_summary()])
        print("耗时 %.2f 秒" % (time.time() - t0))

        if args.writeBaselinePath:
            out = os.path.abspath(args.writeBaselinePath)
            try:
                n = save_baseline(out, rep)
                print("基线已写入: %s（%d 个指纹）" % (out, n))
            except OSError as exc:
                print("[错误] 基线写入失败: %s" % exc)
                return EXIT_USAGE
        if ctx.guid_allowlist_written:
            print("GUID 候选清单已写入: %s" % ctx.guid_allowlist_written)
        if args.jsonPath:
            out_path = os.path.abspath(args.jsonPath)
            payload = rep.to_dict(project_dir)
            payload["scriptVersion"] = SCRIPT_VERSION
            payload["ignored"] = ctx.ignored
            if baseline_stats is not None:
                payload["baseline"] = baseline_stats
            try:
                with io.open(out_path, "w", encoding="utf-8") as fh:
                    fh.write(json.dumps(payload, ensure_ascii=False, indent=2))
                print("JSON 报告已写入: %s" % out_path)
            except OSError as exc:
                print("[错误] JSON 报告写入失败: %s" % exc)
                return EXIT_USAGE
        return EXIT_FINDINGS if blocked else EXIT_OK
    except KeyboardInterrupt:
        print("[错误] 已中断")
        return EXIT_USAGE
    except Exception as exc:
        print("[错误] 自检脚本内部异常: %s" % exc)
        traceback.print_exc()
        return EXIT_INTERNAL


if __name__ == "__main__":
    sys.exit(main())
