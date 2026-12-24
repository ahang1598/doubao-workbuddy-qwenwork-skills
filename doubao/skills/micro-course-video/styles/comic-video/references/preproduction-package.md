# 飞书策划交付文档规范

## 文档结构
文档是可审阅故事与唯一 `PREPRODUCTION_PACKAGE` 交接源；只包含历史内容、镜头语义和旁白，不包含任务视觉资产、具体音色、BGM 选曲或输出尺寸（BGM 是生产期按 [BGM 生产](bgm-production.md) 单独确定的音乐资产）。正文按以下顺序：阅读摘要、制作目标、史料基准、儿童绘本参考、史实账本、事实清单、故事大纲、人物/地点锚点、逐镜六列表、唯一旁白审核稿、语义建议、生产提示/待确认状态、完整 JSON。

史料记录白话主版本、对应原文、篇章、译注者、URL、版本差异及边界；绘本记录书名/作者绘者/出版社/ISBN/URL/可见范围/表达启发，无可靠结果明确说明。账本区分 fact/legend/dramatized/pending，不凭情境改写虚构决定性事实。

逐镜采用 `镜号｜时长｜素材状态｜画面内容｜逐字旁白｜无声原因` 六列。唯一旁白审核稿按场景和镜头顺序提取全部非空 narration，不新增连接句、镜号或说明。

## 完整结构示例
以下只演示字段和可通过结构检查的草案，`example.com` 不是史料证据；生产项目必须替换来源和证据内容。故事大纲和分镜从第一步直接采用纯旁白叙事，不先写角色台词；不包含对白列、对白审核稿、`dialogues` 字段或任何对白转换分支。

```json
{
  "schema": "PREPRODUCTION_PACKAGE",
  "title": "围魏救赵",
  "dynasty": "战国",
  "audience": "7—10岁儿童",
  "target_duration_seconds": 13,
  "historical_note": "结构演示；正式项目需记录可核验白话主版本及对应原文、版本差异和证据边界。",
  "claims": [
    {"id": "claim-001", "claim": "赵国向齐国求援", "status": "pending", "source_title": "", "source_url": "", "usage": "仅结构演示，待史料核验", "note": "不得作为正式证据"}
  ],
  "fact_checklist": [
    {"id": "fact-001", "category": "quote_attribution", "statement": "核对求援人物与行动来源", "claim_ids": ["claim-001"], "status": "pending", "note": "正式项目需完成核验"}
  ],
  "characters": [
    {"id": "character-zhao-messenger", "name": "赵国使者", "role": "求援者", "age_context": "成年", "first_scene_id": "scene-001", "identity_anchors": {"face": "焦急恳切", "face_shape": "窄长脸、下巴偏尖、颧骨清瘦", "eyes_brows": "八字眉微蹙、细长眼、眉眼距近、眼神慌张", "nose_mouth": "瘦直鼻梁、薄唇微抿", "facial_hair": "无须、仅下颌淡青胡茬", "skin_marks": "面色偏黄、一路风尘、眼下淡青", "hair_or_headwear": "束发戴远游冠", "costume_identity": "青灰使者深衣、腰束革带", "body": "清瘦偏高", "props": ["竹简"]}},
    {"id": "character-qi-official", "name": "齐国官员", "role": "接简者", "age_context": "中年", "first_scene_id": "scene-001", "identity_anchors": {"face": "沉稳威严", "face_shape": "方圆脸、下颌宽厚、颧骨平缓", "eyes_brows": "浓平眉、细长眯眼、眉眼距宽、目光沉稳", "nose_mouth": "阔鼻准头圆、嘴唇厚实", "facial_hair": "上唇整齐短髭、下颌三缕长须", "skin_marks": "面色红润、额间一道浅横纹", "hair_or_headwear": "束发戴进贤冠", "costume_identity": "绛色官服、宽袖曲裾", "body": "敦实中等个", "props": ["案几"]}}
  ],
  "locations": [
    {"id": "location-qi-hall", "name": "议事厅", "anchors": ["正中案几", "左侧立柱", "后方地图"]}
  ],
  "narrator_direction": {"tone": "清楚克制", "pace": "自然", "energy": "适中", "emotion_curve": "由紧张转坚定", "pronunciation_overrides": [], "audition_text": "赵国撑不住了，只能向齐国求援。"},
  "scenes": [
    {
      "id": "scene-001", "order": 1, "title": "使者求援", "historical_claim": "赵国向齐国求援", "claim_ids": ["claim-001"], "source_status": "pending", "visual_group": "qi-hall", "visual_dependencies": [], "location_id": "location-qi-hall", "characters": ["character-zhao-messenger", "character-qi-official"], "must_show": ["递竹简", "接简"], "shot_intent": "从危机到求援行动",
      "shots": [
        {"id": "scene-001-shot-01", "purpose": "交代求援", "content": "中景，使者入厅双手捧简", "narration": "赵国撑不住了，只能向齐国求援。", "silent_reason": null, "duration_seconds": 5, "material_status": "generate_new", "reuse_source_id": null},
        {"id": "scene-001-shot-02", "purpose": "行动推进", "content": "近景，官员郑重接简", "narration": "使者送来求援竹简，官员赶忙去禀报。", "silent_reason": null, "duration_seconds": 6, "material_status": "generate_new", "reuse_source_id": null},
        {"id": "scene-001-shot-03", "purpose": "短暂停顿", "content": "沿用上一镜，停留片刻", "narration": "", "silent_reason": "求援行动落下后的停顿", "duration_seconds": 2, "material_status": "continue_previous", "reuse_source_id": null}
      ],
      "estimated_duration_seconds": 13, "mood": "紧张", "transition_intent": "转入决策"
    }
  ],
  "production_notes": {"locked_text": false, "excluded_elements": [], "open_questions": ["需核验正式史料，示例不可直接生产"], "recommended_parallel_groups": [["scene-001"]]}
}
```

