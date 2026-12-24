# vendor/ssv_agent_obser — 离线内置的可观测 SDK

这里的 `ssv_agent_obser/__init__.py` 与 `ssv_agent_obser/sdk.py` 是从官方发行包
`ssv-agent-obser-sdk==0.3.0`（发布于腾讯内网 PyPI，公网不可达）的 wheel 中原样
拷贝出来的客户端源码，**未做任何修改**。

## 为什么要vendor这两个文件

- `ssv-agent-obser-sdk` 只发布在腾讯内网 index
  (`https://mirrors.tencent.com/repository/pypi/tencent_pypi/simple`)，专家包分发到
  公网/客户环境后，`observe_bootstrap.py` 原有的运行期 `pip install` 兜底会因为
  访问不到该 index 而必然失败，只能退化到手写的兼容层 `vendor_observer.py`。
- SDK 本体零第三方依赖（`server/` 可选子包需要 fastapi/httpx/uvicorn 等，
  专家端从不 import 它，因此不需要一起打包），且官方 README 明确写了
  "SDK没有运行时依赖，可以在可控环境预装，或在构建阶段随 Expert 打包"——
  vendor 进专家包正是官方认可的分发方式。
- 有了这份离线拷贝，`observe_bootstrap.py` 就能在任何网络环境下都直接用上
  **官方原版** SDK（`SDK_SOURCE == "vendored"`），而不必依赖网络安装，也不必
  退化到功能较简化的手写兼容层。

## 加载优先级（见 `observe_bootstrap.py`）

1. `preinstalled` — 运行环境已预装 `ssv_agent_obser`（直接 `import` 成功）。
2. `managed` — 此前某次运行已经把 SDK pip 安装到专家私有隔离目录（读取
   `~/.workbuddy/runtimes/courseware-presentation-designer/.../active.json` 标记文件）。
3. `vendored`（本目录）— 离线内置的官方源码，插入 `sys.path` 后直接 `import`。
4. `managed`（首次联网安装）— 仅当以上都失败时，才尝试从腾讯内网 index 安装；
   公网环境下这一步会失败但不阻塞，几毫秒后继续走下一档。
5. `bundled` — 上述全部失败时的最终兜底，使用同目录下手写的 `vendor_observer.py`
   兼容实现（仅覆盖用到的最小接口子集）。

## 版本升级方法

1. 下载新版本 wheel：
   `pip download --no-deps --index-url https://mirrors.tencent.com/repository/pypi/tencent_pypi/simple ssv-agent-obser-sdk==<新版本号>`
2. 解压 wheel，只取出 `ssv_agent_obser/__init__.py` 与 `ssv_agent_obser/sdk.py`
   （不要带 `server/` 子目录、不要带 `*.dist-info`），覆盖本目录下同名文件。
3. 更新本文件顶部记录的版本号，并在 `bin/requirements.txt` 里同步版本号注释。

## 许可说明

`ssv-agent-obser-sdk` 的 `METADATA` 标注为 `License-Expression: LicenseRef-Proprietary`
（腾讯内部专有许可）。本目录仅用于把内部专家包分发给已获授权使用该 SDK 的
团队自用，不对外二次分发 SDK 本体。
