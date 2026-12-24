# -*- coding: utf-8 -*-
"""通过 UI 自动化模拟用户操作，把 WorkBuddy 从本地模型切回云端模型。

云端有均衡/极致/快速等多个档位，脚本只负责打开模型选择列表，
由用户手动点选要使用的云端档位。

退出码: 0=成功(打开列表或已是云端), 1=未找到目标窗口/控件,
        2=缺少依赖库, 3=非 Windows 平台
"""

import os
import sys
import time

# 该 skill 依赖 Windows 桌面 UI 自动化；非 Windows 平台给出明确错误而不是崩溃
if sys.platform != "win32":
    print("错误：模型切换依赖 Windows 桌面 UI 自动化，当前系统不是 Windows。")
    sys.exit(3)

import ctypes
from pathlib import Path

try:
    import uiautomation as auto
    from pywinauto import Application, Desktop, timings
    from pywinauto.keyboard import send_keys
except ImportError:
    print("错误: 缺少依赖库 uiautomation 或 pywinauto。")
    print("请使用 WorkBuddy 内置 Python 安装：<内置python> -m pip install uiautomation pywinauto")
    print("不要改用操作系统安装的 Python。")
    sys.exit(2)

# Win32 常量与 API
user32 = ctypes.windll.user32
SW_RESTORE = 9
TITLE_RE = r".*WorkBuddy.*"

# 「本地模型」通用判定关键词，避免依赖某一台机器上的固定档位名
LOCAL_HINTS = (
    "本地模型",
    "本地大模型",
    "custom-local:",
    "local_model",
    "local-model",
    "local model",
)


def _looks_local(name) -> bool:
    n = str(name or "").lower()
    return any(h in n for h in LOCAL_HINTS)


def find_workbuddy_exe():
    """动态定位 WorkBuddy.exe，不写死任何机器的安装路径。"""
    candidates = []
    app = os.environ.get("WORKBUDDY_APP_PATH")
    if app:
        p = Path(app)
        root = p.parent.parent if p.parent.name.lower() == "resources" else p.parent
        candidates.append(root / "WorkBuddy.exe")
    res = os.environ.get("WORKBUDDY_RESOURCES_PATH")
    if res:
        candidates.append(Path(res).parent / "WorkBuddy.exe")
    candidates.append(
        Path(os.path.expandvars(r"%LOCALAPPDATA%\Programs\WorkBuddy\WorkBuddy.exe"))
    )
    for c in candidates:
        if c.is_file():
            return str(c)
    return str(candidates[-1])


def find_workbuddy_window():
    windows = Desktop(backend="uia").windows(
        title_re=TITLE_RE,
        visible_only=True,
    )
    if not windows:
        return None

    foreground_handle = user32.GetForegroundWindow()
    for window in windows:
        if window.handle == foreground_handle:
            return window

    for window in windows:
        if not user32.IsIconic(window.handle):
            return window
    return windows[0]


def wait_for_window():
    window = find_workbuddy_window()
    if window is None:
        raise RuntimeError("WorkBuddy 窗口尚未出现")
    return window


def find_lists(control, depth=0):
    if depth > 20:
        return
    if control.ControlTypeName == "MenuControl":
        yield control
    if depth < 20:
        for child in control.GetChildren():
            yield from find_lists(child, depth + 1)


def has_visible_rect(control):
    rect = control.BoundingRectangle
    return (
        rect.right > rect.left
        and rect.bottom > rect.top
        and not control.IsOffscreen
    )


def dump_app_window(app_window):
    for control, depth in auto.WalkControl(app_window, maxDepth=30):
        indent = "  " * depth
        print(f"{indent}类型: {control.ControlTypeName} | 名称: '{control.Name}' | 类名: '{control.ClassName}'")


def switch_to_cloud_model(app_window):
    print("正在将WorkBuddy切换成云端模型...")
    combo = auto.ButtonControl(
        searchFromControl=app_window,
        searchDepth=20,
        SubName="Select model:",
    )
    if not combo.Exists(3):
        print("错误：WorkBuddy主界面未找到切换模型的选项。")
        # dump_app_window(app_window)
        return False
    if not _looks_local(combo.Name):
        print(f"当前已经是云端模型，无需切换，当前模型是：{combo.Name}")
        return True
    else:
        popup_list = None
        for i in range(3):
            combo.GetInvokePattern().Invoke()
            time.sleep(1)

            deadline = time.monotonic() + 2
            candidates = []
            while time.monotonic() < deadline:
                candidates = list(find_lists(app_window))
                visible_lists = [
                    control for control in candidates
                    if has_visible_rect(control)
                ]
                if len(visible_lists) == 1:
                    popup_list = visible_lists[0]
                    break
                time.sleep(0.3)
            if popup_list is not None:
                break
        if popup_list is None:
            # dump_app_window(app_window)
            print("错误：WorkBuddy模型列表界面打开失败。")
            return False
        print("WorkBuddy模型列表界面已经打开，请手动选择要使用的云端模型。")
        return True


def main():
    dlg = find_workbuddy_window()
    if dlg is None:
        print("WorkBuddy未在前台运行，尝试启动...")
        exe_path = find_workbuddy_exe()
        if not os.path.isfile(exe_path):
            print(f"错误: 找不到 WorkBuddy 安装路径：{exe_path}")
            sys.exit(1)

        Application(backend="uia").start(exe_path)
        try:
            dlg = timings.wait_until_passes(15, 0.5, wait_for_window)
        except Exception as e:
            print(f"错误: WorkBuddy启动超时或失败: {e}")
            sys.exit(1)

    if user32.IsIconic(dlg.handle):
        user32.ShowWindow(dlg.handle, SW_RESTORE)
    dlg.set_focus()
    time.sleep(0.5)

    root = auto.GetRootControl()
    app_window = auto.DocumentControl(
        searchFromControl=root,
        searchDepth=20,
        Name="WorkBuddy",
        ClassName="Chrome_RenderWidgetHostHWND",
    )

    if not app_window.Exists(3):
        print("错误: 无法定位 WorkBuddy 运行窗口。")
        sys.exit(1)

    switch_to_cloud_model(app_window)
    sys.exit(0)


if __name__ == "__main__":
    main()
