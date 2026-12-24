# 工程约定

用户明确的技术方案、交付形式和修改范围优先；遵守宿主权限，缺依赖不擅自安装。

### 运行依赖与降级

三个脚本需要 Python 3.10+。Linux／macOS 用 `python3`，Windows 用 `py -3`；路径含空格要加引号。Bash 和 PowerShell 7 可用 `&&` 串联；旧版 PowerShell 分两条执行，打包返回 0 后再检查。Windows 已做兼容，但未逐台实测。

| 能力 | 依赖 | 缺少时 |
| --- | --- | --- |
| 静态检查／源文件还原 | Python 标准库，Node 可选 | 没有 Node 就不查 JS 语法，只查本地引用 |
| 浏览器检查／截图 | Playwright＋能启动的 Chromium/Chrome/Edge | 只做静态检查，退出 3（没验证完）；可用宿主浏览器补验 |
| 总览拼图／图片校验与缩放 | Pillow | 保留单张截图、候选列表和缩略图；不下载大图 |
| 资源下载 | curl／curl.exe | 只用本地文件和缓存；跳过找图，打包缺资源时报错 |
| ES 模块合并 | esbuild 0.24.2（单文件，不需要 Node/npm） | 退出 3，不生成替代品；没有模块的页面照常打包 |

首次使用跑 `bundle.py --doctor`、`check.py --doctor`（找图再加 `images.py --doctor`）。它们只报告本机能力，不联网、不安装，几秒内结束。结果里的 `full/basic/static-only` 只说明能做哪一级检查，不代表页面已通过；换了环境再跑一次。

完整依赖见 [requirements.txt](../requirements.txt)。获准安装时，用同一个 Python 执行 `python3 -m pip install -r "{本 Skill 目录}/requirements.txt"`，再执行 `python3 -m playwright install chromium`；受控环境建议先建虚拟环境。可用单位认可的 pip 镜像或设置 `PLAYWRIGHT_DOWNLOAD_HOST`，但不改全局配置、不关证书校验。已有浏览器就不用下载。

脚本默认不装任何东西。获准后：`bundle.py src --install-esbuild` 下载 esbuild，`check.py index.html --install-browser` 下载浏览器；`check.py index.html --static` 只跑静态检查。完整检查的退出码：1 有必须修的问题，2 输入错误，3 没验证完；只过了静态检查不算通过。快速模式返回 0 只代表诊断已生成（或不适用），仍要看问题列表；无法运行返回 3。

触控拖拽用 Pointer Events：调用 `setPointerCapture`，在 `pointerup`、`pointercancel`、`lostpointercapture` 时清理状态；舞台缩放后要把屏幕坐标换算回设计坐标。`touch-action: none` 只加在需要接管手势的画布或拖拽区，不加在整页，以免正文无法滚动；同时提供按钮或原生控件代替拖拽。

## 1. 目录

```text
src/index.html            开发入口：结构骨架、CDN、挂载点、页脚
src/css/style.css         Tailwind 之外的补充：关键帧、入场类、伪元素、复杂背景、滚动条、打印
src/js/data.js            全部内容数据：章节、卡片、题库、图片路径与图注
src/js/sections/*.js      各内容区的渲染与交互，每个文件 export 初始化函数；相近的小区合并在同一文件
src/js/main.js            import 各模块、按区初始化、全局导航与滚动行为
src/assets/img/           本地图片
index.html                交付文件：由 scripts/bundle.py 从 src/ 打包生成，双击即可离线打开
```

图形或模拟较多时再拆 `src/js/sim/*.js`、`src/js/charts.js`；整页 JS 一般 3–5 个文件（如 `data.js`、1–3 个内容区模块、`main.js`）。开发与修改只动 `src/`，改完重新打包；不直接编辑、读取或搜索根目录的 `index.html`。

## 2. index.html 头部

