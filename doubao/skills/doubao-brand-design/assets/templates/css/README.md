# 当前场景 CSS 实现库

只检索当前场景候选，目录不扩大任务范围。先比较组合的信息层级、图文关系和视觉语言，再补局部原子；真实内容和用户锁定条件优先。

<a id="brief-combination-match"></a>
## 组合选择
未知候选使用 query-css-library.py search --kind combination；已知候选 describe，必要时 get ID --prose。按内容结构、作用范围和阅读尺寸选择，不能先固定自选布局再排除候选。无适用组合才自主实现。

<a id="brief-routing"></a>
## Brief 与实现
Brief 仅记录选中 ID、源版本、范围与内容映射。冻结后用 get ID --dependencies 读取真实 CSS 与依赖；需要 HTML 结构时 template 精读。展开到最终 HTML 并绑定真实消费者，不能把检索命中当成实现完成。参数仅进入 HTML。

<a id="svg-assets"></a>
## SVG
asset:svg/文件名.svg 使用包内真实资源，组装后运行 scripts/runtime/inline-svg-assets.py；需要修改几何才读原文。最终 HTML 不得保留未解析引用。

## 字体与固定画布
按字体资源契约解析字体；html、body 和作品根固定尺寸行内声明，其余可用普通样式表。自检使用 shot.py。
