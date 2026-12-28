#!/usr/bin/env bash
# 安装 westock CLI；未处理的失败立即终止。
set -euo pipefail

BIN_NAME="westock"

CLI_BASE_DEFAULT="https://stockbuddy.gtimg.com/release/workbuddy/cli"

# 未验签时使用的固定清单哈希。
PINNED_MANIFEST_SHA256="923c979ac3e3d776b8c804a4a5eca4bdb9a0dc3f6e20636216e5980d57d1d7ad"

# 包内默认版本。
PINNED_VERSION="v0.0.18"

# 发布公钥：ed25519，SPKI DER base64。
SIGN_PUBKEY_B64="MCowBQYDK2VwAyEAuUWTdpzqYIBKNNCrOYP4zZOjTaMxKz5vSrE5Gc+NUU0="

CHANNEL="workbuddy"

WESTOCK_ROOT="${WESTOCK_HOME:-${HOME}/.westock}"

CHANNEL_ROOT="${WESTOCK_CHANNEL_ROOT:-${WESTOCK_ROOT}/channels}"
CHANNEL_DIR="${CHANNEL_ROOT}/${CHANNEL}/bin"

NO_SWITCH="${WESTOCK_NO_SWITCH:-0}"
DO_SWITCH="${WESTOCK_SWITCH:-0}"
FORCE="${WESTOCK_FORCE:-0}"

SCRIPT_DIR=""
if [[ -n "${BASH_SOURCE[0]:-}" ]]; then
  SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" 2>/dev/null && pwd)" || SCRIPT_DIR=""
fi

BASE_ARG="${WESTOCK_BASE:-}"
INSTALL_DIR="${WESTOCK_BINDIR:-${WESTOCK_INSTALL_DIR:-${HOME}/.local/bin}}"
VERSION="${WESTOCK_VERSION:-}"
DRY_RUN=0
# 仅放宽下载来源，SHA256 校验仍强制。
ALLOW_UNOFFICIAL_BASE="${WESTOCK_ALLOW_UNOFFICIAL_BASE:-0}"
if [[ -t 1 ]]; then
  C_GREEN=$'\033[0;32m'
  C_YELLOW=$'\033[0;33m'
  C_RED=$'\033[0;31m'
  C_RESET=$'\033[0m'
else
  C_GREEN=""; C_YELLOW=""; C_RED=""; C_RESET=""
fi

log()  { printf '%s%s%s\n' "$C_GREEN"  "$*" "$C_RESET"; }
warn() { printf '%s%s%s\n' "$C_YELLOW" "$*" "$C_RESET" >&2; }
err()  { printf '%s%s%s\n' "$C_RED"    "$*" "$C_RESET" >&2; }

lower() { printf '%s' "$1" | tr 'A-Z' 'a-z'; }

download_file() {
  local url="$1" out="$2"
  if command -v curl >/dev/null 2>&1; then
    curl -fsSL "$url" -o "$out"
  elif command -v wget >/dev/null 2>&1; then
    wget -qO "$out" "$url"
  else
    err "需要 curl 或 wget 才能下载安装包"; return 1
  fi
}

latest_local_tag() {
  local dir="$1" best='' tag
  [[ -d "$dir" ]] || return 0
  for entry in "$dir"/v*; do
    [[ -d "$entry" ]] || continue
    tag="$(basename "$entry")"
    if [[ -z "$best" ]] || version_gt "$tag" "$best"; then
      best="$tag"
    fi
  done
  printf '%s' "$best"
}