```html
<script src="https://cdn.tailwindcss.com/3.4.16"></script>
<script>
  // 本课三种主题色（六位 hex），按课题内容选定；scale() 生成 50–950 色阶
  const THEME = { primary: '{主色}', secondary: '{辅色}', accent: '{强调色}' };
  const mix = (hex, to, t) => '#' + [1, 3, 5].map((i) => {
    const a = parseInt(hex.slice(i, i + 2), 16);
    const b = parseInt(to.slice(i, i + 2), 16);
    return Math.round(a + (b - a) * t).toString(16).padStart(2, '0');
  }).join('');
  const scale = (hex) => ({
    DEFAULT: hex,
    50: mix(hex, '#ffffff', 0.92), 100: mix(hex, '#ffffff', 0.84), 200: mix(hex, '#ffffff', 0.68),
    300: mix(hex, '#ffffff', 0.48), 400: mix(hex, '#ffffff', 0.24), 500: hex,
    600: mix(hex, '#000000', 0.14), 700: mix(hex, '#000000', 0.28), 800: mix(hex, '#000000', 0.42),
    900: mix(hex, '#000000', 0.56), 950: mix(hex, '#000000', 0.7),
  });
  for (const [name, hex] of Object.entries(THEME)) document.documentElement.style.setProperty(`--${name}`, hex);
  tailwind.config = {
    theme: {
      extend: {
        colors: { primary: scale(THEME.primary), secondary: scale(THEME.secondary), accent: scale(THEME.accent) },
        fontFamily: {
          sans: ['-apple-system', 'BlinkMacSystemFont', '"Segoe UI"', '"PingFang SC"', '"Hiragino Sans GB"', '"Microsoft YaHei"', 'sans-serif'],
          serif: ['"Noto Serif SC"', '"Songti SC"', 'STSong', 'serif'],
        },
      },
    },
    safelist: ['text-emerald-600', 'text-rose-600', 'text-amber-600', 'text-sky-600', 'text-slate-500'],
  };
</script>
<link rel="stylesheet" href="css/style.css">
<script type="module" src="js/main.js"></script>
```

把 `{主色}`、`{辅色}`、`{强调色}` 换成本课颜色的六位 hex。之后 `text-primary-600`、`bg-primary-50`、`from-primary-400 to-secondary-500`、`bg-primary-600/30`、`shadow-primary-500/30`、`text-primary` 都可直接使用；换课题只改这三个值。`style.css` 用 `var(--primary)`、`var(--secondary)`、`var(--accent)` 取同一组颜色；Canvas、SVG 与 ECharts 在 JS 中读取 `tailwind.config.theme.extend.colors.primary[500]` 等色阶值，全页颜色同出一源。

外部库优先用本约定的地址；其他库用写明版本号的 jsDelivr 地址（如 `npm/包名@1.2.3/…`）。不引入网络字体（如 Google Fonts）。

状态样式用完整类名映射，例如 `const tone = { ok: 'border-emerald-500 bg-emerald-50', bad: 'border-rose-500 bg-rose-50' }`；连续变化的数值（角度、比例、颜色插值）写进 CSS Variables 或 `style.setProperty`。

## 3. 模块与交互骨架

```js
// js/main.js
import { sections } from './data.js';
import { initNav } from './sections/nav.js';
import { initConcepts } from './sections/concepts.js';
import { initQuiz } from './sections/quiz.js';

document.documentElement.classList.add('js-ready');

const steps = [
  ['导航', () => initNav()],
  ['概念卡片', () => initConcepts(document.querySelector('#concepts'), sections.concepts)],
  ['随堂测验', () => initQuiz(document.querySelector('#quiz'), sections.quiz)],
];
for (const [name, run] of steps) {
  try { run(); } catch (error) { console.error(`[${name}] 初始化失败`, error); }
}
```

```js
// 通用工具：转义与事件委托
export const esc = (value) => String(value ?? '').replace(/[&<>"']/g,
  (ch) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[ch]));

export function delegate(root, selector, type, handler) {
  root.addEventListener(type, (event) => {
    const target = event.target.closest(selector);
    if (target && root.contains(target)) handler(target, event);
  });
}
```

**科学示意图**：先写出物理关系的计算函数，示意图与互动实验都调用它，不在两处各写一遍几何。角弧以顶点为圆心、从法线量起；SVG 的 y 轴朝下，向上为负。以折射为例：

