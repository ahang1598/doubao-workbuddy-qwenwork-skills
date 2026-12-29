# 1.7.3 生产环境验收

本文件区分可在 ZIP 内自动验证的项目和必须在目标主机完成的项目。任何 `unavailable`、`blocked` 或 `manual_required` 都不能解释为通过。

## 1. 自动验收入口

在插件根目录执行：

```bash
python tests/production_acceptance.py
```

脚本会生成 `tests/production-acceptance-1.7.3-final.json`，检查：

- 专家包静态结构，包括 `plugin.json`、`manifest.yaml` 版本一致性、Agent/Skill 入口、Skill frontmatter 和 PNG 头像。
- 使用 Playwright/Chromium 打开脚本实际生成的预览 HTML，分别检测 WebGL context、Three.js CDN 请求和预览渲染结果。
- 探测 OrcaSlicer / Creality Print 可执行文件，但不自动启动 GUI，也不把命令存在当作切片成功。
- 使用实际 `manifold3d` 和 `rtree` 后端运行已知答案的相交体积、表面间隙和拔出曲线测试。
- 将 WorkBuddy 宿主加载明确标为 `manual_required`，因为宿主应用不在该 Python 进程中。

可跳过浏览器测试：

```bash
python tests/production_acceptance.py --skip-browser
```

## 2. WorkBuddy 宿主验收

必须在目标 WorkBuddy 环境手动执行：

1. 导入当前版本的专家包 ZIP（`plugin.json` 中的 `version` 字段为准）。
2. 确认专家名称、头像、中文描述和四个 Skill 均正确显示。
3. 新建对话，分别触发建模、切片/打印、设计规则查询、模型搜索四个 Skill。
4. 检查 Agent 是否能读取 Skill 指令，调用正确脚本，并在用户工作目录生成产物。
5. 重新打开专家包或新建会话，确认没有旧版本路径、旧 Skill 缓存或缺失文件问题。

宿主验收通过后，应由操作者在验收 JSON 中把 `workbuddy_host_load.status` 更新为 `pass`，并填写 WorkBuddy 版本、操作系统、测试日期和证据说明。不能由本地 ZIP 静态检查代替。

## 3. 浏览器与 WebGL 验收

自动脚本会生成一个 10 mm 立方体 STL，生成 HTML 预览并在 Chromium 中打开。只有同时满足以下条件才记为 `pass`：

- 浏览器成功创建 WebGL 1 或 WebGL 2 context。
- Three.js 与 OrbitControls / STLLoader 从固定版本 CDN 成功加载。
- 页面隐藏“正在加载”状态，并创建实际模型 canvas。

`blocked` 通常表示浏览器策略、GPU/WebGL 或 CDN 网络不可用。应在目标用户浏览器中重新运行脚本；不能仅凭 HTML 文件存在判定预览可用。

## 4. 切片器验收

默认仅检测 OrcaSlicer / Creality Print 的可执行文件是否存在。真实 CLI 切片需要当前版本的完整机器、工艺和耗材配置档案。先依据本机 `--help` 确认参数，再显式传入命令：

```bash
python tests/production_acceptance.py \
  --slicer-cli "/absolute/path/to/orca-slicer" \
  --slicer-args-json '["<本机版本确认过的参数>","{input}","--outputdir","{output_dir}"]'
```

`{input}` 会替换为测试立方体 STL，`{output_dir}` 会替换为临时目录。参数数组中必须包含 `{input}` 和 `{output_dir}` 或 `{output}`。请将完整配置档案路径和必要的机型参数放入参数数组。只有进程退出码为 0 且临时目录内出现非空 `.gcode` / `.gco` 文件才记为通过。

该测试不连接打印机、不上传 G-code、不启动打印。Creality Print GUI 需在目标桌面环境中手动打开模型、执行切片并确认切片预览；GUI 可启动不等于切片成功。

## 5. 装配几何后端验收

自动脚本要求真实依赖可用，并执行以下已知几何测试：

- 两个 10×10×10 mm 立方体相互错开 5 mm，交集体积应为 500 mm³。
- 两个 10 mm 立方体表面间隔 1 mm，双向采样最小距离应落在冒烟测试容差范围。
- 4 mm 立方体沿 X 方向拔出 8 mm，拔出曲线末端交集体积应为 0。

`manifold3d` 缺失时，布尔与拔出检查为 `unavailable`；`rtree` 缺失时，最近表面距离为 `unavailable`。安装依赖后必须在目标 Python 虚拟环境中重新执行。几何冒烟测试通过不代表真实装配强度、插入力、抗拔力、疲劳或打印公差通过。

## 6. 状态解释

| 状态 | 含义 |
|---|---|
| `pass` | 对应自动检查真实执行并通过 |
| `fail` | 检查执行了，但结果不符合预期 |
| `blocked` | 目标能力受浏览器策略、WebGL、网络或环境限制，未能完成验证 |
| `unavailable` | 缺少应用、依赖或运行条件，未执行对应检查 |
| `detected_unverified` | 发现应用/CLI，但没有执行真实切片 |
| `manual_required` | 必须由目标 WorkBuddy/GUI 操作者完成 |
| `not_run` | 操作者显式跳过 |

总体状态只有所有必需自动检查和宿主验收均为 `pass` 时才是 `pass`。其余情况均为 `partial_runtime_validation` 或 `fail`。
