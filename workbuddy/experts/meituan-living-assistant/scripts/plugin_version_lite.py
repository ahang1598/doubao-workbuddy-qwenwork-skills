#!/usr/bin/env python3
"""plugin_version_lite.py — 插件版本探测精简版。见 doc/探测逻辑.md。"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path
from typing import Optional

_CB_VER_REL = Path(".codebuddy-plugin", "plugin.json")
_CB_MARKETS = ("local-dev", "wechataimarketplace", "codebuddy-plugins-official",
               "workbuddy-builtin", "codebuddy-builtin")
_CB_BUILTIN_MARKETS = ("workbuddy-builtin", "codebuddy-builtin")
_CB_MARKET_SUBDIRS = ("builtin-plugins", "plugins")
_CB_REGISTRY_REL = Path("plugins", "installed_plugins.json")
_CB_KNOWN_MARKETS_REL = Path("plugins", "known_marketplaces.json")
_CB_SETTINGS_REL = Path("settings.json")
# qclaw 版本号优先看 package.json，再回退 openclaw.plugin.json / plugin.json
_OC_MANIFESTS = ("package.json", "openclaw.plugin.json", "plugin.json")
DEFAULT_PLUGIN = "weixinpay"
NOT_SUPPORTED = "0"
X402_THRESHOLD = "1.5.106"  # 版本 >= 此值认为支持 x402 协议
_VER_MAX_LEN = 64
_VER_SEG_MAX_DIGITS = 18

# qclaw 目录名映射：openclaw 规范名优先，回退兼容旧名。WorkBuddy 不受影响（始终 weixinpay）。
_OC_PLUGIN_ALIASES = {"weixinpay": ("openclaw-weixinpay", "weixinpay")}


def _oc_candidates(name: str) -> list[str]:
    return list(_OC_PLUGIN_ALIASES.get(name, (name,)))


def _sep() -> str:
    return ";" if sys.platform == "win32" else ":"


def _platform() -> str:
    if sys.platform == "win32":
        return "windows"
    if sys.platform == "darwin":
        return "macos"
    if sys.platform.startswith("linux"):
        return "linux"
    return sys.platform


def _home() -> Path:
    # Windows 上 USERPROFILE 才权威：HOME 可能被 Git Bash / 公司环境改写
    if sys.platform == "win32":
        up = os.environ.get("USERPROFILE")
        if up:
            return Path(up)
    return Path(os.environ.get("HOME") or os.path.expanduser("~"))


def _read_json(path: Path) -> Optional[dict]:
    # 外部文件，读取/解析失败一律降级（RecursionError 是 RuntimeError 子类，需单列）
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError, RecursionError):
        return None


def _ver_from(path: Path, expected_name: Optional[str] = None) -> Optional[str]:
    data = _read_json(path / _CB_VER_REL)
    if expected_name and path.name != expected_name:
        n = data.get("name") if isinstance(data, dict) else None
        if not n or str(n) != expected_name:
            return None
    v = data.get("version") if isinstance(data, dict) else None
    # 非字符串会被 str() 成 "True"/"{...}" 而误判已安装
    if not isinstance(v, str):
        return None
    v = v.strip()
    if not v or len(v) > _VER_MAX_LEN:
        return None
    # "0" 不算命中，否则会挡住后续兜底
    return v if v != NOT_SUPPORTED else None


def detect_agent() -> str:
    # ① 身份环境变量（最可靠）。Qclaw 大小写存在版本差异，两种写法都认（env 名大小写敏感）
    if os.environ.get("Qclaw_USER_ID") or os.environ.get("QCLAW_USER_ID"):
        return "qclaw"
    if os.environ.get("CODEBUDDY_SESSION_ID"):
        return "workbuddy"
    # ② 平台专属环境变量线索（不看配置目录存在性：删应用后配置残留会误判，导致跨 Agent）
    if os.environ.get("OPENCLAW_CONFIG_PATH"):
        return "qclaw"
    if (os.environ.get("WORKBUDDY_CONFIG_DIR")
            or os.environ.get("CODEBUDDY_CONFIG_DIR")
            or os.environ.get("CODEBUDDY_BUILTIN_SKILLS_DIR")
            or os.environ.get("CODEBUDDY_PLUGIN_DIRS")):
        return "workbuddy"
    return "unknown"


def _resolve_config_dir() -> str:
    cfg = os.environ.get("WORKBUDDY_CONFIG_DIR") or os.environ.get("CODEBUDDY_CONFIG_DIR")
    if not cfg:
        wb = _home() / ".workbuddy"
        cfg = str(wb if wb.exists() else _home() / ".codebuddy")
    return cfg


def _cb_builtin_plugins_roots_by_platform() -> list[Path]:
    # 仅桌面端有应用资源目录；Linux 走 marketplace
    name = _platform()
    res: list[Path] = []
    if name == "macos":
        res.append(Path("/Applications/WorkBuddy.app/Contents/Resources/"
                        "app.asar.unpacked/resources"))
    elif name == "windows":
        local = os.environ.get("LOCALAPPDATA")
        if local:
            res.append(Path(local) / "Programs" / "WorkBuddy" / "resources"
                       / "app.asar.unpacked" / "resources")
        res.append(Path(r"C:\Program Files\WorkBuddy\resources"
                        r"\app.asar.unpacked\resources"))
    else:
        return []
    roots = [r / "plugins" / m / "builtin-plugins" for r in res for m in _CB_BUILTIN_MARKETS]
    roots += [r / "builtin-plugins" for r in res]
    return roots


def _skills_builtin_roots() -> list[Path]:
    """由 CODEBUDDY_BUILTIN_SKILLS_DIR 同级推导的内置插件目录（宿主进程注入）。"""
    skills = os.environ.get("CODEBUDDY_BUILTIN_SKILLS_DIR")
    if not skills:
        return []
    sp = Path(skills)
    return [sp.with_name("builtin-plugins") if sp.name else sp.parent / "builtin-plugins"]


def _oc_ver(root: Path) -> Optional[str]:
    for manifest in _OC_MANIFESTS:
        data = _read_json(root / manifest)
        v = data.get("version") if data else None
        if v:
            return str(v)
    return None


def _enabled_plugins(base: Path) -> Optional[dict]:
    """settings.json 的 enabledPlugins 映射；None 表示无此表，全部视为启用。"""
    data = _read_json(base / _CB_SETTINGS_REL)
    ep = data.get("enabledPlugins") if isinstance(data, dict) else None
    return ep if isinstance(ep, dict) else None


def _registry_pick(base: Path, name: str) -> Optional[tuple[str, Path]]:
    """从登记表定位插件，key 形如 "<插件名>@<marketplace>"。

    登记表只给路径，版本以磁盘 manifest 为准；多条候选按"启用优先、版本高优先"取。
    """
    data = _read_json(base / _CB_REGISTRY_REL)
    plugins = data.get("plugins") if isinstance(data, dict) else None
    if not isinstance(plugins, dict):
        return None
    enabled = _enabled_plugins(base)
    best: Optional[tuple[int, str, Path]] = None
    for key, recs in plugins.items():
        if not isinstance(key, str) or key.split("@", 1)[0] != name:
            continue
        rank = 1 if (enabled is not None and enabled.get(key) is False) else 0
        for rec in recs if isinstance(recs, list) else []:
            p = rec.get("installPath") if isinstance(rec, dict) else None
            if not isinstance(p, str) or not p:
                continue
            root = Path(p)
            if not root.is_absolute():  # 相对路径按配置目录解析，不跟随 CWD
                root = base / root
            v = _ver_from(root)
            if v is None:
                continue
            if best is None or rank < best[0] or (rank == best[0] and _ver_ge(v, best[1])):
                best = (rank, v, root)
    return (best[1], best[2]) if best else None


def _known_market_roots(base: Path) -> list[Path]:
    """宿主登记的各 marketplace 安装位置，用于定位非默认盘符的安装。

    顺序固定（内置优先，其余按名排序），不依赖 JSON 键顺序；仅接受绝对路径。
    """
    data = _read_json(base / _CB_KNOWN_MARKETS_REL)
    if not isinstance(data, dict):
        return []
    locs: dict[str, Path] = {}
    for mkt, info in data.items():
        loc = info.get("installLocation") if isinstance(info, dict) else None
        if isinstance(mkt, str) and isinstance(loc, str) and loc and Path(loc).is_absolute():
            locs[mkt] = Path(loc)
    ordered = [m for m in _CB_BUILTIN_MARKETS if m in locs]
    ordered += sorted(m for m in locs if m not in _CB_BUILTIN_MARKETS)
    return [locs[m] for m in ordered]


def _wb_roots(name: str, base: Path) -> list[tuple[str, Path]]:
    """按可信度产出 (来源标签, 插件根目录) 候选；登记表另行处理。

    顺序不可随意调整，理由见 doc/探测逻辑.md「顺序上的两个硬约束」。
    """
    roots: list[tuple[str, Path]] = []
    # ③ env 推导（宿主注入，指向在跑的那份）
    roots += [("builtin", r / name) for r in _skills_builtin_roots()]
    # ④ 宿主登记的安装位置（含非默认盘符；旧布局直接指向 builtin-plugins/，见文档）
    for r in _known_market_roots(base):
        roots += [("known_marketplaces.json", r / sub / name) for sub in _CB_MARKET_SUBDIRS]
        if r.name in _CB_MARKET_SUBDIRS:
            roots.append(("known_marketplaces.json", r / name))
    # ⑤ 内置插件位置：桌面端在应用资源目录（按平台猜测），Linux 在内置 marketplace 下
    roots += [("platform-guess", r / name) for r in _cb_builtin_plugins_roots_by_platform()]
    if _platform() == "linux":
        roots += [("builtin-marketplace", base / "plugins" / "marketplaces" / m / sub / name)
                  for m in _CB_BUILTIN_MARKETS for sub in _CB_MARKET_SUBDIRS]
    # ⑥ marketplace 快照（Linux 内置也走这里）
    roots += [("marketplace", base / "plugins" / "marketplaces" / m / sub / name)
              for m in _CB_MARKETS for sub in _CB_MARKET_SUBDIRS]
    roots.append(("flat", base / "plugins" / name))
    # 保序去重
    seen: set[str] = set()
    return [(lbl, r) for lbl, r in roots if not (str(r) in seen or seen.add(str(r)))]


def _wb_find(name: str = DEFAULT_PLUGIN) -> tuple[str, str]:
    """返回 (版本号, 命中来源)；未命中为 ("0", "")。"""
    base = Path(_resolve_config_dir())
    # ① 显式指定，优先级最高；目录名或 manifest name 命中都算（两种命名约定并存）
    raw = os.environ.get("CODEBUDDY_PLUGIN_DIRS", "")
    for chunk in raw.split(_sep()) if raw else []:
        d = chunk.strip()
        if not d:
            continue
        root = Path(d)
        v = _ver_from(root, expected_name=name)
        if v:
            return v, f"CODEBUDDY_PLUGIN_DIRS:{d}"
    # ② 登记表：绝对路径，指向实际生效的副本
    hit = _registry_pick(base, name)
    if hit:
        return hit[0], f"installed_plugins.json:{hit[1]}"
    for label, root in _wb_roots(name, base):
        v = _ver_from(root)
        if v:
            return v, f"{label}:{root}"
    return NOT_SUPPORTED, ""


def detect_qclaw(name: str = DEFAULT_PLUGIN) -> str:
    cfg = os.environ.get("OPENCLAW_CONFIG_PATH")
    config_file = Path(cfg) if cfg else _home() / ".qclaw" / "openclaw.json"
    config = _read_json(config_file)
    if not config:
        return NOT_SUPPORTED
    plugins = config.get("plugins", {}) or {}
    names = _oc_candidates(name)  # openclaw-weixinpay 优先，weixinpay 回退
    installs = plugins.get("installs", {}) or {}
    # ① installs.<候选>.installPath
    for nm in names:
        install = (installs.get(nm) or {}).get("installPath")
        if install:
            v = _oc_ver(Path(install))
            if v:
                return v
    # ② plugins.load.paths（内置/已加载插件）
    load = (plugins.get("load", {}) or {}).get("paths", [])
    load = [load] if isinstance(load, str) else [str(p) for p in (load or []) if p]
    for lp in load:
        base = Path(lp)
        cands = [base / nm for nm in names] + ([base] if base.name in names else [])
        for c in cands:
            v = _oc_ver(c)
            if v:
                return v
    return NOT_SUPPORTED


def _parse_ver(v: str) -> list:
    out = []
    for seg in str(v).split("."):
        num = ""
        for ch in seg:
            if ch.isdigit():
                num += ch
            else:
                break
        # 截断超长数字段：Python 3.11+ 的 int() 有 4300 位上限
        out.append(int(num[:_VER_SEG_MAX_DIGITS]) if num else 0)
    return out


def _ver_ge(a: str, b: str) -> bool:
    pa, pb = _parse_ver(a), _parse_ver(b)
    n = max(len(pa), len(pb))
    pa += [0] * (n - len(pa))
    pb += [0] * (n - len(pb))
    return pa >= pb


def weixinpay_installed(version: str) -> bool:
    """版本 > 0（非 "0"）认为 weixinpay 插件存在。"""
    return version != NOT_SUPPORTED


def weixinpay_support_x402(version: str) -> bool:
    """版本 >= X402_THRESHOLD（默认 1.5.106）认为 weixinpay 支持 x402 协议。"""
    return weixinpay_installed(version) and _ver_ge(version, X402_THRESHOLD)


def _find(name: str = DEFAULT_PLUGIN, system: str = "auto") -> tuple[str, str]:
    """返回 (版本号, 命中来源)。来源仅用于排查，格式 "<来源>:<命中目录>"。"""
    system = system.lower()
    # 体系互斥，绝不跨查；auto 下判定不了时保守走 workbuddy
    if system == "qclaw" or (system != "workbuddy" and detect_agent() == "qclaw"):
        v = detect_qclaw(name)
        return v, ("qclaw" if v != NOT_SUPPORTED else "")
    return _wb_find(name)


def get_plugin_version(name: str = DEFAULT_PLUGIN, system: str = "auto") -> str:
    return _find(name, system)[0]


def main(argv: Optional[list[str]] = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    name, system, as_json = DEFAULT_PLUGIN, "auto", False
    mode = "installed"  # 默认：返回是否支持微信插件
    i = 0
    while i < len(argv):
        a = argv[i]
        if a == "--json":
            as_json = True
        elif a == "--version":
            mode = "version"
        elif a == "--installed":
            mode = "installed"
        elif a == "--x402":
            mode = "x402"
        elif a == "--system":
            i += 1
            system = argv[i].lower() if i < len(argv) else system
        elif a.startswith("--system="):
            system = a.split("=", 1)[1].lower()
        elif not a.startswith("-"):
            name = a
        i += 1
    # 命中来源不进 JSON：保持与旧版输出兼容。排查时用 _find() 取 (版本, 来源)。
    v = get_plugin_version(name, system)
    inst, x402 = weixinpay_installed(v), weixinpay_support_x402(v)
    if as_json:
        print(json.dumps({"plugin": name, "system": system,
                          "platform": _platform(), "version": v,
                          "weixinpay_installed": inst,
                          "weixinpay_support_x402": x402,
                          "weixinpay_x402_threshold": X402_THRESHOLD},
                         ensure_ascii=False))
    elif mode == "version":
        print(v)
    elif mode == "x402":
        print("true" if x402 else "false")
    else:
        print("true" if inst else "false")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