version_gt() {
  local a="${1#v}" b="${2#v}" IFS='.'
  local a1 a2 a3 b1 b2 b3
  read -r a1 a2 a3 <<< "$a"
  read -r b1 b2 b3 <<< "$b"
  a1="${a1%%[-+]*}"; a2="${a2%%[-+]*}"; a3="${a3%%[-+]*}"
  a1="${a1:-0}"; a2="${a2:-0}"; a3="${a3:-0}"
  b1="${b1:-0}"; b2="${b2:-0}"; b3="${b3:-0}"
  (( 10#$a1 > 10#$b1 )) && return 0
  (( 10#$a1 < 10#$b1 )) && return 1
  (( 10#$a2 > 10#$b2 )) && return 0
  (( 10#$a2 < 10#$b2 )) && return 1
  (( 10#$a3 > 10#$b3 )) && return 0
  return 1
}

usage() {
  cat <<'EOF'
westock 安装脚本（Mac / Linux，随技能包提供）

用法（agent 直接零参数执行即可）:
  ./setup.sh                           # 安装到 ~/.local/bin
  ./setup.sh -n                        # 预演：只打印计划，不下载、不落盘
  ./setup.sh --help

参数（全部可选）:
  -n, --dry-run        只打印计划，不下载、不落盘
  -h, --help           显示帮助

环境变量（供部署方 / 平台注入，agent 无需设置）:
  WESTOCK_BASE                    发布基址（默认官方发布源，其次脚本所在目录）
  WESTOCK_ALLOW_UNOFFICIAL_BASE   允许 WESTOCK_BASE 指向非官方域名（危险；SHA256 仍强制）
  WESTOCK_VERSION                 指定版本（默认包内固定版本，其次 latest.txt）
  WESTOCK_BINDIR                  入口目录（默认 ~/.local/bin）
  WESTOCK_INSTALL_DIR             WESTOCK_BINDIR 的旧别名（后者优先）
  WESTOCK_HOME                    数据根目录（默认 ~/.westock）
  WESTOCK_CHANNEL_ROOT            渠道根目录（默认 $WESTOCK_HOME/channels）
  WESTOCK_CHANNEL_DIR             旧变量，仅兼容与规范渠道目录等价的值
  WESTOCK_SWITCH                  设为默认入口
  WESTOCK_NO_SWITCH               绝不改动入口（含首次安装）
  WESTOCK_FORCE                   忽略「已安装」判断，强制重新下载

固定约束（无开关可绕过）:
  * SHA256 校验强制执行：清单拿不到、无哈希工具、条目缺失 / 重复 / 畸形、哈希不匹配，
    一律拒绝安装，不存在跳过校验的选项。
  * 二进制只从本脚本认定的官方发布源下载，其它域名一律拒绝
    （需 WESTOCK_ALLOW_UNOFFICIAL_BASE=1 才放行，且校验照旧强制）。
  * 只把二进制写入安装目录，不修改 shell 配置、PATH 或任何环境变量。
    安装目录不在 PATH 中时，直接用绝对路径调用即可。
EOF
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    -n|--dry-run)  DRY_RUN=1; shift ;;
    -h|--help)     usage; exit 0 ;;
    *) err "未知参数: $1（本脚本零参数执行；可调项见 --help 中的环境变量表）"; usage; exit 1 ;;
  esac
done

# 与 Go filepath.Abs/Clean 保持一致，不要求目标目录已存在。
absolute_path() {
  local input="$1" part result="" IFS='/'
  local -a parts=()
  [[ "$input" == /* ]] || input="$PWD/$input"
  read -r -a parts <<< "$input"
  for part in "${parts[@]}"; do
    case "$part" in
      ''|.) ;;
      ..) result="${result%/*}" ;;
      *) result="$result/$part" ;;
    esac
  done
  printf '%s' "${result:-/}"
}
WESTOCK_ROOT="$(absolute_path "$WESTOCK_ROOT")"
CHANNEL_ROOT="$(absolute_path "$CHANNEL_ROOT")"
CHANNEL_DIR="$(absolute_path "$CHANNEL_ROOT/$CHANNEL/bin")"
INSTALL_DIR="$(absolute_path "$INSTALL_DIR")"
if [[ -n "$CHANNEL" && "$CHANNEL" != "__""CHANNEL__" && -n "${WESTOCK_CHANNEL_DIR:-}" ]]; then
  if [[ "$(absolute_path "$WESTOCK_CHANNEL_DIR")" != "$CHANNEL_DIR" ]]; then
    err "WESTOCK_CHANNEL_DIR 必须等于 ${CHANNEL_DIR}；请改用 WESTOCK_CHANNEL_ROOT"
    exit 1
  fi
fi

if [[ -n "$BASE_ARG" ]]; then
  BASE="$BASE_ARG"
elif [[ "$CLI_BASE_DEFAULT" == http* ]]; then
  BASE="$CLI_BASE_DEFAULT"
elif [[ -n "$SCRIPT_DIR" ]]; then
  BASE="$SCRIPT_DIR"
else
  err "无法确定发布基址，请设置 WESTOCK_BASE"; exit 1
fi

IS_REMOTE=0
[[ "$BASE" == http://* || "$BASE" == https://* ]] && IS_REMOTE=1

host_of() { printf '%s' "${1#*://}" | cut -d/ -f1; }
if [[ "$IS_REMOTE" -eq 1 && "$CLI_BASE_DEFAULT" == http* ]]; then
  OFFICIAL_HOST="$(host_of "$CLI_BASE_DEFAULT")"
  BASE_HOST="$(host_of "$BASE")"
  if [[ -n "$OFFICIAL_HOST" && "$BASE_HOST" != "$OFFICIAL_HOST" ]]; then
    if [[ "$ALLOW_UNOFFICIAL_BASE" -eq 0 ]]; then
      err "拒绝从非官方域名下载: ${BASE_HOST}（官方发布源: ${OFFICIAL_HOST}）"
      err "确需自建源请设置 WESTOCK_ALLOW_UNOFFICIAL_BASE=1"
      exit 1
    fi
    warn "正在使用非官方基址 ${BASE_HOST}（WESTOCK_ALLOW_UNOFFICIAL_BASE）；SHA256 校验仍会强制执行"
  fi
fi

# 拼接哨兵，避免被构建时的占位符替换。
has_pinned() {
  local sentinel="__PINNED_""MANIFEST_SHA256__"
  [[ -n "$PINNED_MANIFEST_SHA256" && "$PINNED_MANIFEST_SHA256" != "$sentinel" ]]
}

has_pinned_version() {
  local sentinel="__PINNED_""VERSION__"
  [[ -n "$PINNED_VERSION" && "$PINNED_VERSION" != "$sentinel" ]]
}

if [[ -z "$VERSION" ]]; then
  if has_pinned_version; then
    VERSION="$PINNED_VERSION"
  elif [[ "$IS_REMOTE" -eq 1 ]]; then
    tmp="$(mktemp)"
    if ! download_file "$BASE/latest.txt" "$tmp"; then
      err "无法获取 latest.txt: $BASE/latest.txt"; exit 1
    fi
    VERSION="$(tr -d '[:space:]' < "$tmp")"
    rm -f "$tmp"
  elif [[ -f "$BASE/latest.txt" ]]; then
    VERSION="$(tr -d '[:space:]' < "$BASE/latest.txt")"
  else
    VERSION="$(latest_local_tag "$BASE")"
    if [[ -z "$VERSION" ]]; then
      err "未找到 latest.txt，且 scripts/ 下无可用 v* 版本目录，请用 -v 指定版本"; exit 1
    fi
  fi
fi
[[ "$VERSION" != v* ]] && VERSION="v${VERSION#v}"

detect_platform() {
  local os arch
  os="$(uname -s | tr '[:upper:]' '[:lower:]')"
  arch="$(uname -m)"
  case "$arch" in
    x86_64|amd64) arch="amd64" ;;
    aarch64|arm64) arch="arm64" ;;
    *) err "不支持的架构: $arch"; exit 1 ;;
  esac
  case "$os" in
    darwin) os="darwin" ;;
    linux) os="linux" ;;
    *) err "不支持的操作系统: ${os}（Windows 请用 setup.ps1）"; exit 1 ;;
  esac
  PLATFORM_OS="$os"
  PLATFORM_ARCH="$arch"
}
detect_platform
ARTIFACT="westock-${PLATFORM_OS}-${PLATFORM_ARCH}"

has_channel() {
  local sentinel="__""CHANNEL__"
  [[ -n "$CHANNEL" && "$CHANNEL" != "$sentinel" ]]
}

bin_version() {
  local bin="$1" out
  [[ -x "$bin" ]] || return 1
  out="$(WESTOCK_NO_AUTO_UPGRADE=1 "$bin" version --json 2>/dev/null)" || return 1
  printf '%s' "$out" | sed -n 's/.*"version":"\([^"]*\)".*/\1/p'
}

# 提示如何调用（本脚本不改 PATH / shell 配置）。
path_hint() {
  if echo ":$PATH:" | grep -q ":$INSTALL_DIR:"; then
    log "PATH 已包含 ${INSTALL_DIR}，可直接用 $BIN_NAME 调用"
  else
    log "$INSTALL_DIR 不在 PATH 中（本脚本不修改 shell 配置与 PATH）"
    log "  请用绝对路径调用: $DEST <子命令>"
  fi
}

SRC="$BASE/$VERSION/$ARTIFACT"
DEST="$INSTALL_DIR/$BIN_NAME"
if has_channel; then
  REAL_BIN="$CHANNEL_DIR/$BIN_NAME"
else
  REAL_BIN="$DEST"
fi

log "将安装: $BIN_NAME $VERSION"
log "  源: $SRC"
if has_channel; then
  log "  落盘: $REAL_BIN"
  log "  入口: $DEST"
  [[ "$NO_SWITCH" -eq 1 ]] && log "  WESTOCK_NO_SWITCH=1: 不改动入口"
  [[ "$DO_SWITCH" -eq 1 ]] && log "  WESTOCK_SWITCH=1: 设为入口"
else
  log "  目标: $DEST"
fi
log "  shell 配置 / PATH: 不修改"
if [[ "$DRY_RUN" -eq 1 ]]; then
  log "(dry-run) 未做任何改动"; exit 0
fi

# 由 CLI 自行安装并管理入口。
run_install_self() {
  local bin="$1" out rc
  local args=(install-self --channel "$CHANNEL" --bindir "$INSTALL_DIR" --version "$VERSION")
  [[ "$DO_SWITCH" -eq 1 ]] && args+=(--switch)
  [[ "$NO_SWITCH" -eq 1 ]] && args+=(--no-switch)
  [[ "$FORCE" -eq 1 ]] && args+=(--force)
  [[ "$DRY_RUN" -eq 1 ]] && args+=(--dry-run)
  if out="$(WESTOCK_HOME="$WESTOCK_ROOT" WESTOCK_CHANNEL_ROOT="$CHANNEL_ROOT" WESTOCK_NO_AUTO_UPGRADE=1 "$bin" "${args[@]}" 2>&1)"; then rc=0; else rc=$?; fi
  if [[ $rc -eq 0 ]]; then
    printf '%s\n' "$out" | while IFS= read -r line; do log "  $line"; done
    log "✅ 安装由程序自身完成"
    return 0
  fi
  if [[ "$out" == *"unknown command"* || "$out" == *"unknown flag"* ]]; then
    err "当前产物不支持自行安装，请使用新版安装包；拒绝直接覆盖入口"
  else
    err "CLI 安装未成功（rc=${rc}）；拒绝直接覆盖入口"
  fi
  err "$out"
  return "$rc"
}

if has_channel && [[ "$FORCE" -eq 0 && -x "$REAL_BIN" ]]; then
  installed_ver="$(bin_version "$REAL_BIN")" || installed_ver=""
  if [[ -n "$installed_ver" ]] && ! version_gt "$VERSION" "$installed_ver"; then
    log "   已安装 ${installed_ver}（不低于 ${VERSION}），跳过下载"
    run_install_self "$REAL_BIN" || exit $?
    path_hint
    exit 0
  fi
fi

TMP_BIN="$(mktemp)"
TMP_MANIFEST=""
TMP_SIG_DIR=""
TMP_STAGE=""
cleanup() {
  [[ -n "${TMP_BIN:-}" ]] && rm -f "$TMP_BIN"
  [[ -n "${TMP_MANIFEST:-}" ]] && rm -f "$TMP_MANIFEST"
  [[ -n "${TMP_SIG_DIR:-}" ]] && rm -rf "$TMP_SIG_DIR"
  [[ -n "${TMP_STAGE:-}" ]] && rm -f "$TMP_STAGE"
  return 0
}
trap cleanup EXIT

if [[ "$IS_REMOTE" -eq 1 ]]; then
  if ! download_file "$SRC" "$TMP_BIN"; then
    err "下载失败: $SRC"; exit 1
  fi
else
  if [[ ! -f "$SRC" ]]; then
    err "找不到二进制: $SRC"; exit 1
  fi
  cp "$SRC" "$TMP_BIN"
fi

# ---- 校验 SHA256 ----
sha256_of() {
  local f="$1"
  if command -v shasum >/dev/null 2>&1; then
    shasum -a 256 "$f" | awk '{print $1}'
  elif command -v sha256sum >/dev/null 2>&1; then
    sha256sum "$f" | awk '{print $1}'
  else
    printf ''
  fi
}

has_sign_pubkey() {
  local sentinel="__SIGN_""PUBKEY_B64__"
  [[ -n "$SIGN_PUBKEY_B64" && "$SIGN_PUBKEY_B64" != "$sentinel" ]]
}

# 先捕获再匹配，避免 pipefail 下 SIGPIPE 误判。
openssl_supports_ed25519() {
  command -v openssl >/dev/null 2>&1 || return 1
  local algos
  algos="$(openssl list -public-key-algorithms 2>/dev/null)" || return 1
  [[ "$algos" == *[Ee][Dd]25519* ]]
}

# 验签返回值：0=通过，1=拒绝，2=环境不支持。
verify_manifest_signature() {
  local manifest="$1" sig_src="$2" signature
  TMP_SIG_DIR="$(mktemp -d)" || return 1
  local pem="$TMP_SIG_DIR/pub.pem" sig_b64="$TMP_SIG_DIR/sig.b64" sig_bin="$TMP_SIG_DIR/sig.bin"
  # 签名缺失或畸形须拒绝，不能降级为 pin 校验。
  if [[ "$IS_REMOTE" -eq 1 ]]; then
    download_file "$sig_src" "$sig_b64" || return 1
  else
    [[ -f "$sig_src" ]] || return 1
    cp "$sig_src" "$sig_b64" || return 1
  fi
  signature="$(tr -d '[:space:]' < "$sig_b64")" || return 1
  [[ "$signature" =~ ^[A-Za-z0-9+/]{85}[AQgw]==$ ]] || return 1
  openssl_supports_ed25519 || return 2
  printf '%s' "$signature" > "$sig_b64" || return 1
  printf -- '-----BEGIN PUBLIC KEY-----\n%s\n-----END PUBLIC KEY-----\n' "$SIGN_PUBKEY_B64" > "$pem" || return 1
  openssl base64 -d -A -in "$sig_b64" -out "$sig_bin" 2>/dev/null || return 1
  openssl pkeyutl -verify -pubin -inkey "$pem" -rawin -in "$manifest" -sigfile "$sig_bin" >/dev/null 2>&1 || return 1
  return 0
}

verify_checksum() {
  local checksum_file expected actual manifest_actual count signature_verified=0

  # SHA256 校验对任何包无条件强制，不存在跳过分支。
  if [[ "$IS_REMOTE" -eq 1 ]]; then
    TMP_MANIFEST="$(mktemp)"
    if ! download_file "$BASE/$VERSION/SHA256.txt" "$TMP_MANIFEST"; then
      err "无法获取校验清单 $BASE/$VERSION/SHA256.txt，拒绝安装"
      exit 1
    fi
    checksum_file="$TMP_MANIFEST"
  else
    checksum_file="$BASE/$VERSION/SHA256.txt"
    if [[ ! -f "$checksum_file" ]]; then
      err "未找到校验清单 ${checksum_file}，拒绝安装"
      exit 1
    fi
  fi

  manifest_actual="$(lower "$(sha256_of "$checksum_file")")"
  if [[ -z "$manifest_actual" ]]; then
    err "缺少 shasum/sha256sum，无法校验完整性，拒绝安装"
    exit 1
  fi

  # 仅环境不支持验签时允许 pin 兜底，签名无效须拒绝。
  if has_sign_pubkey; then
    local sig_rc=0
    verify_manifest_signature "$checksum_file" "$BASE/$VERSION/SHA256.txt.sig" || sig_rc=$?
    case "$sig_rc" in
      0) signature_verified=1; log "SHA256.txt 签名校验通过" ;;
      2)
        if has_pinned; then
          warn "当前 openssl 不支持 ed25519 验签，改用包内固定的清单哈希作为信任根"
        else
          err "无法校验发布签名（需要支持 ed25519 的 openssl），且包内无固定清单哈希，拒绝安装"
          exit 1
        fi
        ;;
      *)
        err "SHA256.txt 签名校验失败（签名缺失、无效或验签执行失败），拒绝安装"
        exit 1
        ;;
    esac
  fi

  # 未验签则匹配固定清单哈希；二进制校验始终执行。
  if [[ "$signature_verified" -eq 0 ]] && has_pinned && [[ "$manifest_actual" != "$(lower "$PINNED_MANIFEST_SHA256")" ]]; then
    err "SHA256.txt 清单校验失败（发布物与包内固定哈希绑定不一致），拒绝安装"
    err "  当前未完成发布签名校验；请更新 skill 或使用支持验签的安装方式"
    err "  期望: $PINNED_MANIFEST_SHA256"
    err "  实际: $manifest_actual"
    exit 1
  fi

  local expected="" h f cnt=0
  while read -r h f _; do
    [[ "$f" == "$ARTIFACT" ]] || continue
    [[ "$h" == *[!0-9a-fA-F]* ]] && continue
    [[ ${#h} -eq 64 ]] || continue
    cnt=$((cnt + 1))
    expected="$h"
  done < "$checksum_file"
  if [[ "$cnt" -eq 0 ]]; then
    err "SHA256.txt 中未找到 $ARTIFACT 的合法校验条目，拒绝安装"
    err "  清单共 $(wc -l < "$checksum_file" | tr -d ' ') 行，前 5 行如下："
    head -n 5 "$checksum_file" | while IFS= read -r l; do err "    $l"; done
    exit 1
  fi
  if [[ "$cnt" -gt 1 ]]; then
    err "SHA256.txt 中 $ARTIFACT 存在 $cnt 条校验条目（清单歧义），拒绝安装"; exit 1
  fi
  expected="$(lower "$expected")"

  actual="$(lower "$(sha256_of "$TMP_BIN")")"
  if [[ "$actual" != "$expected" ]]; then
    err "SHA256 校验失败: $ARTIFACT"
    err "  期望: $expected"
    err "  实际: $actual"
    exit 1
  fi
  log "SHA256 校验通过: $ARTIFACT"
}
verify_checksum

if has_channel; then
  chmod 755 "$TMP_BIN"
  run_install_self "$TMP_BIN" || exit $?
else
  # 无渠道开发包仅原子替换普通文件入口。
  [[ "$NO_SWITCH" -eq 0 ]] || { err "无渠道安装不能保证 WESTOCK_NO_SWITCH，请使用带渠道标识的安装包"; exit 1; }
  if [[ -L "$DEST" || ( -e "$DEST" && ! -f "$DEST" ) ]]; then
    err "拒绝直接覆盖非普通文件入口: ${DEST}"; exit 1
  fi
  mkdir -p "$INSTALL_DIR" || { err "无法创建安装目录: ${INSTALL_DIR}（权限不足？）"; exit 1; }
  TMP_STAGE="$(mktemp "$INSTALL_DIR/.westock-install.XXXXXX")"
  cp "$TMP_BIN" "$TMP_STAGE"
  chmod 755 "$TMP_STAGE"
  mv -f "$TMP_STAGE" "$DEST" || { err "无法写入: ${DEST}（目录无写权限？）"; exit 1; }
  TMP_STAGE=""
  log "✅ 已安装 → ${DEST}（直接安装）"
fi

path_hint