## 字段纪律
- `schema` 为 PREPRODUCTION_PACKAGE；根/嵌套字段以校验器定义为准，不添加视觉文件/音频路径。
- `target_duration_seconds` 等于各镜规划时长总和，每场 estimated 等于该场各镜之和；规划与最终时间轴的总时长按用户要求和教学内容确定，不设固定上限。
- 非pending claims提供来源标题和HTTP(S) URL；pending信息不能以确定口吻进入正式作品。
- fact类别限 map/prop_scale/identity/quote_attribution/in_image_text；状态 confirmed/pending，claim引用有效。
- 人物含身份/年龄/first_scene_id及身份锚点；地点anchors非空。身份锚点分两层：
  - 兼容底线字段 `face`、`hair_or_headwear`、`costume_identity`、`body`、`props` 必填，其中 `face` 只写整体神态/气质（如“焦急恳切”“沉稳威严”），不承担骨相区分，`props` 为字符串数组。
  - 结构化面部字段 `face_shape`（脸型/下颌/颧骨）、`eyes_brows`（眉形/眼型/眉眼距/眼神）、`nose_mouth`（鼻型/唇形）、`facial_hair`（胡须须发的具体形制）、`skin_marks`（肤色明暗/年龄纹理/痣疤等记号）为具名人物区分的主力。核心具名人物应逐项填齐，仅缺这些字段时结构校验给 warning 不阻断旧包；填了就必须是非空字符串。
  - 先靠脸、再靠装：策划阶段建立角色差异表，任意两个同片具名人物至少在 2 个面部结构维度和 1 个体型/冠帽/服装维度上明确不同；禁止只换衣帽、面部描述雷同。校验器对在所有共同区分维度上取值完全相同的两个人物直接报错。
- narrator_direction只描述语义，不放voice_id。pronunciation_overrides是读音审查提示，不自动替换锁定文本；实际读音用客观指标或 ASR 复核，无法确认的列入交付说明的未覆盖项。其情绪曲线可作为生产期 BGM 选曲的输入，但策划包本身不写 bgm_id、音频路径或混音参数。
- 每镜必含 id/purpose/content/narration/silent_reason/duration_seconds/material_status/reuse_source_id。
- 仅旁白/无声二选一：narration非空则silent_reason=null；narration为空则silent_reason非空。
- 策划包不支持 `dialogues` 字段，即使 `[]` 也属于不允许的字段；草案校验即阻断。不是先写对白再转旁白，而是从故事大纲和分镜设计源头直接编写旁白。
- continue_previous仅无声，隐式沿用紧邻前镜且reuse_source_id=null；reuse_existing才填更早镜ID。
- visual_group必填；所有ID唯一、引用有效、依赖无环、并行分组不能含直接依赖场景。
- 首次 locked_text=false，可运行结构校验；四道自检门（史实/叙事/文本/字幕预算）通过后由执行方自行改 true（自锁）。生产和case入口使用 `--require-locked`；结构合法不等于已自检通过。

## 发布检查
核对史料/绘本证据、因果顺序、全部镜头文本和审核稿逐字同序、时长现算、人物地点锚点、证据边界及所有待确认项。策划文档与自检记录保留在同一份 `lark-doc` 文档中供追溯，不作为用户确认门；内容改变需重新自锁并检查受影响下游。
