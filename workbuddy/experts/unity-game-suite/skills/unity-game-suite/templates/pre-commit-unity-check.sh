#!/usr/bin/env bash
# 提交前工程自检（git pre-commit 钩子示例）
#
# 用法：
#   1) 把 check_unity_project.py 与 project-spec.json 放进仓库（如 tools/ 目录）；
#   2) cp pre-commit-unity-check.sh .git/hooks/pre-commit && chmod +x .git/hooks/pre-commit
# 只跑与「提交即破坏」强相关的检查项，避免全量检查拖慢提交；
# 需要全量检查时把 --only 去掉即可。任何一项不通过都会阻止提交。

set -euo pipefail

SCRIPT="${UNITY_CHECK_SCRIPT:-tools/check_unity_project.py}"
SPEC="${UNITY_CHECK_SPEC:-tools/project-spec.json}"

if [ ! -f "$SCRIPT" ]; then
    echo "[pre-commit] 未找到检查脚本：$SCRIPT（可用 UNITY_CHECK_SCRIPT 指定），本次跳过"
    exit 0
fi

if ! command -v python3 >/dev/null 2>&1; then
    echo "[pre-commit] 未找到 python3，本次跳过工程自检（请先安装 Python 3）"
    exit 0
fi

python3 "$SCRIPT" . \
    --spec "$SPEC" \
    --only layout,metaPairing,guidUnique,scenes,buildSettings,danglingGuids \
    --fail-on-warn
