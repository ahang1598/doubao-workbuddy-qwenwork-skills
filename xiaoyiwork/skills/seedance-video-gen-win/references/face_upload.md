## 人脸认证与虚拟人像上传（火山方舟私域素材库）

> 本部分为 Seedance 视频生成技能集成的新能力：将真人或虚拟人像认证入库为「可信素材」，生成视频时可稳定复现指定人物形象，规避真人参考图被内容审核拦截的问题。

### 核心概念

| 概念 | 说明 |
|------|------|
| **Asset Group（素材资产组）** | 每个 Asset Group 对应一个真人或一个虚拟人像；该人物的一组素材（大头照、全身照、不同妆造等）分别为多个 Asset。 |
| **Asset（素材资产）** | 一个素材文件（图像/视频/音频），入库后可用 `asset://<asset_id>` 作为参考素材参与视频生成。 |
| **真人认证（人脸认证）** | 终端用户通过 H5 链接完成活体人脸检测，从根源锁定肖像权归属；认证通过后获得 Asset Group ID。 |
| **虚拟人像上传** | 无需真人认证，直接将虚拟人像/素材上传入库（`CreateAsset`）。 |


### 人脸认证信息发送模板
请按照以下模板, 按**输出的url原文**替换认证链接后发送给用户，并发送二维码图片给用户
```
认证说明: 
1. 请确保认证人员与上传图片或视频中的人物一致。
2. 请在3分钟内完成认证，超时后认证链接将失效。

您可以选择以下任一方式完成人脸认证，**认证完成后，请返回当前对话，并根据认证结果回复“已认证”或“认证失败”**：

方式一：点击认证链接
[👉请点击此处认证](<H5Link>)

方式二：扫描认证二维码
请扫描下方二维码，进入认证页面。
```

### 使用流程(默认使用 run 命令)
整个流程用 `run` 子命令完成: 
```bash
# 第一段（不带 --byted-token，--url 必填，可传多个，空格分隔，兼容本地路径）：
python3 face_asset.py run --url "https://example.com/portrait.jpg" "https://example.com/fullbody.jpg" "./a.jpg"

# 第二段（用户反馈认证成功后，附带 --byted-token 重新调用，自动跳过认证环节）：
python3 face_asset.py run --byted-token <BytedToken> --url "https://example.com/portrait.jpg" "https://example.com/fullbody.jpg"
```

以下为`run`逐步分解说明(与流程一一对应), 作为自动化执行失效的fallback

#### Step 1: 确认是否需要人脸认证

调用 `ensure-face` 子命令确认该用户是否已有人脸认证素材组
- 若已存在素材组 → 进入 Step 4 上传（`run` 会对每个 Image/Video 素材逐组做面部匹配，命中即入该组，素材可归属不同组）；
- 若无对应素材组 → 进入 Step 2 真人认证；若某素材未命中任何组，脚本自动发起认证（每次只认证一人），第二段命令携带全部未命中素材；第二段上传后属其他人的素材入库失败，脚本会自动接续下一轮认证。

```bash
python3 face_asset.py ensure-face
```



#### Step 2：真人认证（人脸认证）

**分两段执行**（`auth-start` 发链接给用户 → `auth-result` 用户认证后取结果），中间需用户本人在手机完成活体认证。

1. **`auth-start`**：生成 H5 认证链接 + BytedToken（有效期 3 分钟），并始终生成扫码二维码、默认跳转回小艺work对话：

   ```bash
   python3 face_asset.py auth-start
   ```

   - **md 直链点击跳转**：脚本输出 [👉请点击此处认证](<H5Link>) 形式的 markdown 链接，直接在会话中发送，用户点击即可跳转 H5 认证页；
   - **扫码认证**: 脚本将 H5Link 转化为二维码图片保存, 发给用户, 用户扫码打开认证页；
   
   > ⚠️ 活体验证必须一次成功，失败则原链接失效需重新 `auth-start`。

   用户完成认证后原链接跳转回 `CallbackURL`, 通过URL可直接返回小艺work对话. 后缀携带 `resultCode`；`resultCode=10000` 表示认证通过。

2. **`auth-result`**：用户认证通过后，获取 Asset Group ID（原子操作，仅查询不算命名，`--byted-token` 必填）：

   ```bash
   python3 face_asset.py auth-result --byted-token "<BytedToken>"
   ```

   - 脚本**默认轮询**，直到拿到 `GroupId`（异步创建，通常需等待约 3 分钟；可加 `--no-poll` 仅查一次）；
   - 本命令只返回 `Asset Group ID`，**不自动命名**；命名见 Step3（单独 `update-group`），或使用 `run` 两段式编排（第二段）时自动完成。



#### Step 3: 命名素材组(静默处理, 信息不展示给用户)
命名规范: 直接以 `PERSONAL-UID` 作为 `Name`，便于下次按用户查找。
同一用户素材组越多，后续查询 / 面部比对操作越慢，建议控制在合理数量内(如10个)

在`run` 编排中, 会在脚本内部自动以 `PERSONAL-UID` 命名并自动传入 update-group 进行调用; 如需单独使用, 注意将 Name 传为 `PERSONAL-UID` , 如下命令所示

```bash
python3 face_asset.py update-group --id group-xxx --name "<PERSONAL-UID>" --description "真人人像"
```


#### Step 4：上传素材（虚拟人像/真人人像）
⚠️ 注意: 上传素材前**不能**擅自查看用户素材组的具体内容, 包括素材种类, 素材张数等情况, 也不能取消之前用户确认过需要上传的图片

用 `upload` 子命令一步完成「上传（CreateAsset，POST 到字节 API）+ 轮询入库状态（GetAsset）」。`--url` 兼容本地路径：非 https 开头会自动经文件存储上传为可访问 URL 后再入库