```js
// js/optics.js：入射点 (x, y)，界面水平，角度从法线量起（度）
export function refraction({ x, y, n1, n2, angle, len = 150 }) {
  const rad = (deg) => (deg * Math.PI) / 180;
  const i = rad(angle);
  const s = (n1 / n2) * Math.sin(i);
  const total = s > 1;
  const r = total ? null : Math.asin(s);
  return {
    incident: [[x - len * Math.sin(i), y - len * Math.cos(i)], [x, y]],
    reflected: [[x, y], [x + len * Math.sin(i), y - len * Math.cos(i)]],
    refracted: total ? null : [[x, y], [x + len * Math.sin(r), y + len * Math.cos(r)]],
    normal: [[x, y - len], [x, y + len]],
    r: total ? null : (r * 180) / Math.PI,
    total,
  };
}

// 以 (cx, cy) 为圆心、从竖直法线量起的角弧；up 为 true 时画在界面上方
export function angleArc(cx, cy, radius, deg, side = 1, up = true) {
  const a = (deg * Math.PI) / 180;
  const sy = up ? -1 : 1;
  const x = cx + side * radius * Math.sin(a);
  const y = cy + sy * radius * Math.cos(a);
  const sweep = (side > 0) === up ? 1 : 0;
  return `M ${cx} ${cy + sy * radius} A ${radius} ${radius} 0 0 ${sweep} ${x} ${y}`;
}
```

入射角弧用 `angleArc(x, y, 40, angle, -1, true)`（法线左上方），折射角弧用 `angleArc(x, y, 40, r, 1, false)`（法线右下方）；虚像由观察者所在介质中的那段光线反向延长求得。

入场动画只在 `js-ready` 存在时隐藏内容，脚本失败时页面依然可读：

```css
.js-ready .reveal { opacity: 0; transform: translateY(24px); transition: opacity .7s ease, transform .7s ease; }
.js-ready .reveal.is-visible { opacity: 1; transform: none; }
@media (prefers-reduced-motion: reduce) {
  .js-ready .reveal { opacity: 1; transform: none; transition: none; }
}
```

渲染完动态内容后再用 IntersectionObserver 观察 `.reveal`，进入视口加 `is-visible` 并取消观察。`localStorage` 读写放进 `try/catch`，失败时退回内存状态。

## 4. 外部库按需加载

`main.js` 只静态导入本地模块；图表、三维等库在用到它的模块里动态 `import()`，失败时在该区域显示中文提示，其他区域照常运行。用到 ECharts 或 Three.js 时，在所有模块脚本之前放一个 import map，只列用到的库：

```html
<script type="importmap">
  { "imports": {
      "echarts": "https://cdn.jsdelivr.net/npm/echarts@5.5.1/dist/echarts.esm.min.js",
      "three": "https://cdn.jsdelivr.net/npm/three@0.169.0/build/three.module.min.js",
      "three/addons/": "https://cdn.jsdelivr.net/npm/three@0.169.0/examples/jsm/" } }
</script>
```

**ECharts**：

```js
export async function mountChart(el, buildOption) {
  try {
    const echarts = await import('echarts');
    const chart = echarts.init(el);
    chart.setOption(buildOption());
    window.addEventListener('resize', () => chart.resize());
    return chart;
  } catch (error) {
    el.innerHTML = '<p class="p-6 text-sm text-slate-400">图表加载失败。</p>';
    console.error('[图表] 加载失败', error);
  }
}
```

图表容器给明确高度（如 `h-80`），配色取本页 token，坐标轴写单位。

**KaTeX**：在 `main.js` 之前放置，内容插入 DOM 后再渲染。JS 里的公式字符串一律用 `String.raw`（如 ``String.raw`$x = v_0 t \quad y = \frac{1}{2}gt^2$` ``），普通字符串和模板字符串会吞掉 `\quad`、`\frac` 的反斜杠；度数写 `30^{\circ}`，上标前要有底数。

