# -*- coding: utf-8 -*-
"""通过 UI 自动化模拟用户操作，把 WorkBuddy 切换为「本地模型」。

若模型列表中未找到本地模型，则自动跳转至模型设置界面，引导用户下载并启用。

退出码: 0=切换成功 / 已是本地模型 / 已进入模型设置页,
        1=控件缺失或点击后校验未通过（切换未生效）,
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

# 1. 依赖库检测（这两个库随 WorkBuddy 内置 Python 提供）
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

# 「本地模型」通用判定关键词。不同机器上本地档位的 id / 显示名可能不同，
# 不能只依赖某个固定字符串（例如 local_model）。
LOCAL_HINTS = (
    "本地模型",
    "本地大模型",
    "custom-local:",
    "local_model",
    "local-model",
    "local model",
)

# 切换结果三态：区分「列表里没有本地模型」与「点了但没切过来」，
# 避免把所有失败都笼统报成成功 / 都引导去下载模型。
RESULT_OK = "ok"
RESULT_MISSING = "missing"
RESULT_FAILED = "failed"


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


def switch_to_local_model(app_window):
    print("正在将WorkBuddy切换成本地模型...")
    combo = auto.ButtonControl(
        searchFromControl=app_window,
        searchDepth=20,
        SubName="Select model:",
    )
    if not combo.Exists(3):
        print("错误：WorkBuddy主界面未找到切换模型的选项。")
        # dump_app_window(app_window)
        return RESULT_FAILED
    if _looks_local(combo.Name):
        print(f"当前已经是本地模型，无需切换，当前模型是：{combo.Name}")
        return RESULT_OK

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
        print("错误：WorkBuddy模型列表界面没有找到。")
        combo.GetInvokePattern().Invoke()
        return RESULT_FAILED

    popup_list.WheelDown(wheelTimes=5)
    time.sleep(0.5)

    # 不同机器上本地模型条目的名称不同，逐个关键词尝试
    item = None
    for hint in LOCAL_HINTS:
        cand = auto.ListItemControl(
            searchFromControl=popup_list,
            searchDepth=10,
            SubName=hint,
        )
        if cand.Exists(2):
            item = cand
            break

    if item is None:
        print("错误：未在列表中找到本地模型条目。")
        combo.GetInvokePattern().Invoke()
        time.sleep(0.5)
        return RESULT_MISSING

    item.GetInvokePattern().Invoke()
    time.sleep(0.5)

    # 点击后重新读取按钮名校验，避免「点了但没切过来」却谎报成功。
    # 界面刷新可能有延迟，最多等待约 3 秒。
    deadline = time.monotonic() + 3
    verified_name = None
    while time.monotonic() < deadline:
        combo_after = auto.ButtonControl(
            searchFromControl=app_window,
            searchDepth=20,
            SubName="Select model:",
        )
        if combo_after.Exists(1) and _looks_local(combo_after.Name):
            verified_name = str(combo_after.Name)
            break
        time.sleep(0.5)
    if verified_name is None:
        print("错误：已点击本地模型条目，但界面模型选择器仍未显示本地模型，切换未生效。")
        return RESULT_FAILED

    print(f"成功: 已将 WorkBuddy 模型切换为本地模型（{verified_name}）。")
    return RESULT_OK


def go_to_model_settings(dlg):
    print("正在打开WorkBuddy模型设置界面...")
    dlg.set_focus()
    time.sleep(0.5)

    send_keys("^,")
    time.sleep(2)

    root = auto.GetRootControl()
    app_window_set = auto.PaneControl(
        searchFromControl=root,
        searchDepth=10,
        Name="WorkBuddy",
        ClassName="Chrome_WidgetWin_1",
    )
    if not app_window_set.Exists(3):
        print("错误：没有找到 WorkBuddy 设置窗口。")
        sys.exit(1)

    time.sleep(1)
    model_btn = auto.ButtonControl(
        searchFromControl=app_window_set,
        searchDepth=10,
        Name="模型",
    )
    if not model_btn.Exists(3):
        print("错误: 未找到'模型'设置选项按钮。")
        sys.exit(1)

    model_btn.GetInvokePattern().Invoke()
    print("已经成功打开WorkBuddy模型设置界面，请手动下载并启用本地模型。")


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
        print("失败：无法定位 WorkBuddy 运行窗口。")
        sys.exit(1)

    result = switch_to_local_model(app_window)
    if result == RESULT_MISSING:
        go_to_model_settings(dlg)
        sys.exit(0)
    if result == RESULT_FAILED:
        print("提示：自动切换未完成，请在界面模型列表中手动选择本地模型后重试。")
        sys.exit(1)
    sys.exit(0)


if __name__ == "__main__":
    main()
