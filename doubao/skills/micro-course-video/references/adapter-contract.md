# 适配器契约

## 输入

适配器读取统一 `course-contract.json`，并只读取自己的 `adapter_data.<style_id>`。输入目录应记录来源、授权状态和文件哈希；未知来源压缩包或外链不能直接执行。

## 输出

```json
{
  "style_id": "",
  "status": "passed|degraded|blocked|failed",
  "artifacts": [{"kind":"script|image|audio|video|qa", "path":"", "sha256":""}],
  "render": {"width":1920,"height":1080,"fps":30,"duration_sec":0},
  "checks": [{"name":"decode|frames|audio|visual_sampling|license", "status":"passed|failed|unverified", "evidence":""}],
  "known_gaps": []
}
```

## 路径边界

- 手绘：复制模板，旁白先行，CUE 驱动 `strokePath/writeText`，抽帧后再合成。
- 历史漫画：先史料与 PREPRODUCTION_PACKAGE，自锁文本，再人物/逐镜图、声音、Remotion 和成片门禁。
- 三维：G0 参考图 → G1 尺寸台账 → G2 模块表 → G3 三级建模 → G4 逐段抽帧 → G5 合成。
- 教学动画：先许可判断，再 `course.config`/场景组件、逐帧渲染、合规与分发检查。

图片旁白分支为指令型，使用平台图片/语音工具和本地合成能力，保留逐镜数据与 QA 记录；无需假设存在专用 wrapper。各模块均为本包内部资源。

课程契约包含 topic、audience、learning_objectives、duration_sec、aspect、style_id、script.scenes、sources、assets。风格专有参数放 adapter_data.<style_id>。
