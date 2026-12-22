## 真机页面调试与验证

先按用户目标选择验证方式。需要在手机上复现时，按下方步骤准备真机，确认目标设备、工程和页面后再操作。

### 画面与交互验证

验收画面时，用目标手机的当前页面会话保存 JPEG，核对实际显示的内容、布局和文件格式，报告截图位置。验证交互时，执行指定的点击、滑动或输入，核对操作前后的页面状态。

已确认渲染但暂无匹配会话，或 DBX 无法截图时，若允许使用 ADB，可在同一台已核对的 Android USB 手机上执行 `adb -s <序列号> exec-out screencap -p > page.png`。


### 真机调试步骤（`com.doubao/app/` 插件工程）

1. **先做类型检查与编译。** 在插件根目录（含 `plugin.json`）先执行前端类型检查，再通过 `dbx dev --app --agent` 触发 Kit 编译并观察输出（插件工程不要执行 `dbx build local`）：

   ```bash
   pnpm --dir com.doubao/app exec tsc --noEmit
   ```

2. **等安装回执再查设备。** 复用已就绪的同工程 `dbx dev --app --agent` 服务和已授权设备，或在已绑定 AppID 且有权调试的插件根目录启动服务（指定 `--dev-id` 时，所有设备命令使用同一个值）。发现目标手机被其他工程占用时，先确认归属再切换。在插件根目录执行 `rg -F Applet_InstallResult node_modules/.doubao-dev/device.log` 读取回执，按本轮时间、目标设备和 `packageName` 核对；回执 `success: true` 且无 `ignoredReason` 时，再执行首次 `status`。
3. **确认目标并复现。** 用首次 `status` 的 `clients` 和 `pages` 选择手机和页面。按所选验证方式准备好采集工具，再推送页面或操作已打开的目标页。推送后用一次 `status` 获取当前页面的 `clientId:sessionId`。验证结束后按需保留服务，只停止本轮启动且不再需要的进程。

下方命令以推送页面并截图为例，在插件根目录执行；设备 ID、页面和会话取自本轮结果，无需留图时跳过截图命令：

```sh
dbx app devices status --cwd . --json
dbx app devices push-page --cwd . --client-id 7 --page /pages/home/index --json
dbx app devices status --cwd . --json
dbx app devices take-screenshot --cwd . --target 7:5 --format jpeg --file-path /path/to/page.jpg --json
```
