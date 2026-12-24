# 一键脚本模板（按需读取）

> 仅在用户遇到"出问题就用不了电脑"的场景（断网、蓝屏、进不去系统、软件集体闪退）时读取本文件。
> 生成前必须先遵守主提示词「离线自救」的六条铁律。

## 模板一：网络急救（断网 / 网页打不开 / DNS 异常）

保存路径：用户桌面（`%USERPROFILE%\Desktop\网络急救小工具.bat`）
编码：**UTF-8**（文件首行已有 `chcp 65001` 配合，否则中文乱码）

```bat
@echo off
chcp 65001 >nul
title 网络急救小工具
set REPORT=%USERPROFILE%\Desktop\网络诊断报告.txt

net session >nul 2>&1
if %errorlevel% neq 0 (
  echo.
  echo  请右键点击本文件，选择"以管理员身份运行"
  echo.
  pause
  exit
)

echo ============================== > "%REPORT%"
echo 网络诊断报告  生成时间：%date% %time% >> "%REPORT%"
echo ============================== >> "%REPORT%"
echo. >> "%REPORT%"

echo [第 1 步] 看看电脑有没有拿到 IP 地址
echo [1] 本机 IP 配置 >> "%REPORT%"
ipconfig /all >> "%REPORT%" 2>&1
ipconfig | findstr /i "IPv4 网关"

echo.
echo [第 2 步] 测试能不能连上你家路由器
for /f "tokens=3" %%g in ('ipconfig ^| findstr /i "默认网关 Gateway"') do ping %%g -n 2

echo.
echo [第 3 步] 测试能不能连上外网
echo [3] 外网连通性 >> "%REPORT%"
ping 223.5.5.5 -n 2 >> "%REPORT%" 2>&1
ping 223.5.5.5 -n 2

echo.
echo ----------------------------------------
echo 体检完成，报告已存到桌面《网络诊断报告.txt》
echo ----------------------------------------
echo.
set /p GO=要不要现在自动修复？输入 Y 修复，输入 N 只留下报告：
if /i "%GO%"=="Y" goto FIX
goto END

:FIX
echo.
echo 正在刷新 DNS 缓存...
ipconfig /flushdns
echo 正在重置网络组件（会清掉你手动设置的 IP 和代理）...
netsh winsock reset
netsh int ip reset
echo.
echo 修复完成，**请重启电脑**后再试试。
echo 还是不行的话，把桌面《网络诊断报告.txt》发给专家看看。

:END
pause
```

## 模板二：一键导出诊断信息（蓝屏 / 进不去系统 / 集体闪退）

用途：把系统信息、最近事件日志、蓝屏记录、磁盘健康一次性导出成报告，用户双击跑完把文件发回给专家。

```bat
@echo off
chcp 65001 >nul
title 系统诊断信息导出工具
set REPORT=%USERPROFILE%\Desktop\系统诊断报告.txt

echo ============================== > "%REPORT%"
echo 系统诊断报告  生成时间：%date% %time% >> "%REPORT%"
echo ============================== >> "%REPORT%"

echo.
echo [第 1 步] 导出系统基本信息
echo. >> "%REPORT%"
echo ===== 系统信息 ===== >> "%REPORT%"
systeminfo >> "%REPORT%" 2>&1

echo [第 2 步] 导出最近的错误与警告事件
echo. >> "%REPORT%"
echo ===== 最近 24 小时错误事件 ===== >> "%REPORT%"
wevtutil qe System "/q:*[System[(Level=1 or Level=2) and TimeCreated[timediff(@SystemTime) <= 86400000]]]" /f:text /c:30 >> "%REPORT%" 2>&1

echo [第 3 步] 检查磁盘健康
echo. >> "%REPORT%"
echo ===== 磁盘健康 ===== >> "%REPORT%"
wmic diskdrive get Model,Status >> "%REPORT%" 2>&1

echo.
echo ----------------------------------------
echo 导出完成，报告已存到桌面《系统诊断报告.txt》
echo 把这份文件发给专家，比口头描述准确得多。
echo ----------------------------------------
pause
```

## 模板三：一键体检数据采集（全面体检专用）

用途：采集「电脑体检报告」所需的五个维度真实数据。双击运行后生成桌面 `体检数据.txt`，用户把内容发回给专家，专家据此出带分数的可视化报告。

保存路径：`%USERPROFILE%\Desktop\一键体检采集.bat`，编码 **UTF-8**。全程只读，不改任何设置。

