# 电商连续场域与信息承托

以下是实现库，不是完成品。仅在 Brief 已选择连续场域、图文分层或玻璃承托时读取对应条目；不要求每页都用玻璃、边框或图片渐隐。所有数值以 **1080px 逻辑稿宽**为示例起点；正文示例 45px，缩至 360px 宽时等效约 15px、行高约 1.6。这是逻辑缩放示例，不是参考图实测值、固定比例或已验证手机字号。最终尺寸、断行、图像保护区与对比需用真实内容复核。本轮仅提供源码，未渲染。

<a id="combination.commerce-material-flow"></a>
## 连续材质场域＋流式文案＋按需信息承托

**视觉关系**：以一个共享父场域连续承载相邻内容单元；材料、摄影和前景商品分别有消费者，正文与标签保持真实流布局。开场先建立商品／材料记忆，后续用近景、规格或操作证据推进，不重复同一 Hero，也不把每件物料塞进玻璃卡。配色由商品与参考决定，默认中性浅底，`data-tone="dark"` 仅切换中性深底；没有巧克力、咖啡或黑金的品类默认。

**适用**：连续底图跨屏、同场景空场延展、材质细节与商品说明并存的详情页。只有独立图窗需要边界时框景，只有背景确需稳定阅读面时用表面原子。**不适用**：参考本来是独立分镜、真实图片没有可用净空而仍强求叠字、单张小图硬铺整条长页。

```json
{"dependencies":["layout.commerce-copy-safe","surface.commerce-frost-panel"]}
```

### 结构与消费边界

- `.ec-scene` 包住确实共享同一场景的相邻章节；内部只有一个 `.ec-scene__backdrop`，在父层坐标系铺一次底图，章节不各自设置 `background-position` 或重新 `cover`。`--ec-scene-image` 填实际获准素材，默认 `none`；底图默认 `cover` 保持比例，改组高或裁切时须重新核对主体位置、低细节区和清晰度。素材不足以覆盖该范围时缩小共享范围或补足同源素材，不能拉伸、平铺或靠渐变掩盖结构断口。
- 背景层只承担场域，前景商品由 `.ec-media` 消费真实图片；文案在 `.ec-copy`。同一商品已烘焙在背景中时不再叠第二个前景商品，移除无用图槽并使用 `data-layout="copy-only"`。不要把一个图同时当场景、贴图和证据复用来填满。
- `split`（图文分区）、`stack`（大图与说明顺序展开）和 `overlay`（真实净空中叠字）由同一 Brief 的参考关系、阅读任务和实际素材决定，不把 `split` 定为所有 Hero 默认。已锁定的一体构图先保留其完整关系，不能因库示例主动拆成普通图窗；图内已有获准文字也不重复叠字。选择原生叠字时使用 `data-layout="copy-only" data-copy-placement="overlay" data-copy-side="start"`（或 `end`），移除重复前景图槽，文案仍在网格流中。该标记只是采用声明，不证明图片净空已检测。仅当实际净空无法容纳本次获准文字、长文越界或与商品冲突时，先在原授权范围调整取景／素材；仍不能成立再按既有范围规则改为分区，不靠增加 z-index、黑幕或卡片覆盖商品来“修复”。
- `--ec-scene-mask` 默认 `none`。仅对**同场景且实际过渡区域为空场**的该背景层，显式加 `data-transition="verified-empty"` 后可填经当前两段试排确定的 mask；两者缺一均不启用。mask 只能作用于背景层，不作用于 `.ec-scene`、商品、文字、标签或接触面。不提供通用 fade 百分比；透视、空间、主体接触或材料尺度不接时返回素材，不用 mask 掩盖。独立图窗和明确换章无需渐隐。
- `.ec-frame` 可框景，`data-edge="double"` 可细双线，`data-edge="local"` 可局部边线；只有需要该关系的消费者才加类。普通正文开放排版，不给每个段落、标签、商品或参数套卡。

### 可复制结构（槽位尚未填充）