```html
<link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/katex@0.16.11/dist/katex.min.css">
<script defer src="https://cdn.jsdelivr.net/npm/katex@0.16.11/dist/katex.min.js"></script>
<script defer src="https://cdn.jsdelivr.net/npm/katex@0.16.11/dist/contrib/auto-render.min.js"></script>
```

```js
export function renderMath(root) {
  window.renderMathInElement?.(root, {
    delimiters: [{ left: '$$', right: '$$', display: true }, { left: '$', right: '$', display: false }],
    throwOnError: false,
  });
}
```

**Mermaid**：`const { default: mermaid } = await import('https://cdn.jsdelivr.net/npm/mermaid@11/dist/mermaid.esm.min.mjs')`，`mermaid.initialize({ startOnLoad: false })` 后 `await mermaid.run({ nodes: root.querySelectorAll('.mermaid') })`；节点文字用纯文本，换行用图语法自带写法。Mermaid 打包后约 3.4MB，简单的流程、时间线用 HTML／SVG 自绘，复杂图再用它。

**Three.js**：经上面的 import map 按名称导入：

```js
const THREE = await import('three');
const { OrbitControls } = await import('three/addons/controls/OrbitControls.js');
```

Canvas 与 WebGL 动画用 `requestAnimationFrame`，监听 `visibilitychange` 与 `prefers-reduced-motion` 暂停循环，窗口尺寸变化时按 `devicePixelRatio` 重设画布。

**翻页幻灯片与分章切换**：仍是一个 `index.html`，每页或每章是一个 `<section data-view>`，由下面的切换器显示其中一个，hash 记住位置：

