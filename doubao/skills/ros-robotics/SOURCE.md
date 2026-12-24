# ROS 机器人集成与联调助手 — 来源与审计

- 类型：MIT 规范化衍生版，非上游原版；检索日期 2026-10-09。
- Skill：ros-robotics
- 独立源入口：https://github.com/wzyn20051216/ros-robotics-skill/blob/a07713a746f73c4dd1816389c95bb71a057ef13c/SKILL.md
- 仓库：https://github.com/wzyn20051216/ros-robotics-skill
- 固定提交：a07713a746f73c4dd1816389c95bb71a057ef13c
- MIT证据：https://github.com/wzyn20051216/ros-robotics-skill/blob/a07713a746f73c4dd1816389c95bb71a057ef13c/LICENSE；LICENSE原文字节未修改，SHA-256 `8a7fb335503183c94b887ed597f331a54f1f6ddcc5da0fa19c6795e61be9df6a`。
- 来源仓库 GitHub Stars：61（2026-10-09）；证据 `research\wzyn20051216__ros-robotics-skill\inventory.json`。不是Skill收藏人数。
- 类别/关键词：工程 / engineering
- 语言：中文及英文；地域/标准：ROS REP/包接口约定，适用于对应ROS版本；不属地区法规。
- 准入：入口、许可、独立边界和依赖静态审计通过；有具体工作步骤、专业规则和可核验产物。
- 输入：ROS工作区、package.xml/CMake/launch、TF和topic日志、bag数据
- 流程：离线识别→一致性检查→按ROS版本选参考→TF/时间/QoS诊断→最小修复与回归
- 输出：工作区问题报告、launch/YAML/代码修改草稿和回归命令
- 相似度：中（基于用户名称/简述的初筛）；最近项 embedded-dev / embedded-agent-skills / embedded-iot-mentor。主流程为ROS图、TF/QoS和导航规划的整机软件集成；micro-ROS为可选配套，非外设固件主流程。
- 确认门禁：已具备（本规范化版）；纯分析无需额外确认，具体高风险执行必须即时确认。
- 边界置信度：高（独立SKILL.md与配套逐路径核对）；文件/名称冲突：无。
- 验证边界：本次不运行下载的脚本、测试、商业求解器、机器人或实验；Python仅AST语法检查。

## 实质修改

- description规范为单行普通标量且不超过200字符；保留原name。
- 新增OPERATING-BOUNDS.md及入口强制引用，明确依赖、即时确认、失败恢复和证据边界。
- 新增SOURCE.md、逐文件来源与SHA-256清单；保留原MIT许可证原文。
- 独立包仅保留主入口所路由的20份参考、2个静态脚本与agents配置；省略安装器、仓库维护/发布脚本、测试和可选TF脚本，详见omitted-files.json。
- 将默认rosdep建议改为只读check；参考文档增加操作门禁引用；Docker示例禁用privileged。
- 不承诺ROS发行版示例命令跨版本直接可用；不默认联网ROS图或控制真机。
- agents默认Prompt缩短至100字符内，保持入口身份。
- 随包专业参考/README/测试说明页增加操作边界链接；原科学内容与历史记录除列明项外保留。

## External dependency findings

依赖审计分类：通过（本包已声明并设置执行控制；外部环境可用性须使用时核对）。
本Skill没有强制API/MCP服务；可选平台和工具如下，不能解释为无依赖。