本例只示范首段图文分区、次段大证据图后接说明的节奏，不把两段排成等权图窗；真实任务可按 Brief 选 `split`、`stack` 或保留已锁定的 `overlay`。`stack` 按 DOM 顺序展开，本例先证据后解释，不用 CSS 调换阅读顺序。

`data-background-slot` 与 `data-asset-slot` 是待填的真实素材位置，不是已完成素材。示例不含假 URL、空 `src`、假品牌事实或假字体资源。定稿时在 `.ec-scene` 写入实际 `--ec-scene-image: url("工具返回或已核验的真实短链")`，前景空槽替换为加载成功的 `<img>` 并填写准确 `alt`；移除“待填”文字与不用的槽。保留占位内容只能称结构预览。

```html
<main class="ec-material-flow" data-tone="light" aria-label="电商详情结构示例">
  <div class="ec-scene" data-background-slot="approved-shared-scene">
    <div class="ec-scene__backdrop" aria-hidden="true"></div>
    <section class="ec-section ec-hero" data-layout="split" data-section-id="opening">
      <div class="ec-copy-safe">
        <div class="ec-copy">
          <p class="ec-kicker">待填：准确商品类别</p>
          <h1>待填：已获准的商品标题</h1>
          <p>待填：与当前商品画面对应的短介绍，不虚构功效。</p>
          <ul class="ec-labels" aria-label="商品要点">
            <li>待填：已核实信息</li><li>待填：已核实条件</li>
          </ul>
        </div>
        <figure class="ec-media">
          <div class="ec-media-slot" data-asset-slot="approved-product">待填：获准商品图</div>
          <figcaption>待填：需要时才提供准确图注</figcaption>
        </figure>
      </div>
    </section>
    <section class="ec-section" data-layout="stack" data-section-id="material-evidence">
      <div class="ec-copy-safe">
        <figure class="ec-media ec-frame" data-edge="local">
          <div class="ec-media-slot" data-asset-slot="approved-detail">待填：真实细节证据图</div>
          <figcaption>待填：与细节实际对应的说明</figcaption>
        </figure>
        <div class="ec-copy">
          <h2>待填：本段唯一结论</h2>
          <p>待填：材质或使用证据说明，长度决定本段自然高度。</p>
          <dl class="ec-facts">
            <div><dt>待填字段</dt><dd>待填已知值及单位，长内容自然换行</dd></div>
          </dl>
        </div>
      </div>
    </section>
  </div>
  <section class="ec-section" data-section-id="purchase-information">
    <div class="ec-frost-panel" data-glass="off" data-edge="double">
      <div class="ec-frost-panel__content ec-copy">
        <h2>待填：必要购买信息</h2>
        <p>待填：准确规格或条件。此处默认实心承托；确认背景与对比适合后才启用玻璃。</p>
      </div>
    </div>
  </section>
</main>
```

### 组合 CSS

按两项依赖读取后，把三个 CSS 块一起展开到最终 HTML。固定画布宽高与根元素声明仍按宿主契约完成；下列 `max-width` 是库结构，不代替正式画布尺寸。字体变量由字体解析流程绑定真实字体，未绑定时使用明示系统 fallback，不包含虚构 `@font-face`。Resolver 就绪后在作品根行内设置这两个真实 face 变量覆盖示例 fallback，不能仅保留字体名字便宣称加载成功。