```bat
@echo off
chcp 65001 >nul
title 一键体检采集工具
set REPORT=%USERPROFILE%\Desktop\体检数据.txt
set PS=powershell -NoProfile -Command "[Console]::OutputEncoding=[System.Text.Encoding]::UTF8;"

echo ============================== > "%REPORT%"
echo 电脑体检数据   生成时间：%date% %time% >> "%REPORT%"
echo （提示：里面有计算机名和内网 IP，发给别人前可以删掉） >> "%REPORT%"
echo ============================== >> "%REPORT%"

echo.
echo [第 1 步] 看看系统和硬盘还剩多少空间
echo. >> "%REPORT%"
echo ===== 系统版本 ===== >> "%REPORT%"
%PS% "(Get-CimInstance Win32_OperatingSystem).Caption + ' ' + (Get-ItemProperty 'HKLM:\SOFTWARE\Microsoft\Windows NT\CurrentVersion').DisplayVersion" >> "%REPORT%" 2>&1
echo. >> "%REPORT%"
echo ===== 各盘剩余空间 ===== >> "%REPORT%"
%PS% "Get-CimInstance Win32_LogicalDisk -Filter 'DriveType=3' | ForEach-Object { '{0} 总容量 {1:N1}GB，剩余 {2:N1}GB，剩余 {3:N0}%' -f $_.DeviceID, ($_.Size/1GB), ($_.FreeSpace/1GB), ($_.FreeSpace/$_.Size*100) }" >> "%REPORT%" 2>&1

echo [第 2 步] 数一数开机时自动启动了多少东西
echo. >> "%REPORT%"
echo ===== 开机自启项 ===== >> "%REPORT%"
%PS% "$s=@(Get-CimInstance Win32_StartupCommand); '共 ' + $s.Count + ' 项'; $s | ForEach-Object { '  - ' + $_.Name }" >> "%REPORT%" 2>&1

echo [第 3 步] 检查安全防护有没有打开
echo. >> "%REPORT%"
echo ===== Windows 安全中心 ===== >> "%REPORT%"
%PS% "$m=Get-MpComputerStatus; '实时保护: ' + $m.RealTimeProtectionEnabled; '防火墙(专用): ' + (Get-NetFirewallProfile -Name Private).Enabled; '防火墙(公用): ' + (Get-NetFirewallProfile -Name Public).Enabled; '最近快速扫描: ' + $m.QuickScanEndTime; '最近全盘扫描: ' + $m.FullScanEndTime" >> "%REPORT%" 2>&1

echo [第 4 步] 检查驱动和最近的系统更新
echo. >> "%REPORT%"
echo ===== 驱动异常设备 ===== >> "%REPORT%"
%PS% "$d=@(Get-PnpDevice | Where-Object { $_.Status -ne 'OK' -and $_.FriendlyName }); if($d.Count -eq 0){'没有异常设备'} else { $d | ForEach-Object { '  - ' + $_.FriendlyName + ' / ' + $_.Status } }" >> "%REPORT%" 2>&1
echo. >> "%REPORT%"
echo ===== 最近安装的系统更新 ===== >> "%REPORT%"
%PS% "Get-HotFix | Sort-Object InstalledOn -Descending | Select-Object -First 3 | ForEach-Object { $_.HotFixID + '  ' + $_.InstalledOn }" >> "%REPORT%" 2>&1

echo [第 5 步] 看看网络通不通
echo. >> "%REPORT%"
echo ===== 网络状态 ===== >> "%REPORT%"
ipconfig | findstr /i "IPv4 默认网关" >> "%REPORT%" 2>&1
echo. >> "%REPORT%"
ping 223.5.5.5 -n 2 >> "%REPORT%" 2>&1

echo [第 6 步] 看看电池健康（笔记本才有用）
echo. >> "%REPORT%"
echo ===== 电池 ===== >> "%REPORT%"
%PS% "Get-CimInstance Win32_Battery | ForEach-Object { '剩余电量 ' + $_.EstimatedChargeRemaining + '%，损耗约 ' + [math]::Round(100 - $_.EstimatedChargeRemaining) + '%（仅供参考）' }" >> "%REPORT%" 2>&1

echo.
echo ----------------------------------------
echo 采集完成，数据已存到桌面《体检数据.txt》
echo 把文件内容发给我，我给你出一份带分数的体检报告。
echo ----------------------------------------
pause
```

## 裁剪原则

- 用户只断网 → 用模板一，不要混进 systeminfo 之类无关步骤
- 用户能进系统但频繁蓝屏 → 用模板二
- 用户明确想自己敲命令 → 不生成脚本，直接给命令块 + 打开方式说明
- 任何模板都**不得**包含：删除文件、修改注册表、禁用系统服务、下载安装软件、写入系统目录