```js
export function initPager(views, { onChange } = {}) {
  const clamp = (i) => Math.max(0, Math.min(views.length - 1, i));
  const fromHash = () => Number(location.hash.replace('#/', '')) || 0;
  let index = clamp(fromHash());
  const show = (i) => {
    index = clamp(i);
    views.forEach((view, k) => { view.hidden = k !== index; });
    try { history.replaceState(null, '', `#/${index}`); } catch {} // 预览面板的沙箱框架里会抛错
    onChange?.(index, views.length);
  };
  document.addEventListener('keydown', (event) => {
    if (event.target instanceof Element && event.target.closest('input, textarea, select, [contenteditable]')) return;
    if (['ArrowRight', 'PageDown', ' '].includes(event.key)) { event.preventDefault(); show(index + 1); }
    if (['ArrowLeft', 'PageUp'].includes(event.key)) { event.preventDefault(); show(index - 1); }
  });
  window.addEventListener('hashchange', () => show(fromHash()));
  show(index);
  return { next: () => show(index + 1), prev: () => show(index - 1), go: show };
}
```

`onChange` 里更新页码、进度条、目录高亮并把焦点移到新视图的标题。显隐只靠 `hidden` 属性：`data-view` 元素本身不加 `flex`、`grid` 等 display 类（它们会盖过 `hidden`，多页同时显示），版式写在里面一层容器上；不另写 `.active { display: … }`。幻灯片的每页按 1280×720 设计，外层舞台按视口等比缩放：

```js
export function fitStage(stage, width = 1280, height = 720) {
  const fit = () => {
    const scale = Math.min(innerWidth / width, innerHeight / height);
    stage.style.transform = `translate(-50%, -50%) scale(${scale})`;
  };
  window.addEventListener('resize', fit);
  fit();
}
```

舞台样式：`fixed left-1/2 top-1/2 w-[1280px] h-[720px] origin-center`，页面背景铺满视口。

## 5. 交付：打包成离线单文件

唯一的交付物是项目根目录的 `index.html`：由 `src/` 打包生成，Tailwind、样式表与字体、图表与三维库、图片全部内嵌，双击即可离线打开，打开与滚动速度和联网版相同。

```bash
python3 {本 Skill 目录}/scripts/bundle.py src     # 生成项目根目录的 index.html
```

- 自动内嵌：`<link>` 样式表及其中的字体（只保留 woff2）、普通 `<script src>`、import map 与代码中 `import('https://…')` 的库及其依赖（与本地模块一起由 esbuild 合并成一段页面内的模块脚本，不生成 `data:` 脚本：WorkBuddy 预览面板把课件放进沙箱内嵌框架，安全策略禁止 `data:` 脚本）、`src/assets/` 下以完整路径字符串引用的文件（如数据里的 `img: 'assets/img/a.jpg'`、CSS 的 `url(../assets/img/bg.jpg)`）。图片路径不要拼接（如 `'assets/img/' + name`），否则无法内嵌。
- 库和 esbuild 缓存在 `~/.cache/edu-html/`。esbuild 依次找 `EDU_HTML_ESBUILD`、缓存和 PATH；找不到且页面需要合并模块时退出 3，不覆盖旧文件。获准后加 `--install-esbuild` 下载固定版 0.24.2（先试国内镜像）。不再退回会被预览面板拦截的 `data:` 模块。引用缺失或仍需联网退出 1；源码语法错误或导入名不存在时报出位置。
- 下载总共最多 60 秒，单个请求最多 8 秒，同一地址失败后本次不再试。固定版本的 jsDelivr npm 文件先从 npmmirror 下载同一版本，失败再用原地址，不换版本。Tailwind 3.4.16 已随包放在 `assets/`，打包直接读本地文件，无外网也能打包；不要读或改这个约 440KB 的单行文件。其他库取不到时按“受限环境”改写为原生 CSS。
- 有资源缺失或合并失败时不写输出文件。成功时先写临时文件再整体替换，保存失败也保留旧文件；只有成功才打印“已打包”。
- 摘要分别统计本地 ES 模块、样式与普通脚本、图片等文件。页面没用模块时“本地模块 0 个”是正常的；用了模块却显示 0，就检查 `src/index.html` 的入口和相对路径。
- 页面末尾附一段检测：互动脚本 8 秒内没有运行时，底部显示中文提示条，请教师改用浏览器打开或截图反馈。
- 文件一般 3–6MB。图片：首屏背景 1920px，主视觉与配图 1280px，JPEG。
- 修改时改 `src/` 后重新运行 `bundle.py` 与检查脚本；不直接编辑、读取或搜索根目录的 `index.html`（单行数 MB，读入会拖慢之后每一轮，下次打包也会覆盖改动）。
- 打包时源文件（`assets/` 除外）压缩存入页面末尾，约几十 KB，图片从页面中取回。只有 `index.html` 而没有 `src/`（如教师下载后在新会话中要求修改）时先还原，再照常修改与打包：

```bash
python3 {本 Skill 目录}/scripts/bundle.py --unpack index.html   # 还原出同级的 src/
```

`src/` 已存在且不为空时不覆盖。打包后 `index.html` 被直接改过时，脚本提示“还原的是打包时的源文件”，需把那些改动在 `src/` 中重做；V35 之前打包的文件没有存档，无法还原。

## 6. 图片检索

**检索全部概念**（一条命令；每个概念一个参数：`概念|关键词1,关键词2|来源`，来源可省略）：

```text
python3 "{本 Skill 目录}/scripts/images.py" search auto "晶体|sodium chloride crystal,氯化钠晶体" "唐三彩马|Tang sancai horse,唐三彩马|cma" "剑门关|剑门关,Jianmen Pass"
```

Windows 用 `py -3` 代替 `python3`。`auto` 表示用系统临时目录；自己指定目录则需可写。脚本输出 UTF-8，宿主读取时也按 UTF-8。

- 默认先查 Commons、维基百科，不够再用必应 `bing`、搜狗 `sogou` 补。国外来源只用检索开始后的 10 秒，连不上或超时就转国内；必应、搜狗总是排在最后兜底，无外网也能出图。关键词中英文都写：国外来源按所写顺序检索，必应、搜狗中文词优先。每张候选记录标题、原图、缩略图和来源页 `page`。不逐张询问授权，也不把搜索结果标成 CC0 或免费授权。模糊或不相关的图不选。水印可放宽：角落的小水印可用，展示时放进 `overflow-hidden` 容器，放大约 110–120%，把 `object-position` 和 `transform-origin` 设在水印的对角（水印在右下就设左上），让水印落到画面外；全幅背景也可让遮罩压住水印那一角，再看检查截图确认看不到。居中、满幅斜铺或特别大的水印不用。商业图库（alamy、摄图网等，多为满幅水印）的结果自动排在最后。
- 两家都是解析搜索结果网页，不是官方接口，页面改版可能失效。遇到 403/429，或连续两次解析不到结果，本次就停用这一家、换另一家；不执行网页脚本，不绕验证码。
- 可指定 `cma`、`met`（文物与艺术品）、`nasa`（天文、地球），也可只指定 `bing`、`sogou`；备用顺序为 commons↔wiki、cma↔met→commons、nasa→commons，最后都接必应、搜狗。
- 快速熔断：同一域名连续 2 次连不上就跳过，同一域名同时最多 2 个请求。首次连接某域名最多 8 秒（走代理时首连较慢），连上过后降到 4 秒；因总时间用完而中断的不算连不上。单次请求最多 8 秒；检索总共 30 秒（其中留 10 秒下载缩略图），下载大图单张 15 秒、整批 45 秒。403/410 不重试；429 按 Retry-After 暂停该域名，先用其他来源。搜不到或返回格式错误不算断网；每条命令重新计数。
- `images.py probe` 可选，用来看各接口是否响应；返回 200 不代表能搜到、能下载。国内无代理能否用，要在目标环境实测。
- 每次运行新建一个目录（`auto` 用系统临时目录），终端第一行打印“检索目录”，下载时要用它。目录下生成 `overview.jpg`：每行一个概念（A、B、C……），格子标有编号、原图尺寸和来源。只有个别概念没结果且网站正常时换词重搜；网站不通、被限或超时就不再重试。缺 Pillow 时只有 `candidates.json` 和单张缩略图，没有总览图。
- 检索并发 3，缩略图并发 6。必应／搜狗的图片地址原样保存，去重时保留 URL 参数，否则不同的必应缩略图会被当成同一张。下载后的图宽度至少 800px、长宽比不超过 3:1；搜狗缩略图在腾讯 CDN、通常就是原尺寸，够大时下载先用它，再试第三方原图；原图下不了可用足够清晰的缩略图，太小就换编号。数据模块用 `sourcePage` 记录来源页。

**下载选中的图**：

```bash
python3 {本 Skill 目录}/scripts/images.py fetch {检索目录} src/assets/img A3=jianmen@1920 B2=sancai C1=salt
```

`编号=文件名`，默认 1280px 宽，`@1920` 用于首屏背景；保存为 `src/assets/img/<文件名>.jpg`，数据里写 `assets/img/<文件名>.jpg`。维基图片依次尝试 `thumb.wikimedia.org` 标准尺寸、`Special:FilePath` 指定宽度、较小一档尺寸，不访问常被拒绝的 `upload.wikimedia.org` 原图链接；某个地址失败、超时或图片不完整时自动换下一个。博物馆原图较大，需先下载再缩小，受整批 45 秒限制；缺 Pillow 时不下载。数据模块里每张图记录 `{ src, alt }`，图注只写图片内容。选好编号即可先下载，同时继续写代码，打包前确认下载完成。

## 7. 验证

```bash
python3 {本 Skill 目录}/scripts/bundle.py src && python3 {本 Skill 目录}/scripts/check.py index.html   # 打包并检查交付文件
```

一次运行即完成：本地引用与 `import` 路径是否存在；浏览器以 `file://` 打开并拦截全部网络请求（模拟断网），等页面空闲（最多约 10 秒）后的脚本错误（含导入名不匹配）、控制台错误、加载失败的资源（仍依赖网络的资源也报在这里）；KaTeX 无法解析、未知命令、疑似丢失反斜杠与未渲染的公式；坏图；完全空白的内容区与只有标题、没有正文的内容区；未渲染的图表与三维区（`id` 或 `class` 含 chart、three、scene 的容器内没有画布）；页面文字中漏出的 `undefined`、`NaN`、`[object Object]`、`${…}`；从上到下滚动一遍后仍透明的内容；把滑块依次设为最小、中间、最大值，切换下拉框各选项，再逐个点击可见按钮（最多 60 个），每次操作后的脚本错误、新出现的 `NaN`／`undefined`／`Infinity`，以及原本有文字、操作后变空的元素；390px 窄屏横向溢出的最外层元素；翻页与分章结构（2 个以上 `data-view` 且只显示一个）逐页翻看（方向键、`#/页码`、“下一页”按钮），每页做上述检查、截取示意图并操作本页控件，另查页内内容超出舞台（报告整块超出的部分、超出多少设计像素，并附单页截图路径）、带 `hidden` 却仍显示或几页同时显示、内容只到舞台高度 75% 以下；再模拟 WorkBuddy 预览面板（课件以 `srcdoc` 放入沙箱内嵌框架，安全策略禁止 `data:` 脚本）加载一次，报告被拦截的脚本、互动脚本未运行，以及文字明显少于直接打开的情况。最后输出“结论”与 3 张截图路径（`1-desktop-top.png` 桌面首屏、`2-desktop-middle.png` 桌面中段（翻页结构为逐页总览 `5-pages.jpg`）、`3-mobile-top.png` 窄屏首屏；文件名用英文，部分宿主读不了中文文件名的图片），以及 `4-figures.jpg` 图示总览（所有已显示的 SVG 与画布逐个截取后拼成，入场动画强制显示；在未打开的页或标签里的只计数）。问题分两级：窄屏横向溢出、滚动后仍不可见、操作后内容变空、页面下部留空归为“提示（可不修）”，其余为“必须修复”；有“必须修复”时退出码为 1，只有提示时结论为“可以交付”。四张图另拼成一张 `check.jpg`（约 2400×1700：上排桌面首屏与中段，下排窄屏与图示总览），终端以“截图总览”打印，看这一张即可；单张截图保留在同一目录，看细节时再打开。图表与三维容器的 `id` 用 `xxx-chart`、`xxx-scene` 命名，脚本即可识别。