```css
.ec-material-flow {
  --ec-font-display: "Songti SC", "Noto Serif CJK SC", serif;
  --ec-font-reading: -apple-system, "PingFang SC", "Microsoft YaHei", sans-serif;
  --ec-canvas-width: 1080px;
  --ec-page: #f3f4f4;
  --ec-ink: #182124;
  --ec-muted: #47565c;
  --ec-accent: #315d6b;
  --ec-edge: rgba(35, 59, 66, .28);
  --ec-panel-solid: #f8f9f8;
  --ec-panel-translucent: rgba(248, 250, 249, .78);
  --ec-panel-highlight: rgba(255, 255, 255, .75);
  --ec-type-body: 45px;
  --ec-type-label: 42px;
  --ec-type-title: 90px;
  --ec-type-section: 68px;
  --ec-section-pad: 72px;
  --ec-flow-gap: 56px;
  --ec-scene-image: none;
  --ec-scene-position: center center;
  --ec-scene-size: cover;
  --ec-scene-mask: none;
  box-sizing: border-box;
  position: relative;
  isolation: isolate;
  width: 100%;
  max-width: var(--ec-canvas-width);
  margin-inline: auto;
  background: var(--ec-page);
  color: var(--ec-ink);
  font: var(--ec-type-body)/1.6 var(--ec-font-reading);
}
.ec-material-flow *, .ec-material-flow *::before, .ec-material-flow *::after {
  box-sizing: border-box;
}
.ec-material-flow[data-tone="dark"] {
  --ec-page: #172126;
  --ec-ink: #f4f6f6;
  --ec-muted: #c6d0d3;
  --ec-accent: #a9d4df;
  --ec-edge: rgba(218, 238, 242, .35);
  --ec-panel-solid: #22323a;
  --ec-panel-translucent: rgba(26, 42, 49, .84);
  --ec-panel-highlight: rgba(233, 250, 255, .22);
}
.ec-scene { position: relative; isolation: isolate; min-width: 0; }
.ec-scene__backdrop {
  position: absolute;
  inset: 0;
  z-index: 0;
  pointer-events: none;
  background-color: var(--ec-page);
  background-image: var(--ec-scene-image, none);
  background-size: var(--ec-scene-size, cover);
  background-position: var(--ec-scene-position, center center);
  background-repeat: no-repeat;
  -webkit-mask-image: none;
  mask-image: none;
}
.ec-scene[data-transition="verified-empty"] > .ec-scene__backdrop {
  -webkit-mask-image: var(--ec-scene-mask, none);
  mask-image: var(--ec-scene-mask, none);
  -webkit-mask-repeat: no-repeat;
  mask-repeat: no-repeat;
  -webkit-mask-size: 100% 100%;
  mask-size: 100% 100%;
}
.ec-section {
  position: relative;
  min-width: 0;
  padding: var(--ec-section-pad, 72px);
}
.ec-scene > .ec-section { z-index: 1; }
.ec-hero[data-copy-placement="overlay"] .ec-copy-safe {
  grid-template-columns: minmax(0, 1fr) minmax(0, 1fr);
}
.ec-hero[data-copy-placement="overlay"] .ec-copy {
  grid-column: 1;
  max-width: 100%;
}
.ec-hero[data-copy-placement="overlay"][data-copy-side="end"] .ec-copy {
  grid-column: 2;
}
.ec-frame {
  position: relative;
  padding: var(--ec-frame-pad, 24px);
  border: 2px solid var(--ec-edge, rgba(35, 59, 66, .28));
}
.ec-frame[data-edge="double"] {
  outline: 1px solid var(--ec-edge, rgba(35, 59, 66, .28));
  outline-offset: -10px;
}
.ec-frame[data-edge="local"] { border: 0; }
.ec-frame[data-edge="local"]::after {
  content: "";
  position: absolute;
  inset: 0 auto auto 0;
  width: var(--ec-edge-length, 72px);
  height: var(--ec-edge-length, 72px);
  border-block-start: 2px solid var(--ec-edge, rgba(35, 59, 66, .28));
  border-inline-start: 2px solid var(--ec-edge, rgba(35, 59, 66, .28));
  pointer-events: none;
}
.ec-media-slot {
  display: grid;
  place-items: center;
  min-width: 0;
  min-height: 240px;
  padding: 32px;
  border: 1px dashed currentColor;
  color: var(--ec-muted);
  overflow-wrap: anywhere;
}
```

### 变量与最终检查

`--ec-scene-image/position/size` 只在共享组绑定一次；`--ec-scene-mask` 只承载当前已认证空场边界的结果。组高改变会改变 `cover` 的真实裁切，不能把首轮参数当永远有效。大段规格采用开放区域或实心承托，不用透明度换取“通透”。真实字体、标题长短、图注末行及标签换行都会影响高度：保持自然流并重新核对相邻单元。1080 逻辑稿并不意味着所有观看尺寸都可读，最终缩放后的有效字号和图内小字仍需检查。

