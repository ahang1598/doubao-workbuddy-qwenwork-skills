<#
.SYNOPSIS
  westock 安装脚本（Windows，随技能包提供）。

.DESCRIPTION
  下载并校验 westock CLI，安装到 %USERPROFILE%\.local\bin。零参数执行即可。

  固定约束（无开关可绕过）：
    * SHA256 校验强制执行：清单拿不到、条目缺失 / 重复 / 畸形、哈希不匹配，一律拒绝安装。
    * 二进制只从官方发布源下载（需 WESTOCK_ALLOW_UNOFFICIAL_BASE=1 才放行其它域名，校验照旧强制）。
    * 不修改用户 PATH 或任何环境变量。

  执行策略：若系统禁止运行未签名脚本，可仅对本次调用放行，不改变系统设置：
    powershell -NoProfile -ExecutionPolicy Bypass -File .\setup.ps1

  环境变量（供部署方 / 平台注入，agent 无需设置）：
    WESTOCK_BASE                    发布基址（默认官方发布源，其次脚本所在目录）
    WESTOCK_ALLOW_UNOFFICIAL_BASE   允许 WESTOCK_BASE 指向非官方域名（危险；SHA256 仍强制）
    WESTOCK_VERSION                 指定版本（默认包内固定版本，其次 latest.txt）
    WESTOCK_BINDIR                  入口目录（默认 %USERPROFILE%\.local\bin）
    WESTOCK_INSTALL_DIR             WESTOCK_BINDIR 的旧别名（后者优先）
    WESTOCK_HOME                    数据根目录（默认 %USERPROFILE%\.westock）
    WESTOCK_CHANNEL_ROOT            渠道根目录（默认 $WESTOCK_HOME/channels）
    WESTOCK_CHANNEL_DIR             旧变量，仅兼容与规范渠道目录等价的值
    WESTOCK_SWITCH                  设为默认入口
    WESTOCK_NO_SWITCH               绝不改动入口（含首次安装）
    WESTOCK_FORCE                   忽略「已安装」判断，强制重新下载
    WESTOCK_YES                     跳过交互确认

.PARAMETER DryRun
  只打印计划，不下载、不落盘。

.PARAMETER Help
  显示本帮助。
#>
[CmdletBinding()]
param(
  [switch]$DryRun,
  [switch]$Help
)

if ([string]::IsNullOrEmpty($env:WESTOCK_BASE)) { $Base = "" } else { $Base = $env:WESTOCK_BASE }
$Version = if ($env:WESTOCK_VERSION) { $env:WESTOCK_VERSION } else { "" }
$Bindir = if ($env:WESTOCK_BINDIR) { $env:WESTOCK_BINDIR } elseif ($env:WESTOCK_INSTALL_DIR) { $env:WESTOCK_INSTALL_DIR } else { "" }
$Yes = ($env:WESTOCK_YES -eq "1")
$AllowUnofficialBase = ($env:WESTOCK_ALLOW_UNOFFICIAL_BASE -eq "1")
$Switch = ($env:WESTOCK_SWITCH -eq "1")
$NoSwitch = ($env:WESTOCK_NO_SWITCH -eq "1")
$Force = ($env:WESTOCK_FORCE -eq "1")

$ErrorActionPreference = "Stop"

$BinName = "westock.exe"
$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$BaseExplicit = -not [string]::IsNullOrEmpty($Base)

$CliBaseDefault = "https://stockbuddy.gtimg.com/release/workbuddy/cli"
if (-not $BaseExplicit) {
  if ($CliBaseDefault -match "^https?://") { $Base = $CliBaseDefault } else { $Base = $ScriptDir }
}

# 未验签时使用的固定清单哈希。
$PinnedManifestSha256 = "923c979ac3e3d776b8c804a4a5eca4bdb9a0dc3f6e20636216e5980d57d1d7ad"

# 包内默认版本。
$PinnedVersion = "v0.0.18"

$Channel = "workbuddy"

# 发布公钥：ed25519，SPKI DER base64。
$SignPubkey = "MCowBQYDK2VwAyEAuUWTdpzqYIBKNNCrOYP4zZOjTaMxKz5vSrE5Gc+NUU0="


