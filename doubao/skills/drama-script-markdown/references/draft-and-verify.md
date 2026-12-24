# 草稿与校验

承接 [成稿规则](screenplay-rules.md) 的第 1、2 步。下文的闪回示例见该文件。

3. 逐集写分场草稿。在 `draft.json` 根对象填写共用的 `person_names`，例如 `{"人物101":"云枕宁","人物110":"云峥"}`。ID 使用字符串。每场含 `source_scene_id`（原始 `Scenes[].Id`）、`heading`、人物 ID 数组 `people_ids` 和按发生顺序排列的 `beats`。`heading` 只写地点、时间和内外，例如 `住宅-客厅 日 内`。每场每个 ID 只填一次，没有人物时填空数组。

   - 动作写成 `{"action":"角色抬手拦住来人。","action_segment_ids":[17]}`。按原顺序引用该场对应的 `Segments[].Id`。同一个片段内的动作若分在对白两侧，两段可分别引用同一个 ID。每段的 ID 列表按原顺序填写，且不重复。
   - 动作事实只在 `Scenes[].Plot` 中明确写出时，按原场描述确定先后，引用紧邻该动作位置的片段 ID 作为定位。该 ID 须属于草稿场次的 `source_scene_id`，且对应本集。例如，闪回示例用场次 `1` 的 `Plot` 确认捡珠动作，在 `1-2` 末尾用场次 `0` 的片段 `22` 定位闪回前。若草稿场次对应的原场在本集中没有带 ID 和 `Plot` 的片段，可依据原场描述写动作，省略 `action_segment_ids`。
   - 对白写成 `{"dialogue_ids":[8,9],"speaker_id":"人物101"}`。脚本按 `speaker_id` 取统一称呼，按 `dialogue_ids` 取原话。OS 和 VO 由脚本添加。表演提示和说话对象写在 `direction`。保留的 `Dialogues[].Id` 按时间顺序各引用一次。合并时可用 `separators` 设置断句标点。用 `text` 调整标点或空格时，须保留每条引用对白的全部文字和顺序。
   - 省略的非空对白 ID 列入 `omitted_dialogue_ids`，在同一级的 `omitted_dialogue_reasons` 逐条写依据，例如 `{"40":"VoiceDesc 明确为咳嗽，已写入动作"}`。没有省略项时用空数组，原因字段可省略。

   闪入、闪出分别填 `"transition":"flash_in"`、`"transition":"flash_out"`。接回前场时，在被接回的场次加本集唯一的 `scene_key`，在闪出场次用 `continues_scene` 引用它。脚本生成标记、场号和接场引用。闪回示例中的四场分别加以下字段。

   ```json
   [
     {"source_scene_id": 0},
     {"source_scene_id": 0, "scene_key": "living_room_night"},
     {"source_scene_id": 1, "transition": "flash_in"},
     {"source_scene_id": 1, "transition": "flash_out", "continues_scene": "living_room_night"}
   ]
   ```

   单视频且结果完整时，直接以该集草稿作为 `draft.json` 根对象。多视频或有待补项时，将各集放进根对象的 `episodes` 数组，给每集加 `video_index`。按 `Videos[].Index` 排序，以 `Dialogues[].VideoIndex` 归属对白，以片段的 `Vid` 和拼接时间归属画面。使用 `episodes` 时，若已知本批视频数，则在根对象加 `input_count`，从索引 `0` 开始为每个输入留一项。输入数量未知时，以结果中的视频索引为准。

   结果缺失或已确认与对应视频不符时，用 `{"video_index":3,"pending_reason":"工具未返回该视频的结果"}` 占位，填写实际原因。脚本会在对应标题下输出待补说明。

4. 每集草稿写完后，先对照本集原始结果核对，再处理下一集。

   - 确认本集原场齐全且顺序正确。按第 1 步逐段核对场头、切点和闪回标记，确认直接接续的时段一致。拆场时，把同一 `source_scene_id` 的子场合起来核对。
   - 逐场核对人物栏是否列齐实际出场角色和普通对白说话人。按人物称呼对照检查人物栏、动作、对白署名和表演提示中的称呼是否一致，同一人物是否重复列出。后续集数补充姓名依据时同步前面草稿，保留对白和内心独白原文中的称呼。
   - 按第 2 步核对动作正文。一个片段有多个关键动作时，逐个确认草稿是否写到，并核对动作发生在对白前、对白后，还是伴随对白发生。
   - 对照 `Dialogues` 检查原话、说话人、合并范围和每条省略依据，核对 OS、VO 及表演提示。本集有对白时，若超过半数对白段带表演提示，或没有任何一段带表演提示，按第 2 步复核。统计的是括号内的表演提示，OS、VO 和单独的说话对象提示不计入。
   - 发现问题就修改本集草稿，并复核涉及的原始片段和对白。

5. 合并已核对的草稿。将 `skill_dir` 设为本 Skill 的目录，按下列命令校验并渲染。脚本检查人物 ID、台词引用和动作片段 ID，并核对人物表登记的全名和有原始依据的自报姓名是否已同步到 `person_names`。每条普通对白的 `speaker_id` 必须在同一场的 `people_ids` 中。漏列时报告场号、人物 ID、称呼和对白 ID。按第 4 步核对姓名所指人物和动作内容，修正草稿后重新渲染，校验通过后才能上传。

   ```bash
   python3 "$skill_dir/scripts/format_screenplay.py" raw.json.gz draft.json --draft --verify-content --verify-people --name-review name-review.json --output 分场剧本.md
   ```

   每份原始结果使用一份完整草稿渲染。用户指定单集集号或起始集号时，加 `--episode N`，`N` 为该份结果的起始集号。获取阶段分批产生多份原始结果且使用默认集号时，用 `--video-start N` 延续编号，`N` 为该份结果首个视频在所有输入中的序号，从 1 开始。多份原始结果分别渲染到不同文件，再按输入顺序合并。

   姓名依据来自其他批的原始结果时，用 `--name-source 其他批原始结果.json.gz` 引入，可重复传入。确认记录的 `source_index` 默认是 `0`（当前原始结果），其他批按 `--name-source` 顺序从 `1` 编号。每批姓名确认文件使用本批草稿里的人物 ID。

   上传前检查成稿的集序、场号、转场标记、跨集人物称呼和版式。内容修改回到草稿，重新校验和渲染。