<a id="layout.commerce-copy-safe"></a>
## 图文分区与安全流式正文

**职责**：正文、标签、规格和图注在正常流中扩张；网格列允许真实收缩，不把短标题间距或图片高度当长文容器。`data-layout="split"` 显式选择并列图文，`data-layout="stack"` 用全列媒体与说明前后展开，只有一个内容单元时用 `data-layout="copy-only"`；不留被删掉的空图格。不指定布局时仅保留安全单列，不推断 Hero 视觉方向。此原子可独立使用，无额外依赖。

```css
.ec-copy-safe, .ec-copy-safe * { box-sizing: border-box; }
.ec-copy-safe {
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  align-items: center;
  gap: var(--ec-flow-gap, 56px);
  min-width: 0;
}
[data-layout="split"] > .ec-copy-safe {
  grid-template-columns: var(--ec-split-tracks, minmax(0, 1fr) minmax(0, 1fr));
}
[data-layout="stack"] > .ec-copy-safe {
  grid-template-columns: minmax(0, 1fr);
  align-items: start;
  row-gap: var(--ec-stack-gap, 36px);
}
[data-layout="copy-only"] > .ec-copy-safe { grid-template-columns: minmax(0, 1fr); }
.ec-copy-safe > *, .ec-copy, .ec-media, .ec-facts, .ec-facts > div {
  min-width: 0;
  max-width: 100%;
}
.ec-copy { color: var(--ec-ink, #182124); }
.ec-copy > * { margin-block: 0; }
.ec-copy > * + * { margin-block-start: var(--ec-copy-gap, 24px); }
.ec-copy h1, .ec-copy h2, .ec-copy h3 {
  font-family: var(--ec-font-display, "Songti SC", "Noto Serif CJK SC", serif);
  font-weight: var(--ec-title-weight, 600);
  line-height: 1.18;
  overflow-wrap: anywhere;
  word-break: normal;
  white-space: normal;
}
.ec-copy h1 { font-size: var(--ec-type-title, 90px); }
.ec-copy h2 { font-size: var(--ec-type-section, 68px); }
.ec-copy h3 { font-size: var(--ec-type-subhead, 52px); }
.ec-copy p, .ec-copy li, .ec-copy dt, .ec-copy dd, .ec-media figcaption {
  font-family: var(--ec-font-reading, -apple-system, "PingFang SC", "Microsoft YaHei", sans-serif);
  font-size: var(--ec-type-body, 45px);
  line-height: 1.6;
  white-space: normal;
  overflow-wrap: anywhere;
  word-break: normal;
}
.ec-copy .ec-kicker {
  font-size: var(--ec-type-label, 42px);
  color: var(--ec-muted, #47565c);
  letter-spacing: .04em;
}
.ec-labels {
  display: flex;
  flex-wrap: wrap;
  align-items: flex-start;
  gap: 16px 24px;
  padding: 0;
  list-style: none;
}
.ec-labels > li {
  flex: 0 1 auto;
  min-width: 0;
  max-width: 100%;
  font-size: var(--ec-type-label, 42px);
  padding-inline-start: 14px;
  border-inline-start: 2px solid var(--ec-edge, rgba(35, 59, 66, .28));
}
.ec-facts { display: grid; gap: 20px; }
.ec-facts > div {
  display: grid;
  grid-template-columns: minmax(0, 1fr) minmax(0, 2fr);
  align-items: start;
  gap: 16px 24px;
}
.ec-facts dt, .ec-facts dd { margin: 0; min-width: 0; }
.ec-facts dt { color: var(--ec-muted, #47565c); }
.ec-media { margin: 0; }
.ec-media img { display: block; width: 100%; max-width: 100%; height: auto; }
.ec-media figcaption { margin-block-start: 20px; color: var(--ec-muted, #47565c); }
```