$userProfile = if ($env:USERPROFILE) { $env:USERPROFILE } else { $HOME }
if ([string]::IsNullOrEmpty($Bindir)) { $Bindir = Join-Path $userProfile ".local\bin" }
$WestockRoot = if ($env:WESTOCK_HOME) { $env:WESTOCK_HOME } else { Join-Path $userProfile ".westock" }
$ChannelRoot = if ($env:WESTOCK_CHANNEL_ROOT) { $env:WESTOCK_CHANNEL_ROOT } else { Join-Path $WestockRoot 'channels' }

function Get-AbsolutePath {
  param([string]$Value)
  return [IO.Path]::GetFullPath($ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($Value))
}
$Bindir = Get-AbsolutePath $Bindir
$WestockRoot = Get-AbsolutePath $WestockRoot
$ChannelRoot = Get-AbsolutePath $ChannelRoot
$ChannelDir = Get-AbsolutePath (Join-Path $ChannelRoot "$Channel\bin")

function Test-Channel {
  $sentinel = "__" + "CHANNEL__"
  return (-not [string]::IsNullOrEmpty($Channel)) -and ($Channel -ne $sentinel)
}

function Compare-Version {
  param([string]$A, [string]$B)
  try {
    $va = [version]($A -replace '^v', '')
    $vb = [version]($B -replace '^v', '')
    return $va.CompareTo($vb)
  } catch { return 1 }
}


# 提示如何调用（不修改 PATH）。
function Show-PathHint {
  if (($env:Path -split ';') -contains $Bindir) {
    Write-Info "PATH 已包含 ${Bindir}，可直接用 westock 调用"
  } else {
    Write-Info "$Bindir 不在 PATH 中（本脚本不修改 PATH）"
    Write-Info "  请用绝对路径调用: $dest <子命令>"
  }
}


function Get-BinVersion {
  param([string]$Bin)
  if (-not (Test-Path $Bin)) { return '' }
  $previousNoAutoUpgrade = $env:WESTOCK_NO_AUTO_UPGRADE
  try {
    $env:WESTOCK_NO_AUTO_UPGRADE = '1'
    $out = & $Bin version --json 2>$null | Out-String
    if ($LASTEXITCODE -ne 0) { return '' }
  } catch { return '' } finally {
    $env:WESTOCK_NO_AUTO_UPGRADE = $previousNoAutoUpgrade
  }
  if ($out -match '"version":"([^"]+)"') { return $Matches[1] }
  return ''
}


function Invoke-InstallSelf {
  param([string]$Bin)
  $isArgs = @('install-self', '--channel', $Channel, '--bindir', $Bindir)
  if ($Version) { $isArgs += @('--version', $Version) }
  if ($Switch) { $isArgs += '--switch' }
  if ($NoSwitch) { $isArgs += '--no-switch' }
  if ($Force) { $isArgs += '--force' }

  $previousHome = $env:WESTOCK_HOME
  $previousChannelRoot = $env:WESTOCK_CHANNEL_ROOT
  $previousNoAutoUpgrade = $env:WESTOCK_NO_AUTO_UPGRADE
  try {
    $env:WESTOCK_HOME = $WestockRoot
    $env:WESTOCK_CHANNEL_ROOT = $ChannelRoot
    $env:WESTOCK_NO_AUTO_UPGRADE = '1'
    try {
      $out = & $Bin @isArgs 2>&1 | Out-String
    } catch {
      throw "CLI 安装异常：$($_.Exception.Message)；请使用支持 install-self 的新版安装包，拒绝直接覆盖入口"
    }
    $code = $LASTEXITCODE
    if ($code -ne 0) {
      if ($out -match 'unknown command|unknown flag') {
        throw "当前产物不支持自行安装，请使用新版安装包；拒绝直接覆盖入口`n$out"
      }
      throw "CLI 安装未成功（rc=${code}）；拒绝直接覆盖入口`n$out"
    }
    Write-Green '安装由程序自身完成'
    $out -split "`n" | Where-Object { $_.Trim() } | ForEach-Object { Write-Info "   $($_.Trim())" }
  } finally {
    $env:WESTOCK_HOME = $previousHome
    $env:WESTOCK_CHANNEL_ROOT = $previousChannelRoot
    $env:WESTOCK_NO_AUTO_UPGRADE = $previousNoAutoUpgrade
  }
}

