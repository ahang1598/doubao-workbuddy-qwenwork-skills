#!/usr/bin/env bash
# 可选环境初检，不执行构建/安装，不证明版本兼容或构建通过。
# bash scripts/check_android_env.sh [项目根目录] [build|run|offline]
# 退出：0 未发现所选层阻塞；1 有阻塞；2 参数错误。
set -u
ROOT="${1:-.}"
MODE="${2:-build}"
case "$MODE" in build|run|offline) ;; *) echo '[ERROR] mode: build|run|offline' >&2; exit 2 ;; esac
if [ "$#" -gt 2 ] || [ ! -d "$ROOT" ]; then
    echo '[ERROR] 提供有效项目目录及可选模式' >&2; exit 2
fi
BLOCKS=0
block() { echo "[BLOCKING] $*"; BLOCKS=$((BLOCKS + 1)); }
info() { echo "[INFO] $*"; }
ok() { echo "[OK] $*"; }
if [ "$MODE" = offline ]; then
    info 'offline：仅离线审阅，不探测工具链/设备；按原仓库约定复验。'
    exit 0
fi
PROJECT="$ROOT"
if [ ! -f "$ROOT/settings.gradle" ] && [ ! -f "$ROOT/settings.gradle.kts" ] && [ -d "$ROOT/android" ]; then
    PROJECT="$ROOT/android"
fi
normalize() {
    [ -n "$1" ] || { printf '\n'; return; }
    if command -v cygpath >/dev/null 2>&1; then cygpath -u "$1"; else printf '%s\n' "$1"; fi
}
# JAVA_HOME 优先，与 wrapper 行为一致；都检查 java 与 javac 可执行。
JAVA_CMD=java
JAVAC_CMD=javac
if [ -n "${JAVA_HOME:-}" ]; then
    JDK_DIR=$(normalize "$JAVA_HOME")
    JAVA_CMD="$JDK_DIR/bin/java"; JAVAC_CMD="$JDK_DIR/bin/javac"
fi
if "$JAVA_CMD" -version >/dev/null 2>&1 && "$JAVAC_CMD" -version >/dev/null 2>&1; then
    ok 'java 与 javac 可运行；所需 JDK 版本另与 Gradle/AGP 核对'
else
    block 'JDK 不可用：检查 JAVA_HOME 或 PATH 中的 java/javac'
fi
SDK_DIR=''
SDK_UNCERTAIN=0
# local.properties 为工程配置，优先于环境变量；不输出本地路径。
if [ -f "$PROJECT/local.properties" ]; then
    SDK_RAW=$(sed -n 's/^[[:space:]]*sdk\.dir[[:space:]]*[=:][[:space:]]*//p' "$PROJECT/local.properties" | head -n1 | tr -d '\r')
    if [ -n "$SDK_RAW" ]; then
        case "$SDK_RAW" in *'\u'*|*'\') SDK_UNCERTAIN=1 ;; esac
        SDK_RAW=$(printf '%s\n' "$SDK_RAW" | sed 's/\\:/:/g; s/\\ / /g; s/\\\\/\\/g')
        SDK_DIR=$(normalize "$SDK_RAW")
    else
        SDK_UNCERTAIN=1
    fi
fi
if [ -z "$SDK_DIR" ]; then SDK_DIR=$(normalize "${ANDROID_HOME:-${ANDROID_SDK_ROOT:-}}" ); fi
if [ -d "$SDK_DIR" ]; then
    ok '找到 SDK 目录；继续核对实际组件'
    PLATFORMS=("$SDK_DIR"/platforms/android-*/android.jar)
    BUILD_TOOLS=("$SDK_DIR"/build-tools/*/aapt2 "$SDK_DIR"/build-tools/*/aapt2.exe)
    [ -f "${PLATFORMS[0]}" ] || block 'SDK 无可见 platform android.jar'
    FOUND=0
    for f in "${BUILD_TOOLS[@]}"; do [ -x "$f" ] && FOUND=1; done
    [ "$FOUND" -eq 1 ] || block 'SDK 无可执行 build-tools aapt2'
    info '平台/build-tools 的具体版本、license 与工程配置须由实际 Gradle 配置验证'
elif [ "$SDK_UNCERTAIN" -eq 1 ]; then
    info 'local.properties 超出常见 sdk.dir= / sdk.dir: 单行格式或未见该键；需手工核对，不据此判 SDK 缺失'
else
    block '未找到工程配置指定的有效 SDK；检查 local.properties/ANDROID_HOME/ANDROID_SDK_ROOT'