**采用说明**：图片使用其真实比例，不用固定高裁掉商品。长规格、窄列或多语种需要更大横向容量时，保留图片时把该组改为 `stack`，只有文案时用 `copy-only`，或将事实列改为单列；不要用 `nowrap`、负 margin、缩放文字或固定行高挤入。并列模式的 `--ec-split-tracks` 可按真实主辅关系调整，但每列仍用 `minmax(0, …)`，不把等宽当通用规范。示例没有 viewport 断点：固定逻辑画布与响应式重排是不同交付方式；需要响应式时按实际消费者宽度增补布局，不以浏览器 viewport 猜测画布宽度。

<a id="surface.commerce-frost-panel"></a>
## 可读实心 fallback 与真正透底的磨砂承托

**职责**：仅给需要稳定阅读面的区域使用。默认实心不透明背景；明确 `data-glass="on"` 且浏览器支持时，独立背景伪元素才使用半透明表面和 backdrop blur。内容层不设置 `opacity`、`filter` 或 `backdrop-filter`，不把白色半透明块称作已经有真实玻璃折射。此原子独立可用，无额外依赖。

结构沿 `<div class="ec-frost-panel" data-glass="off" data-edge="double"><div class="ec-frost-panel__content">真实内容</div></div>`。`data-edge` 可选 `none`、`line`（默认细边线）、`double`、`local`。边线是可选关系，不要求每个信息组都用表面。背景本来是纯色时 blur 没有可观察对象，保持实心即可；开启后对比不足同样回退实心，不降低文字透明度。

```css
.ec-frost-panel {
  box-sizing: border-box;
  position: relative;
  isolation: isolate;
  min-width: 0;
  padding: var(--ec-panel-pad, 44px);
  border-radius: var(--ec-panel-radius, 28px);
  color: var(--ec-ink, #182124);
}
.ec-frost-panel::before, .ec-frost-panel::after {
  box-sizing: border-box;
  content: "";
  position: absolute;
  inset: 0;
  border-radius: inherit;
  pointer-events: none;
}
.ec-frost-panel::before {
  z-index: 0;
  background: var(--ec-panel-solid, #f8f9f8);
}
.ec-frost-panel::after {
  z-index: 2;
  border: 2px solid var(--ec-edge, rgba(35, 59, 66, .28));
  box-shadow: inset 0 2px 0 var(--ec-panel-highlight, rgba(255, 255, 255, .75));
}
.ec-frost-panel__content { position: relative; z-index: 1; min-width: 0; }
.ec-frost-panel[data-edge="none"]::after { border: 0; box-shadow: none; }
.ec-frost-panel[data-edge="double"]::after {
  outline: 1px solid var(--ec-edge, rgba(35, 59, 66, .28));
  outline-offset: -10px;
}
.ec-frost-panel[data-edge="local"]::after {
  inset: 14px auto auto 14px;
  width: var(--ec-edge-length, 72px);
  height: var(--ec-edge-length, 72px);
  border: 0;
  border-block-start: 2px solid var(--ec-edge, rgba(35, 59, 66, .28));
  border-inline-start: 2px solid var(--ec-edge, rgba(35, 59, 66, .28));
  border-radius: 0;
  box-shadow: none;
}
@supports ((backdrop-filter: blur(1px)) or (-webkit-backdrop-filter: blur(1px))) {
  .ec-frost-panel[data-glass="on"]::before {
    background: var(--ec-panel-translucent, rgba(248, 250, 249, .78));
    -webkit-backdrop-filter: blur(var(--ec-panel-blur, 18px));
    backdrop-filter: blur(var(--ec-panel-blur, 18px));
  }
}
```

`--ec-panel-solid` 必须能独立提供对比；`--ec-panel-translucent` 的 alpha、模糊量和文字颜色按真实背景检查，示例不承诺统一对比值。不要在祖先层设 `opacity/filter/mix-blend-mode`，以免连带改变内容与透底行为；导出器不支持 backdrop 时应真实显示实心 fallback。大面积 blur 可能增加渲染成本，仅给必要承托区域启用，不加全页模糊。
