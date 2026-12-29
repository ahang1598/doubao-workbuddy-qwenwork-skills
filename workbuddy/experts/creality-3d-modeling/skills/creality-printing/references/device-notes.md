# 设备适配说明

## 适用边界

K2 Pro 初始建模参考为 300 × 300 × 300 mm、0.4 mm 喷嘴。以用户设备与当前官方机型档案为准。安装了 Klipper 不自动表示存在可访问的 Moonraker，也不保证 7125/4408 端口、免认证或 CFS 对象可用。

以下端点属于标准 Moonraker 路径；Creality 衍生固件可能不完全实现，必须检查现场响应。

```bash
curl --connect-timeout 3 --max-time 5 'http://<confirmed-host>:7125/printer/info'
curl --connect-timeout 3 --max-time 5 'http://<confirmed-host>:7125/printer/objects/list'
curl --connect-timeout 3 --max-time 5 'http://<confirmed-host>:7125/printer/objects/query?print_stats'
```

`/printer/info` 的 ready 是 Klipper 可接受命令的状态。打印任务的 printing/paused/complete/standby 等来自 `print_stats`。完成后可能保持 complete，不应硬编码必须 standby；按实际任务状态、用户确认的平台状态决定是否可开始新任务。

上传使用 `/server/files/upload`，表单包含 `root=gcodes` 和 `print=false`。文件上传成功后仍需单独的用户启动确认。不要为验证此技能而上传或启动真实设备。

## CFS 与网页后台

部分 K2 固件可通过 `filament_rack`、`box` 查询 CFS（`cfs`、`cfs_tray` 等对象名常为空）；先从对象列表确认，再读取实际返回结构。

槽位命名多见 `T1A`～`T1D`，颜色码常为 7 位十六进制（首字符 `0` + `RRGGBB`，如 `00A2989` 即 `#0A2989`）。这些能省掉一轮摸索，但余量单位、颜色含义需固件或界面交叉核对，不能把 `remain_len` 的名字或某次观测直接等同百分比。

Fluidd 若实际存在，可用于上传、监控和控制。它本身不承担 STL 到 G-code 的切片职责，不要让用户"在后台里切片"。

入口端口以当前设备公布的为准。**常见入口为 `4408`，而 80 端口常只是跳转壳**——把 4408 当作排查起点可以省时间，但不能替代现场确认，也不要写成任何设备都适用。

## 版本验证

原包记录过 macOS Creality Print 7.3.0 无 CLI 的现场现象。本记录只提示验证该能力，不能作为其他系统、版本的结论。不要未经检测就启动应用；需要 GUI 时按当前 OS、实际路径和用户任务打开。

OrcaSlicer 参数与预设继承行为按安装版本的官方说明核实。多色文件与 `.gcode.3mf` 需使用实际支持的切片器生成。内置 STL 转 3MF 脚本不创建这些内容。

## 官方参考

- Moonraker API https://moonraker.readthedocs.io/en/latest/external_api/printer/
- Moonraker files https://moonraker.readthedocs.io/en/latest/external_api/file_manager/
- OrcaSlicer CLI https://github.com/SoftFever/OrcaSlicer/wiki/Command-Line-Usage
- Creality Print https://github.com/CrealityOfficial/CrealityPrint

引用前确认版本和适用机型；现场执行结果与明确的设备文档优先于历史笔记。
