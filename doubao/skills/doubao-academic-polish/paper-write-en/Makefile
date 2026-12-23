# paper-write-en 交付编排（Makefile 声明式）
#
# 设计原则见同目录 SKILL.md。核心：控制流在 make 里，不在模型脑子里。
# 模型只需运行 `make`，make 依赖图会强制 prepare -> write -> deliver 的顺序，
# 任何一步的产物或检查未过，都会停在最早未满足的那一步并打印修复指令。
#
# 状态即产物文件：不存在 handoff.json，不存在模型维护的 state.json。
# 阶段是否完成，由脚本检查 .workflow/ 下真实文件算出。
#
# 与中文侧的唯一实质差异：prepare 阶段的来源门是 verify_literature.py 的
# 真实性联网核验（Crossref/OpenAlex/Semantic Scholar 三源），只有 A/B 级、
# 通过 title/author/doi 校验的文献进 core_literature。需要引用时无网会阻断。
#
# 用法：
#   make prepare     校验 meta + 候选文献验真
#   make write       校验英文正文（引用体例/章节顺序/词数）
#   make deliver     按 meta.output_target 生成终稿或交付飞书（默认目标）
#   make status      打印 PASS / BLOCKED / DRAFT_ONLY
#   make clean       清理交付中间产物
#
# 明确篇幅写入 meta.json 的 min_words/max_words；标题取终稿首个一级标题。

SHELL := /bin/bash
.SHELLFLAGS := -eu -o pipefail -c
.ONESHELL:
.PHONY: all prepare write deliver status clean help

# ---- 可配置变量 ----
WF          := .workflow
SCRIPTS     := scripts
STYLE       ?= apa7
MIN_WORDS   ?=
MAX_WORDS   ?=
MIN_CORE    ?= 1
# 仅无引用任务可设为1；needs_citation=yes时离线模式会阻断prepare。
OFFLINE     ?= 0
# 仅当用户已针对本次交付文档明确授权 anyone_readable 公网档位时设为1。
PUBLIC_LARK ?= 0
override PUBLIC_LARK_ORIGIN := $(origin PUBLIC_LARK)
export PUBLIC_LARK PUBLIC_LARK_ORIGIN

# ---- 产物文件（即状态）----
META        := $(WF)/meta.json
CANDIDATES  := $(WF)/candidates.json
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
LARK_PERMISSION := $(WF)/lark_permission.json
LARK_PATCH  := $(WF)/lark_permission_patch.json
LARK_ERROR  := $(WF)/lark_error.log
REGISTRY    := $(SCRIPTS)/quality-registry.sample.json

OFFLINE_FLAG := $(if $(filter 1,$(OFFLINE)),--offline,)
WORD_RANGE_FLAGS := $(if $(strip $(MIN_WORDS)),--min-words $(MIN_WORDS)) $(if $(strip $(MAX_WORDS)),--max-words $(MAX_WORDS))

all: deliver

# ---- 阶段一：准备（任务定位 + 候选文献验真）----
# 产物：meta.json、（需引用时）candidates.json。通过后写 prepare_check.json、verified_refs.json。
prepare: $(META)
	@mkdir -p $(WF)
	@echo "=== [prepare] 校验元数据并对候选文献验真 ==="
	@python3 $(SCRIPTS)/check_prepare.py \
		--meta $(META) \
		--candidates $(CANDIDATES) \
		--workflow $(WF) \
		--min-core $(MIN_CORE) \
		--quality-registry $(REGISTRY) \
		$(OFFLINE_FLAG) \
		--write-report $(PREPARE_OK)
	@echo "[prepare] 通过"

$(META):
	@mkdir -p $(WF)
	@echo "❌ 缺少 $(META)"
	@echo "请创建 $(META)，示例："
	@echo '  {"mode":"draft","task_scope":"full_paper","paper_type":"research_article",'
	@echo '   "citation_style":"apa7","needs_citation":"yes","output_target":"markdown_only"}'
	@echo "需要引用时还需创建 $(CANDIDATES)：{\"references\":[{title,first_author,url,doi,...}]}。"
	@exit 1



# ---- 阶段二：写作（英文正文成稿）----
write: prepare $(DRAFT)
	@echo "=== [write] 校验英文正文形态 ==="
	@python3 $(SCRIPTS)/check_draft.py \
		--input $(DRAFT) \
		--meta $(META) \
		--verified-refs $(WF)/verified_refs.json \
		--original $(ORIGINAL) \
		--revision-contract $(REVISION_CONTRACT) \
		$(WORD_RANGE_FLAGS) \
		--write-report $(DRAFT_OK)
	@echo "[write] 通过"

$(DRAFT):
	@echo "❌ 缺少正文 $(DRAFT)"
	@echo "请把英文论文正文写入 $(DRAFT)：按 subskill 各 guide 的章节顺序，"
	@echo "只用已验真文献，文内引用用作者-年份或编号，文末 References 按体例，"
	@echo "正文为连贯论述不用列表，不残留验真中间字段。"
	@exit 1



# ---- 阶段三：交付（终稿 + 飞书 + 读回）----
$(FINAL): write
	@cp $(DRAFT) $(FINAL)
	@echo "[deliver] 终稿已生成 $(FINAL)"

# 仅飞书目标执行外部操作。实际状态由 status.py 读取校验报告判定。
deliver: $(FINAL)
	@python3 $(SCRIPTS)/deliver_lark.py "$(WF)" "$$PUBLIC_LARK" "$$PUBLIC_LARK_ORIGIN"
	@python3 $(SCRIPTS)/status.py --workflow $(WF)

status:
	@python3 $(SCRIPTS)/status.py --workflow $(WF)

clean:
	@rm -f $(PREPARE_OK) $(DRAFT_OK) $(LARK_OK) $(DOC_RESULT) $(DOC_UPDATE) $(DOC_FETCH) $(LARK_PERMISSION) $(LARK_PATCH) $(LARK_ERROR) $(WF)/verified_refs.json $(WF)/verification_report.json $(WF)/verification_cache.json
	@echo "已清理交付中间产物，正文与候选文献保留。"

help:
	@echo "make prepare | write | deliver | status | clean"
	@echo "交付目标只读取 $(META) 的 output_target=lark|markdown_only"
	@echo "变量：STYLE MIN_WORDS MAX_WORDS MIN_CORE OFFLINE PUBLIC_LARK"
	@echo "持久篇幅要求写入 meta.json 的 min_words/max_words；命令行变量仅覆盖本次调用。"
	@echo "PUBLIC_LARK=1 仅在用户已明确授权本次文档使用 anyone_readable 公网档位时传入"