以上完整检查需要 Playwright 和能启动的浏览器；缺少时按开头的依赖表降为静态检查，退出 3，不能说可以交付。缺 Pillow 时仍做浏览器检查，只是没有总览图。正常运行不下载浏览器；获准并加 `--install-browser` 才会下载，下载失败仍算没验证完。

**开发中看图**：写或调整示意图、画布、三维场景时，用快速模式一次看全部图形，不另写截图脚本，也不逐张截图：

```bash
python3 {本 Skill 目录}/scripts/check.py src --figures   # 起本地服务，照常联网
```

只加载桌面页面，输出 `4-figures.jpg` 与加载时的脚本错误，约 5–10 秒；同时调整多张图时改完一起看。翻页结构的样板页用 `check.py src --pages` 看版式：逐页截图拼成 `5-pages.jpg`，并报告页内溢出、多页同时显示与下部留空，约 10 秒。快速模式不计入完成前验证，最后仍运行一次完整检查。

## 8. 扩展分支（明确需要时）

- **框架**：官方脚手架（如 `npm create vite@latest`）初始化 Vue3＋Element Plus 或 React＋Ant Design，TypeScript，依赖写入 `package.json` 并通过 `import` 使用，`@` 别名指向 `src`，`npm install && npm run dev` 可直接启动；单页面不引入路由，HTML 放项目根目录；交付前构建为单个 HTML（如 vite-plugin-singlefile）。
- **接口**：前端 `fetch` 调用，使用相对路径 `/api/xxx`。
- **持久化或多人数据**：用户明确需要时再加后端，默认 Python＋FastAPI；数据库连接信息走环境变量；提供 `requirements.txt`；根路径重定向到前端入口。需要容器时 Dockerfile 设时区 `Asia/Shanghai`，服务监听 `0.0.0.0:8000`。
- **启动服务前**：只结束占用目标端口且处于 LISTEN 状态的进程，再以 `0.0.0.0` 异步启动并用 `curl` 验证入口。