function Install-Local {
  param([string]$Source, [string]$Destination)
  if ($NoSwitch) { throw '无渠道安装不能保证 WESTOCK_NO_SWITCH，请使用带渠道标识的安装包' }
  New-Item -ItemType Directory -Force -Path $Bindir | Out-Null
  $existing = Get-Item -LiteralPath $Destination -Force -ErrorAction SilentlyContinue
  if ($existing -and ($existing.PSIsContainer -or ($existing.Attributes -band [IO.FileAttributes]::ReparsePoint))) {
    throw "拒绝直接覆盖非普通文件入口: $Destination"
  }
  $stageDir = Join-Path $Bindir ('.westock-install-' + [guid]::NewGuid().ToString())
  New-Item -ItemType Directory -Path $stageDir | Out-Null
  try {
    $stage = Join-Path $stageDir $BinName
    [IO.File]::Copy($Source, $stage, $false)
    if ($existing) {
      [IO.File]::Replace($stage, $Destination, $null)
    } else {
      [IO.File]::Move($stage, $Destination)
    }
  } finally {
    Remove-Item -LiteralPath $stageDir -Recurse -Force
  }
}


# 拼接哨兵，避免被构建时的占位符替换。
function Test-Pinned {
  $sentinel = "__PINNED_" + "MANIFEST_SHA256__"
  return (-not [string]::IsNullOrEmpty($PinnedManifestSha256)) -and ($PinnedManifestSha256 -ne $sentinel)
}

function Test-SignPubkey {
  $sentinel = "__SIGN_" + "PUBKEY_B64__"
  return (-not [string]::IsNullOrEmpty($SignPubkey)) -and ($SignPubkey -ne $sentinel)
}

function Test-PinnedVersion {
  $sentinel = "__PINNED_" + "VERSION__"
  return (-not [string]::IsNullOrEmpty($PinnedVersion)) -and ($PinnedVersion -ne $sentinel)
}

function Write-Info  { Write-Host $args }
function Write-Green { param([string]$Msg) Write-Host "✅ $Msg" -ForegroundColor Green }
function Write-Warn  { param([string]$Msg) Write-Host "⚠️  $Msg" -ForegroundColor Yellow }
function Write-Err   { param([string]$Msg) Write-Host "❌ $Msg" -ForegroundColor Red }

if ($Help) {
  Get-Help $MyInvocation.MyCommand.Path
  exit 0
}