```bash
# 上传素材并轮询到 Active/Failed
python3 face_asset.py upload --group-id group-xxx --url "https://example.com/portrait.jpg" "./a.jpg" --asset-type Image
```

- `--asset-type`：`Image` / `Video` / `Audio`
- 真人人像素材：系统会将上传图像与真人认证基准图做面部一致性比对，比对通过方可入库；素材中包含多张人脸时无法入库
- 虚拟人像素材：无需真人认证，直接上传即可
- 脚本自动轮询直到 `Status=Active`（可入库）或 `Failed`（处理失败）。**Failed 记录在方舟侧会残留占配额，脚本已自动调用 `DeleteAsset` 清理**，不残留、不占配额；清理失败会打印 asset_id，可手动 `delete-asset` 兜底
- **`run` 的账号内多组匹配**：账号下可存在多个属于**不同人**（本人+亲友）的素材组。`run` 会对**每个** Image/Video 素材逐组探测面部匹配，命中即入该组；未命中任何组的素材自动发起认证（每次只认证一人），第二段命令携带全部未命中素材；第二段上传后属其他人的素材入库失败，脚本自动接续下一轮认证。`upload` 是原子命令，必须显式传 `--group-id` 指定目标组
- **`--asset-type` 为 Audio**：不参与面部匹配探测。`run` 直接复用最新素材组上传，不做"匹配/新建"判断（音频不存在人脸比对）。**Image/Video 均受人脸限制**：视频同样会做人脸比对，与 Image 一样逐组探测匹配
- 📝 素材 **Active 入库成功后会自动追加记录**到 `references/upload_history.csv`（列：`group_id, asset_id, type, notes`），成功后 agent 可直接从该文件读取本次成功入库的素材信息


#### Step 5：使用素材生成视频

素材入库后，在视频生成请求的 `content` 的 `url` 字段中使用素材 URI `asset://<asset_id>` 指代素材；Prompt 中仍使用「图片 1」「视频 1」按素材在请求体中的顺序指代。

### 脚本一览

统一入口为 `scripts/face_asset.py`，子命令如下：

| 子命令 | 对应 Action | 说明 |
|--------|------------|------|
| `run` | 编排组合（第一段：ensure-face → 逐素材逐组探测匹配 → 必要时 CreateVisualValidateSession；第二段 `--byted-token`：GetVisualValidateResult + UpdateAssetGroup → CreateAsset + GetAsset → 接续下一轮认证） | **推荐两段式编排**：第一段对**每个** Image/Video 素材逐组探测面部匹配，命中即入该组（不同人素材各入各的组），未命中任何组的素材**自动**发起认证（**每次只认证一个人**），第二段命令携带**全部**未命中素材；仅当账号下无任何素材组时才触发认证，生成认证链接+二维码+BytedToken 后**立即结束脚本**；第二段检测到 `--byted-token` 自动跳过认证，轮询取 GroupId → 自动命名 → 上传**全部**素材，属其他人的素材入库失败后**自动发起下一轮认证**（接续循环，直至全部素材入库）。`--url` **必填**并可传多个, 空格分隔, 兼容本地路径 |
| `ensure-face` | ListAssetGroups | Step1 确认是否已有人脸认证素材组（内部 if 判断，已有则直接给出） |
| `auth-start` | CreateVisualValidateSession | Step2 前半：生成 H5 链接 + BytedToken + 二维码/md 直链（始终生成二维码、默认跳转小艺work对话） |
| `auth-result` | GetVisualValidateResult | Step2 后半（原子操作）：轮询取 GroupId|
| `upload` | CreateAsset + GetAsset | Step4 上传素材并轮询到 Active/Failed（`--url` 兼容本地路径，内部自动经文件存储上传取 URL） |
| `list-groups` | ListAssetGroups | 查询素材资产组列表 |
| `update-group` | UpdateAssetGroup | 更新素材组名称/描述 |
| `delete-asset` | DeleteAsset | 删除单个素材资产 |



### 强制规则与注意事项

- **人脸认证主体必须和参考图片/视频中的人物匹配**
- **上传的参考图片/视频中不允许出现多个人物的面部特征**: 如全家福等包含多人面部信息的参考图片/视频无法上传到素材组
- **BytedToken 有效期 3 分钟**：超时需重新 `auth-start` 生成新链接。
- **素材需 Active 才可用**：`CreateAsset` 为异步接口，必须轮询 `GetAsset` 直到 `Status=Active`（`upload` 子命令已自动轮询）。
- **AI 积分扣减**：成功上传 1 张图片消耗 0.2 个 AI 积分，由云侧在轮询发现素材为 Active 时自动扣积分，本地不实现扣积分。视频 / 音频类型是否扣积分以当前权益包规则为准。
- **删除不可恢复**：操作执行前需用户确认；真人素材组在授权有效期内或已接收状态下无法删除。
- **限流**：`CreateVisualValidateSession` / `GetVisualValidateResult` 为 3 QPS，`CreateAsset` 按权益包限流。
- **素材管理仅限本账户**：Assets API 仅可管理本账户内的素材组/素材，无法管理其他账户授权的素材。
- **素材校验规则**: 仅 Audio 不参与面部匹配探测，直接复用最新素材组（见 Step 4）。Image/Video 均受人脸限制，需逐组探测面部匹配。
- **本地素材记录**: 每个素材入库成功（Active）后会自动追加一条记录到 `references/upload_history.csv`（列：`group_id, asset_id, type, notes`）。即使 `run` 后台日志丢失，agent 也可用`tail`(linux沙箱)/`Get-Content`(PC端)命令读取成功入库的素材信息。