| 依赖 | 必要性 | 用途 | 认证 | 数据外发 | 网络与费用 | 访问方式 | 副作用 | 控制 | 失败行为 | 证据 |
|---|---|---|---|---|---|---|---|---|---|---|
| 用户提供的本地工单、台账、照片或模型文件 | 必需输入 | 按任务读取并生成分析/计划草稿 | 无需账号，不读取凭据 | 包内无外发代码；如宿主使用云模型，其传输受宿主配置控制，需对敏感数据脱敏 | Skill 无强制联网及新增服务费用 | 读输入；仅在批准工作区新建产物 | 可创建报告/配置；不自动回写业务系统 | OPERATING-BOUNDS.md；覆盖/上传/发布须即时确认 | 缺数据列缺口，不伪造；局部产物标未完成，不自动覆盖重试 | SKILL.md；OPERATING-BOUNDS.md |
| Python 3；可选PyYAML | 离线脚本必需；YAML库可选 | 只读识别工作区与一致性检查 | 无 | 无脚本外发；stdout可能含文件路径 | 无需网络，PyYAML缺失退回基础检查 | 读取用户选定工作区 | 输出诊断；不执行setup.py/CMake或建议命令 | 限制输入目录；脚本输出仅作建议 | 不可读/XML损坏可能中止；报告缺口，不能当作检查通过 | scripts/detect_ros_workspace.py；scripts/check_ros_workspace_consistency.py |
| ROS1/ROS2、catkin/colcon/ament、rosdep；apt/pip/snap/choco | 构建与运行时按任务选择 | 包构建、依赖解析、接口和导航运行 | 本地用户权限；安装可能需要管理员，不能默认提权 | 安装访问软件源传包名/版本/IP；ROS图可发送传感器、地图和控制消息 | 下载和DDS网络；本地构建算力 | 构建写build/install/log；运行可改变机器人状态 | 安装、source工作区脚本、launch/service/action/pub、控制器切换或bag回放有执行副作用 | 先离线；rosdep check；任何安装/联网图接入/真机运行按门禁；核对急停/限速/隔离 | 立即停止受影响节点的计划须先确认；保留日志，不自动重启/提权 | SKILL.md；references/ros1-catkin.md；references/ros2-colcon.md；references/navigation2.md；references/ros2-control.md |
| Gazebo、MoveIt2、Nav2、SLAM、DDS/RMW、micro-ROS；Docker | 功能分支可选 | 仿真、运动规划、多机通信、嵌入式桥接及容器化 | 本地软件/设备权限；Docker组权限可影响宿主 | DDS/bridge传机器人状态；镜像源获取镜像和请求元数据 | 本地仿真算力；网络和镜像下载 | 可读写设备、挂载目录和配置 | 机器人动作、端口暴露、Docker挂载、服务启停与设备访问 | 仅隔离模拟默认；禁止privileged和盲用host网络；精确设备白名单；运行即时确认 | 隔离失败停止，不以关闭防火墙/增权作为自动修复 | references/gazebo-simulation.md；references/moveit2.md；references/docker-ros.md；references/dds-qos-networking.md；references/multi-robot.md |
| rosbag2/MCAP、RViz、Foxglove/foxglove_bridge、PlotJuggler | 可选诊断 | 读取或采集机器人日志、可视化 | 离线无需账户；外部/云端功能按实际服务另审 | WebSocket可能传传感器/相机/地图；上传需额外审查 | 离线可用；实时桥接需网络，云端可能收费 | 读bag；录制写文件；回放向ROS图发布消息 | 磁盘写入、敏感数据采集、控制消息回放和监听端口 | 默认离线最小话题；禁止未授权全量录制和对外监听；回放先隔离控制主题 | 记录超时/容量限制；不自动上传、删除或覆盖旧bag | references/rosbag-diagnostics.md；references/foxglove-visualization.md |
| GitHub Actions、Codecov、Docker registry、SSH/rsync、bloom | 可选CI/CD示例 | 远端构建、覆盖率、发布和机器人部署 | GITHUB_TOKEN/CODECOV_TOKEN/SSH密钥由用户配置，禁止读取或展示 | 源码、日志、覆盖率、镜像及构建产物 | 远端平台额度/计费；需网络 | 远端写入/部署/重启 | 上传、发布、覆盖机器人文件、重启服务 | 默认只生成CI草稿；所有外发/部署即时确认；凭据最小权限 | 部分部署失败停下列明状态；回滚需已确认备份，不自动重启 | references/ros2-cicd.md |


## Entrypoint map

独立根 `ros-robotics/`，唯一入口 `ros-robotics/SKILL.md`。
保持原配套子目录；共享LICENSE明确继承自仓库根。
原始文件映射：

- `LICENSE` ← `LICENSE`
- `SKILL.md` ← `SKILL.md`
- `agents/openai.yaml` ← `agents/openai.yaml`
- `references/custom-interfaces.md` ← `references/custom-interfaces.md`
- `references/dds-qos-networking.md` ← `references/dds-qos-networking.md`
- `references/debug-playbooks.md` ← `references/debug-playbooks.md`
- `references/docker-ros.md` ← `references/docker-ros.md`
- `references/foxglove-visualization.md` ← `references/foxglove-visualization.md`
- `references/gazebo-simulation.md` ← `references/gazebo-simulation.md`
- `references/interop-and-migration.md` ← `references/interop-and-migration.md`
- `references/lifecycle-and-components.md` ← `references/lifecycle-and-components.md`
- `references/micro-ros-and-embedded.md` ← `references/micro-ros-and-embedded.md`
- `references/moveit2.md` ← `references/moveit2.md`
- `references/multi-robot.md` ← `references/multi-robot.md`
- `references/navigation2.md` ← `references/navigation2.md`
- `references/review-checklist.md` ← `references/review-checklist.md`
- `references/robot-description-and-tf.md` ← `references/robot-description-and-tf.md`
- `references/ros1-catkin.md` ← `references/ros1-catkin.md`
- `references/ros2-cicd.md` ← `references/ros2-cicd.md`
- `references/ros2-colcon.md` ← `references/ros2-colcon.md`
- `references/ros2-control.md` ← `references/ros2-control.md`
- `references/rosbag-diagnostics.md` ← `references/rosbag-diagnostics.md`
- `references/slam-mapping.md` ← `references/slam-mapping.md`
- `scripts/check_ros_workspace_consistency.py` ← `scripts/check_ros_workspace_consistency.py`
- `scripts/detect_ros_workspace.py` ← `scripts/detect_ros_workspace.py`

完整省略清单见 omitted-files.json；逐文件原始/交付哈希及修改状态见 file-manifest.json。