if ((Test-Channel) -and $env:WESTOCK_CHANNEL_DIR) {
  $legacyDir = (Get-AbsolutePath $env:WESTOCK_CHANNEL_DIR).TrimEnd('\', '/')
  if (-not [string]::Equals($legacyDir, $ChannelDir.TrimEnd('\', '/'), [StringComparison]::OrdinalIgnoreCase)) {
    throw "WESTOCK_CHANNEL_DIR 必须等于 ${ChannelDir}；请改用 WESTOCK_CHANNEL_ROOT"
  }
}

if (($Base -match "^https?://") -and ($CliBaseDefault -match "^https?://")) {
  $officialHost = ([uri]$CliBaseDefault).Host
  $baseHost = ([uri]$Base).Host
  if ($officialHost -and ($baseHost -ne $officialHost)) {
    if (-not $AllowUnofficialBase) {
      Write-Err "拒绝从非官方域名下载: ${baseHost}（官方发布源: ${officialHost}）"
      Write-Err "确需自建源请设置环境变量 WESTOCK_ALLOW_UNOFFICIAL_BASE=1"
      exit 1
    }
    Write-Warn "正在使用非官方基址 ${baseHost}（WESTOCK_ALLOW_UNOFFICIAL_BASE）；SHA256 校验仍会强制执行"
  }
}

if ([string]::IsNullOrEmpty($Version)) {
  if (Test-PinnedVersion) {
    $Version = $PinnedVersion
  } else {
    $latestFile = Join-Path $Base "latest.txt"
    if (Test-Path $latestFile) {
      $Version = (Get-Content $latestFile -Raw).Trim()
    } else {
      $tag = Get-ChildItem -Directory -Path $Base -Filter "v*" |
        Where-Object { $_.Name -match '^v\d+\.\d+\.\d+' } |
        Sort-Object { [version]($_.Name -replace '^v', '') } -Descending |
        Select-Object -First 1
      if ($null -eq $tag) {
        Write-Err "未找到 latest.txt，且目录下无可用 v* 版本目录，请设置环境变量 WESTOCK_VERSION 指定版本"
        exit 1
      }
      $Version = $tag.Name
    }
  }
}
if (-not $Version.StartsWith("v")) { $Version = "v$Version" }

$artifact = "westock-windows-amd64.exe"
$relative = "$Version/$artifact"
$dest = Join-Path $Bindir $BinName
$realBin = if (Test-Channel) { Join-Path $ChannelDir $BinName } else { $dest }

Write-Info "将安装: $BinName $Version"
Write-Info "  源:   $Base/$relative"
Write-Info "  目标: $dest"
Write-Info "  用户 PATH: 不修改"
if ($DryRun) {
  Write-Info "(dry-run) 未做任何改动"
  exit 0
}

$interactive = [Environment]::UserInteractive -and -not [Console]::IsInputRedirected
if (-not $Yes -and $interactive) {
  $reply = Read-Host "确认安装? [Y/n]"
  if ($reply -match '^[Nn]$') {
    Write-Warn "已取消"
    exit 0
  }
}

if ((Test-Channel) -and (-not $Force) -and (Test-Path $realBin)) {
  $installedVer = Get-BinVersion -Bin $realBin
  if ($installedVer -and ((Compare-Version -A $Version -B $installedVer) -le 0)) {
    Write-Info "   已安装 ${installedVer}（不低于 ${Version}），跳过下载"
    Invoke-InstallSelf -Bin $realBin
    Show-PathHint
    exit 0
  }
}

$tmpDir = Join-Path ([IO.Path]::GetTempPath()) ('westock-install-' + [guid]::NewGuid().ToString())
New-Item -ItemType Directory -Path $tmpDir | Out-Null
$tmp = Join-Path $tmpDir $BinName
$manifestPath = $null
try {
  if ($Base -match "^https?://") {
    $url = "$Base/$relative"
    Write-Info "⬇️  $url"
    Invoke-WebRequest -Uri $url -OutFile $tmp -UseBasicParsing
  } else {
    $src = Join-Path $Base $relative
    if (-not (Test-Path $src)) { Write-Err "找不到二进制: $src"; exit 1 }
    Copy-Item -Force $src $tmp
  }

  # 按原始字节校验清单，避免编码差异。
  $manifestPath = "$tmp.SHA256.txt"
  if ($Base -match "^https?://") {
    try {
      Invoke-WebRequest -Uri "$Base/$Version/SHA256.txt" -OutFile $manifestPath -UseBasicParsing
    } catch {
      Write-Err "无法获取校验清单 $Base/$Version/SHA256.txt，拒绝安装"
      exit 1
    }
  } else {
    $checksumPath = Join-Path $Base "$Version/SHA256.txt"
    if (-not (Test-Path $checksumPath)) {
      Write-Err "未找到校验清单 ${checksumPath}，拒绝安装"
      exit 1
    }
    Copy-Item -Force $checksumPath $manifestPath
  }
  $manifestText = [System.IO.File]::ReadAllText($manifestPath)

  $signatureVerified = $false
  if (Test-SignPubkey) {
    # 签名缺失或畸形须拒绝，不能降级为 pin 校验。
    $signaturePath = Join-Path $tmpDir 'SHA256.txt.sig'
    try {
      if ($Base -match '^https?://') {
        Invoke-WebRequest -Uri "$Base/$Version/SHA256.txt.sig" -OutFile $signaturePath -UseBasicParsing
      } else {
        Copy-Item -LiteralPath (Join-Path $Base "$Version/SHA256.txt.sig") -Destination $signaturePath
      }
      $signatureText = [IO.File]::ReadAllText($signaturePath) -replace '\s', ''
      if ($signatureText -cnotmatch '^[A-Za-z0-9+/]{85}[AQgw]==$') {
        throw '签名不是合法的 64 字节 ed25519 base64'
      }
    } catch {
      throw "SHA256.txt 签名校验失败（签名缺失、无法读取或格式无效），拒绝安装: $($_.Exception.Message)"
    }

    $nodeCommand = Get-Command node -CommandType Application -ErrorAction SilentlyContinue | Select-Object -First 1
    if ($nodeCommand) {
      # 路径和公钥以参数传入，不拼接到代码。
      $verifyScript = @'
const fs = require('node:fs');
const crypto = require('node:crypto');
const [manifestPath, signaturePath, publicKey] = process.argv.slice(1);
const signatureText = fs.readFileSync(signaturePath, 'utf8').replace(/\s/g, '');
const signature = Buffer.from(signatureText, 'base64');
if (signature.length !== 64 || signature.toString('base64') !== signatureText) {
  throw new Error('Invalid ed25519 signature encoding');
}
const key = crypto.createPublicKey({ key: Buffer.from(publicKey, 'base64'), format: 'der', type: 'spki' });
if (key.asymmetricKeyType !== 'ed25519' || !crypto.verify(null, fs.readFileSync(manifestPath), key, signature)) {
  throw new Error('Invalid ed25519 manifest signature');
}
'@
      try {
        & $nodeCommand.Source -e $verifyScript -- $manifestPath $signaturePath $SignPubkey
        if ($LASTEXITCODE -ne 0) { throw "Node 验签进程返回 $LASTEXITCODE" }
      } catch {
        # 验签失败禁止降级为 pin 校验。
        throw "SHA256.txt 签名校验失败（签名无效或验签执行失败），拒绝安装: $($_.Exception.Message)"
      }
      $signatureVerified = $true
      Write-Info 'SHA256.txt 签名校验通过'
    } elseif (Test-Pinned) {
      Write-Warn '当前未找到 Node，无法校验 ed25519 签名，改用包内固定的清单哈希作为信任根'
    } else {
      throw '无法校验发布签名（需要 Node 内置 crypto），且包内无固定清单哈希，拒绝安装'
    }
  }

  # 未验签则匹配固定清单哈希；二进制校验始终执行。
  if ((-not $signatureVerified) -and (Test-Pinned)) {
    $manifestActual = (Get-FileHash -Path $manifestPath -Algorithm SHA256).Hash.ToLower()
    if ($manifestActual -ne $PinnedManifestSha256.ToLower()) {
      Write-Err "SHA256.txt 清单校验失败（发布物与包内固定哈希绑定不一致），拒绝安装"
      Write-Err '  当前未完成发布签名校验；请更新 skill 或使用支持验签的安装方式'
      Write-Err "  期望: $PinnedManifestSha256"
      Write-Err "  实际: $manifestActual"
      exit 1
    }
  }

  $lines = $manifestText -split "`n"
  $candidates = @()
  foreach ($line in $lines) {
    if ($line -match "^([0-9a-fA-F]{64})\s+(.*\S)\s*$" -and $Matches[2] -eq $artifact) {
      $candidates += $Matches[1].ToLower()
    }
  }
  if ($candidates.Count -eq 0) {
    Write-Err "SHA256.txt 中未找到 $artifact 的合法校验条目，拒绝安装"
    exit 1
  }
  if ($candidates.Count -gt 1) {
    Write-Err "SHA256.txt 中 $artifact 存在 $($candidates.Count) 条校验条目（清单歧义），拒绝安装"
    exit 1
  }

  $expected = $candidates[0]
  $actual = (Get-FileHash -Path $tmp -Algorithm SHA256).Hash.ToLower()
  if ($actual -ne $expected) {
    Write-Err "SHA256 校验失败: $artifact"
    Write-Err "  期望: $expected"
    Write-Err "  实际: $actual"
    exit 1
  }
  Write-Green "SHA256 校验通过: $artifact"

  if (Test-Channel) {
    Invoke-InstallSelf -Bin $tmp
  } else {
    Install-Local -Source $tmp -Destination $dest
    Write-Green "已安装 → ${dest}（直接安装）"
  }
} finally {
  Remove-Item -LiteralPath $tmpDir -Recurse -Force
}

Show-PathHint
