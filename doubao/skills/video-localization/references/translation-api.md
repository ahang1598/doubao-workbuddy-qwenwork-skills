# 本地翻译控制协议

翻译推理在本地完成，所有输入校验、擦除画面文字合并、口播长度预算、原文防篡改、术语冻结与正式译稿落盘均由 `scripts/translate.py` 刚性控制。

## 准备翻译输入

按[翻译流程](translation.md#执行顺序)整理原文与已有术语，写入 `WORK_DIR/translation-input.json`：

- `target_language`：目标语言。
- `mode`：完整配音译制填写 `"dubbing"`（保留原 ASR 时间窗与分屏证据）；仅译文或仅字幕可省略。
- `segments`：填写 `id`、`start/end`、`speaker`、`source_raw`、`source_corrected`、`corrections` 及适用的 `style`、`delivery`、`speech_rate_hint`（仅非英/日语填写）。可附 `ocr`（对白字幕屏标 `"label": "dialogue"`）与 `router_observations`。
- `screen_texts`：完整译制省略该字段，由脚本从已校验的 `erasure-router.json` 自动合入；仅译文/仅字幕任务按需直接填写。
- `terms`：仅收录已确认固定译名（含 `id`、`term`、`translation`、`source`）。
- `context`：有依据的背景事实字符串数组，无则省略或填 `[]`。

## 阶段 1：生成前置审读任务包

```bash
python3 -B "$SKILL_DIR/scripts/translate.py" prepare --work-dir "$WORK_DIR"
```

脚本校验 `translation-input.json`、合并擦除决策中的 `screen_texts`、保存基准快照 `translation-source.json`，按 40 条原始容量分批生成 `WORK_DIR/translation/review-pack.json`。

## 阶段 2：提交预检与复核回执

依据 `review-pack.json` 中的 `guidelines` 完成前置审读，将结果写入 `WORK_DIR/translation/review-result.json`，包含：
- `status`：存在待查专名或原文疑点时为 `"needs_review"`，否则为 `"ready"`。
- `missing_terms`：`[{"term": "...", "ids": ["..."], "reason": "..."}]`。
- `source_issues`：`[{"id": "...", "text": "...", "reason": "..."}]`。
- `sentence_end_ids`：按输入顺序排列的完整语义单元末尾对白 ID 数组。
- `dubbing_join_after_ids`（仅 `mode="dubbing"`）：仅标记被 ASR 截断的紧密词/短语左侧 ID。

提交预检结果：

```bash
python3 -B "$SKILL_DIR/scripts/translate.py" commit-review \
  --work-dir "$WORK_DIR" \
  --input "$WORK_DIR/translation/review-result.json"
```

### 原文疑点与术语查证续跑

当 `commit-review` 返回 `status="needs_review"` 时：

1. **原文疑点核对（`phase="source_review"`）**：仅允许修改 `source_issues` 指明条目的 `source_corrected` 并补充 `corrections`，禁止改动其他条目或只读字段；随后写入 `WORK_DIR/translation-source-review.json`：
   ```json
   {
     "reviews": [{"id": "seg-01", "reason": "对照 OCR 确认原文无误"}],
     "missing_terms": []
   }
   ```
2. **缺失专名查证（`phase="term_review"`）**：将核实的固定译名追加到 `translation-input.json` 的 `terms`；查过仍未命中的专名写入 `WORK_DIR/translation-term-review.json`（`outcome` 为 `not_found` 或 `timeout`），并在 `terms` 末尾补充 `source="unverified"` 的统一译名：
   ```json
   {
     "reviews": [{"term": "专名", "query": "检索词", "outcome": "not_found", "reason": "未见官方译名，采用统一音译"}]
   }
   ```
3. 完成后直接续跑 `commit-review`（无需重复传 `--input`）：
   ```bash
   python3 -B "$SKILL_DIR/scripts/translate.py" commit-review --work-dir "$WORK_DIR"
   ```

全部复核通过后，脚本冻结 `translation-glossary.json`，执行语义合句生成 `translation-groups.json` 与 `translation-source-grouped.json`，并输出含逐段口播字数预算（`speech_budgets`）的 `WORK_DIR/translation/translate-pack.json`。

## 阶段 3：提交正式译稿

依据 `translate-pack.json` 中的 `guidelines`、`speech_budgets` 与 `terms` 完成翻译，将结果写入 `WORK_DIR/translation/translated-result.json`（支持单对象或 `{"batches": [...]}` 格式），执行刚性校验并落盘：

```bash
python3 -B "$SKILL_DIR/scripts/translate.py" commit \
  --work-dir "$WORK_DIR" \
  --input "$WORK_DIR/translation/translated-result.json"
```

脚本校验全部条目 ID 与顺序、拦截任何对 `start/end/speaker/source_raw/source_corrected/corrections` 的篡改、拒绝含 `{{}}` 未展开术语占位符的正文、自动复用对白 `spoken_text` 为 `subtitle_text`，校验通过后原子写出正式 `WORK_DIR/translation-record.json`。

只读查看当前翻译状态：

```bash
python3 -B "$SKILL_DIR/scripts/translate.py" status --work-dir "$WORK_DIR"
```

## 仅译文交付

仅交付译文 TXT 时，执行固定导出脚本生成 UTF-8 译文文件并结束任务：

```bash
python3 -B "$SKILL_DIR/scripts/export_translation.py" \
  --translation "$WORK_DIR/translation-record.json" \
  --output "$WORK_DIR/translation.txt"
```