fi
if { [ -f "$PROJECT/gradlew" ] || [ -f "$PROJECT/gradlew.bat" ]; } &&
   [ -f "$PROJECT/gradle/wrapper/gradle-wrapper.jar" ] &&
   [ -f "$PROJECT/gradle/wrapper/gradle-wrapper.properties" ]; then
    ok 'wrapper 启动文件、JAR 与 properties 存在；未实际启动'
else
    block '所选构建副本缺完整 wrapper；若审阅导出约定省略，请在原仓库构建，不改源码版本链'
fi
NATIVE=0
for f in "$PROJECT/CMakeLists.txt" "$PROJECT/app/src/main/cpp/CMakeLists.txt" "$PROJECT/app/src/main/jni/Android.mk"; do
    [ -f "$f" ] && NATIVE=1
done
GRADLE_FILES=("$PROJECT"/build.gradle "$PROJECT"/build.gradle.kts "$PROJECT"/*/build.gradle "$PROJECT"/*/build.gradle.kts)
if grep -qE 'externalNativeBuild|ndkBuild|cmake' "${GRADLE_FILES[@]}" 2>/dev/null; then
    info 'Gradle 文本有 native 关键词（可能为注释/自定义入口）；按实际生效配置核对，不仅凭文本判阻塞'
fi
if [ "$NATIVE" -eq 1 ]; then
    NDK_FOUND=0
    NDK_CANDIDATES=("${ANDROID_NDK_HOME:-}" "$SDK_DIR"/ndk/* "$SDK_DIR/ndk-bundle")
    for candidate in "${NDK_CANDIDATES[@]}"; do
        candidate=$(normalize "$candidate")
        [ -f "$candidate/source.properties" ] || continue
        for compiler in "$candidate"/toolchains/llvm/prebuilt/*/bin/clang "$candidate"/toolchains/llvm/prebuilt/*/bin/clang.exe; do
            [ -x "$compiler" ] && NDK_FOUND=1
        done
    done
    [ "$NDK_FOUND" -eq 1 ] && ok '发现 NDK 元数据及 LLVM 编译器候选' || block '未找到含 LLVM 编译器的 NDK，空 ndk 目录或仅 CMake 不足'
    # ndkBuild 不要求 CMake；CMake 工程单独检查。
    if [ -f "$PROJECT/CMakeLists.txt" ] || [ -f "$PROJECT/app/src/main/cpp/CMakeLists.txt" ]; then
        CMAKE_FOUND=0
        if command -v cmake >/dev/null 2>&1 && cmake --version >/dev/null 2>&1; then CMAKE_FOUND=1; fi
        for c in "$SDK_DIR"/cmake/*/bin/cmake "$SDK_DIR"/cmake/*/bin/cmake.exe; do
            if [ -x "$c" ] && "$c" --version >/dev/null 2>&1; then CMAKE_FOUND=1; fi
        done
        [ "$CMAKE_FOUND" -eq 1 ] && ok '发现可运行 CMake 候选' || block 'CMake 不可运行；仅有 NDK 不足'
    fi
    info 'native 为常见入口初检；候选工具的版本/宿主 ABI/Gradle 选择及自定义路径仍须另核'
else
    info '常见入口未发现 native 配置；多模块/自定义路径按工程另核，不据此断言无 native'
fi
if [ "$MODE" = run ]; then
    ADB_CMD=adb
    if ! command -v adb >/dev/null 2>&1; then
        ADB_CMD="$SDK_DIR/platform-tools/adb"
        [ -x "$ADB_CMD" ] || ADB_CMD="$SDK_DIR/platform-tools/adb.exe"
    fi
    if DEVICES=$("$ADB_CMD" devices 2>/dev/null); then
        COUNT=$(printf '%s\n' "$DEVICES" | awk 'NR>1 && $2=="device" {n++} END {print n+0}')
        if [ "$COUNT" -eq 1 ]; then ok '发现一台已授权设备；未安装或启动应用'
        elif [ "$COUNT" -gt 1 ]; then info '多台已授权设备；实际操作前明确目标并使用 adb -s'
        else block '无已授权设备（可能 unauthorized/offline/未连接），仅阻塞设备复验'; fi
    else
        block 'adb 不可执行或查询失败，仅阻塞设备复验'
    fi
else
    info 'build：不检查 adb/设备，设备状态不阻塞打包'
fi
echo "== 初检结束：所选层阻塞项 $BLOCKS；不代表构建/运行已通过 =="
[ "$BLOCKS" -eq 0 ]
