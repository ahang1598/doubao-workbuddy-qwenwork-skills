# paper-write-zh 交付编排（Makefile 声明式）
#
# 设计原则见同目录 SKILL.md。核心：控制流在 make 里，不在模型脑子里。
# 模型只需运行 `make`，make 依赖图会强制 prepare -> write -> deliver 的顺序，
# 任何一步的产物或检查未过，都会停在最早未满足的那一步并打印修复指令。
#
# 状态即产物文件：不存在 handoff.json，不存在模型维护的 state.json。
# 阶段是否完成，由脚本检查 .workflow/ 下真实文件算出。
#
# 用法：
#   make prepare     只跑准备阶段检查
#   make write       跑到写作阶段检查（自动先要求 prepare 通过）
#   make deliver     按 meta.output_target 交付（默认目标，自动串起前两阶段）
#   make status      打印三态结论 PASS / BLOCKED / DRAFT_ONLY
#   make clean       清理交付中间产物（不删正文与来源池）
#
# 明确篇幅写入 meta.json 的 min_chars/max_chars；标题取终稿首个一级标题。

SHELL := /bin/bash
.SHELLFLAGS := -eu -o pipefail -c
.ONESHELL:
.PHONY: all prepare write deliver status clean help

# ---- 可配置变量 ----
WF          := .workflow
SCRIPTS     := scripts
MIN_CHARS   ?=
MAX_CHARS   ?=
MIN_SOURCES ?= 3
# 来源池默认必须含可追溯 URL；沙箱无外网只校验字段存在，不校验可达。
REQUIRE_URL ?= 1
# 仅当用户针对本次文档明确授权“互联网获得链接者可读”时设为 1。
PUBLIC_LARK ?= 0
override PUBLIC_LARK_ORIGIN := $(origin PUBLIC_LARK)
export PUBLIC_LARK PUBLIC_LARK_ORIGIN

# ---- 产物文件（即状态）----
META        := $(WF)/meta.json
SOURCE_POOL := $(WF)/source_pool.md
DRAFT       := $(WF)/paper_draft.md
ORIGINAL    := $(WF)/original_draft.md
REVISION_CONTRACT := $(WF)/revision_contract.json
FINAL       := $(WF)/paper_final.md
PREPARE_OK  := $(WF)/prepare_check.json
DRAFT_OK    := $(WF)/draft_check.json
LARK_OK     := $(WF)/lark_check.json
DOC_RESULT  := $(WF)/doc-result.json
DOC_UPDATE  := $(WF)/doc-update-result.json
DOC_FETCH   := $(WF)/doc_fetch.xml
PERMISSION_RESULT := $(WF)/permission-result.json

URL_FLAG    := $(if $(filter 1,$(REQUIRE_URL)),--require-url,)
DRAFT_RANGE_FLAGS := $(if $(strip $(MIN_CHARS)),--min-chars $(MIN_CHARS)) $(if $(strip $(MAX_CHARS)),--max-chars $(MAX_CHARS))

all: deliver

# ---- 阶段一：准备（读材料 + 来源池可追溯检查）----
# 产物：meta.json、（需引用时）source_pool.md。检查通过写 prepare_check.json。
prepare: $(META)
	@mkdir -p $(WF)
	@echo "=== [prepare] 校验任务元数据与来源池可追溯字段 ==="
	@python3 $(SCRIPTS)/check_prepare.py \
		--meta $(META) \
		--source-pool $(SOURCE_POOL) \
		--min-sources $(MIN_SOURCES) \
		$(URL_FLAG) \
		--write-report $(PREPARE_OK)
	@echo "[prepare] 通过"

$(META):
	@mkdir -p $(WF)
	@echo "❌ 缺少 $(META)"
	@echo "请创建 $(META)，示例："
	@echo '  {"mode":"draft","task_scope":"full_paper","paper_type":"journal",'
	@echo '   "discipline_branch":"technical","needs_citation":"yes",'
	@echo '   "output_target":"markdown_only","citation_style":"gbt7714_numeric"}'
	@echo "需要引用时还需创建 $(SOURCE_POOL)，每条来源含题录、核验状态、"
	@echo "核验依据与可访问 URL；只有状态为“已核验”的条目计入来源数。"
	@exit 1



# ---- 阶段二：写作（蓝图 + 成稿）----
# 依赖 prepare 通过。产物：paper_draft.md。检查通过写 draft_check.json。
write: prepare $(DRAFT)
	@echo "=== [write] 校验正文形态 ==="
	@python3 $(SCRIPTS)/check_draft.py \
		--input $(DRAFT) \
		--meta $(META) \
		--source-pool $(SOURCE_POOL) \
		--original $(ORIGINAL) \
		--revision-contract $(REVISION_CONTRACT) \
		$(DRAFT_RANGE_FLAGS) \
		--write-report $(DRAFT_OK)
	@echo "[write] 通过"

$(DRAFT):
	@echo "❌ 缺少正文 $(DRAFT)"
	@echo "请把论文正文写入 $(DRAFT)：按学科结构分节，文献性判断带文内引用，"
	@echo "只用已核验来源，正文不残留 ** 加粗、emoji、AI 过程说明。"
	@exit 1



# ---- 阶段三：交付（清洁终稿 + 飞书 + 读回）----
# 终稿由检查通过的正文生成。这里做最小清洁：直接复制为 final，
# 深度清洁规则已在 check_draft 拦截，故终稿等同通过检查的正文。
$(FINAL): write
	@cp $(DRAFT) $(FINAL)
	@echo "[deliver] 终稿已生成 $(FINAL)"
# 仅飞书目标执行外部操作。实际状态由 status.py 读取校验报告判定。
deliver: $(FINAL)
	@python3 $(SCRIPTS)/deliver_lark.py "$(WF)" "$$PUBLIC_LARK" "$$PUBLIC_LARK_ORIGIN"
	@python3 $(SCRIPTS)/status.py --workflow $(WF)

status:
	@python3 $(SCRIPTS)/status.py --workflow $(WF)

# 只清交付中间产物；保留 meta、来源池、正文、终稿，支持增量重跑。
clean:
	@rm -f $(PREPARE_OK) $(DRAFT_OK) $(LARK_OK) $(DOC_RESULT) $(DOC_FETCH) \
		$(PERMISSION_RESULT) $(DOC_UPDATE) $(WF)/doc-result.tmp.json $(WF)/permission-result.tmp.json
	@echo "已清理交付中间产物，正文与来源池保留。"

help:
	@echo "make prepare | write | deliver | status | clean"
	@echo "交付目标只读取 $(META) 的 output_target：markdown_only | markdown_and_lark"
	@echo "变量：MIN_CHARS MAX_CHARS MIN_SOURCES REQUIRE_URL PUBLIC_LARK"
	@echo "持久篇幅要求写入 meta.json 的 min_chars/max_chars；命令行变量仅覆盖本次调用。"
	@echo "PUBLIC_LARK=1 仅表示用户明确授权本次文档为互联网获得链接者可读。"


