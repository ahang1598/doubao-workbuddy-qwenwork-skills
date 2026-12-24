# 模板实际渲染结果（验收留痕）

以下三张图是 `templates/` 默认配置直接渲染的真实输出，不是示意图：

| 文件 | 对应 | 验证要点 |
|---|---|---|
| `preview/template-explainer-frame60.png` | 第 60 帧（explainer2d，title-body） | 中文无方块、标题/副标题/条目层级清楚、金色强调线 |
| `preview/template-science3d-frame150.png` | 第 150 帧（science3d） | 3D 核簇居中、轨道环细且半径可控、电子贴合轨道、标签不压主体 |
| `preview/template-geometry-frame450.png` | 第 450 帧（geometry2d） | 网格淡入、三角形与顶点标注、虚线辅助线、步骤字幕 |

验证方式：
```bash
npx tsc --noEmit                    # 类型检查通过（strict）
npx remotion still Course out/f150.png --frame=150
```

替换 `src/course.config.ts` 中的文案与时长后，画面内容会随配置变化，但版式骨架与安全区约定保持一致。
