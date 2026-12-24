# H3 规格常量与代码速查

> 配合 `SKILL.md` 使用。这里放需要**原样复制**的代码片段。

## 一、规格常量（直接抄）

```python
# ---------- 帧数：必须落在 17k+5 ----------
import math

def snap17(n):
    """帧数对齐到 17k+5。必须向上取整（节点内部会自己上取整）。"""
    n = int(n)
    if n <= 5:
        return 5
    return int(math.ceil((n - 5) / 17.0)) * 17 + 5

def frames_for_sec(sec, fps=24):
    """秒 -> 合法帧数。统一从秒出发反推，不要直接传帧数。"""
    return snap17(int(round(float(sec) * fps)) + 1)

def sec_for_frames(n, fps=24):
    """帧数 -> H3 实际有效时长（秒），让提示词的 S.SS 与帧数严格一致。"""
    return max(0.0, (snap17(n) - 1) / float(fps))


# ---------- 显存安全线 ----------
_BASE_PIXEL_FRAME = 800 * 448 * 124          # 甜点基线 ≈ 4.44e7
_SAFE_LIMIT      = 3.0 * _BASE_PIXEL_FRAME  # 单段安全上限 ≈ 1.33e8

RES_DRAFT    = (800, 448)    # 档1 草稿：单段最长约 372 帧
RES_BALANCED = (960, 544)    # 档2 均衡：单段最长约 172 帧 (7.1s)，批量主力
RES_PRACTICE = (1248, 704)   # 档2.5 实战：2026-10 机甲 16 镜实测档（124 帧 19.7min/镜，
                             #   峰值 14.1-14.3GB / 16.3GB）。短边 704 = 原生的 92%，
                             #   属于"画质换稳定"，不是官方档位
RES_HIGH     = (1376, 768)   # 档3 高清：官方 768p 原生值，单段约 84 帧(3.5s)，必分段


# ---------- 启动参数（集中一处，各工作流 import） ----------
import os
os.environ.setdefault("PYTORCH_CUDA_ALLOC_CONF", "expandable_segments:True")
LAUNCH_ARGS = [
    "--reserve-vram", "0.8",     # 2026-10-21 由 1.5 下调，与 start_comfyui.bat 对齐
    # "--cache-none" 已移除：装了 H3-Optimizations 后需要缓存换速度
    "--bf16-unet", "--enable-assets", "--disable-comfy-compiler",
]


def auto_profile(w, h, frames):
    """按显存安全线预检。返回 {ok, cost_ratio, max_frames, advice}"""
    frames = snap17(frames)
    cost = float(w) * float(h) * frames
    max_frames = snap17(int(_SAFE_LIMIT / (float(w) * float(h))))
    return {
        "ok": cost <= _SAFE_LIMIT,
        "cost_ratio": round(cost / _BASE_PIXEL_FRAME, 2),
        "max_frames": max_frames,
        "advice": ("" if cost <= _SAFE_LIMIT else
                   "超显存安全线 %.1f×，建议：降到 %s 或分段（每段≤%d帧）"
                   % (cost / _SAFE_LIMIT, RES_BALANCED, max_frames)),
    }
```

## 二、画幅对齐（32 倍数）

```python
OFFICIAL_ASPECTS = {
    "21:9": 21/9, "16:9": 16/9, "4:3": 4/3,
    "1:1": 1.0, "3:4": 3/4, "9:16": 9/16,
}

def fit_aspect(w, h, multiple=32):
    """对齐到最近的官方比例，且两边都是 multiple 的倍数。

    策略：保持短边不变，长边按目标比例重算。短边是显存/算力瓶颈，
    保住它就不会因校正比例而改变推理开销档位。

    multiple 必须 32：模型 pack_video 做 patch 2x2 打包，
    要求 latent 宽高（像素/16）为偶数。
    """
    target = min(OFFICIAL_ASPECTS.items(),
                 key=lambda kv: abs(kv[1] - w / h))[1]
    if w >= h:
        nw = int(round(w if abs(w / h - target) < 1e-6 else h * target))
        nw = max(multiple, int(round(nw / multiple)) * multiple)
        nh = multiple
    else:
        nh = int(round(h if abs(w / h - target) < 1e-6 else w / target))
        nh = max(multiple, int(round(nh / multiple)) * multiple)
        nw = multiple
    return nw, nh
```

**为什么 multiple 必须是 32 而不是 16**：
`1360×768` → 宽 latent **85**（奇数）→ `SamplerCustomAdvanced` 崩：
```
shape '[1, 24, 1, 1, 24, 2, 42, 2]' is invalid for input of size 97920
```

## 三、音频后处理链（削波 + 浑浊）

```python
def eq_filter():
    """H3 音频 VAE 病灶：200-500Hz 盒音过重、2-8kHz 清晰度不足 → 浑浊。

    alimiter 必须显式 level=false：ffmpeg 默认 level=true 会auto-leveling
    把限幅掉的电平回放到 0dBFS。实测 limit=0.95 默认 → +1.22dB（溢出）。
    level=false → -0.45dB。

    limit=0.708（-3dB）的原因：AAC 编码端会二次溢出。
    实测 filter 端 -1.00dB → aac 192k 编码后解码回 +0.44dB（溢出1.4dB）。
    码率越高溢出越多，故 192k 预留 2dB 余量。

    attack=1ms：H3 音效瞬态多，慢启会削平首个音头。
    """
    return ("highpass=f=80,"
            "equalizer=f=250:t=q:w=3:g=-9,"
            "equalizer=f=400:t=q:w=2:g=-8,"
            "equalizer=f=700:t=q:w=1.5:g=-3,"
            "equalizer=f=3000:t=q:w=2:g=7,"
            "equalizer=f=6000:t=q:w=2:g=8,"
            "equalizer=f=10000:t=q:w=2:g=6,"
            "aexciter=amount=2:drive=6:blend=1:freq=5000:ceil=16000,"
            "alimiter=limit=0.708:level=false:attack=1:release=50")
```

输出规格：AAC 48kHz 立体声，`-b:a 192k`，`h264 High` + `yuv420p`。

## 四、清单页懒加载（42 个 video 必须）

```html
<video controls preload="none" playsinline data-src="../skill/x.mp4"></video>
```
```js
const io = new IntersectionObserver(es => es.forEach(e => {
  if (e.isIntersecting && !e.target.src) {
    e.target.src = e.target.dataset.src;
    io.unobserve(e.target);
  }
}), { rootMargin: '300px' });
document.querySelectorAll('video[data-src]').forEach(v => io.observe(v));

// 状态标签：让用户区分「环境问题」与「页面坏了」
document.querySelectorAll('video[data-src]').forEach(v => {
  const mark = (t, c) => {
    const el = v.closest('.card').querySelector('.st');
    el.textContent = t; el.className = 'st ' + c;
  };
  v.addEventListener('loadstart',     () => mark('加载中…', 'ld'));
  v.addEventListener('loadedmetadata',() => mark(`就绪 ${v.videoWidth}×${v.videoHeight} · ${v.duration.toFixed(2)}s`, 'rd'));
  v.addEventListener('error',         () => mark('✗ 加载失败，请确认本地服务是否在运行', 'er'));
});
```

`preload="metadata"` × 42 会瞬间打满带宽，结果每个都超时。**必须用none + IO。**

## 五、theater 全屏（绕开 iframe 限制）

**背景**：预览面板是 iframe 内嵌。Fullscreen API 在 iframe 中必须由宿主加
`allowfullscreen` 才放行，页面自身 `document.fullscreenEnabled` 为 false →
**点原生全屏按钮必然无效，这是宿主权限问题，页面侧无解。**

```css
.vw { position:relative; background:#000; display:flex; align-items:center; justify-content:center; }
.fs { position:absolute; right:9px; bottom:9px; z-index:5; width:34px; height:34px;
      border-radius:8px; background:rgba(12,14,18,.72); border:1px solid rgba(255,255,255,.22);
      color:#fff; font-size:16px; cursor:pointer; opacity:.55; transition:.15s; }
.vw:hover .fs { opacity:1; }

/* theater 模式：纯 CSS 全屏，不依赖 Fullscreen API，iframe 内也生效 */
body.theater { overflow:hidden; }
body.theater .grid { display:block; padding:0; }
body.theater .card { display:none; }
body.theater .card.theater-on {
  display:flex; position:fixed; inset:0; z-index:9999;
  border:0; border-radius:0; background:#000;
}
body.theater .card.theater-on .vw { flex:1; align-items:center; min-height:0; }
body.theater .card.theater-on video {
  width:auto; height:100%; max-height:none; max-width:100%; object-fit:contain;
}
body.theater .card.theater-on .bd { display:none; }
body.theater .card.theater-on .fs { opacity:1; right:16px; bottom:16px; width:44px; height:44px; font-size:22px; }
```

```js
let cur = null;
function enterTheater(card) {
  if (cur) cur.classList.remove('theater-on');
  cur = card; card.classList.add('theater-on');
  document.body.classList.add('theater');
  const v = card.querySelector('video');
  if (!v.src) v.src = v.dataset.src;
  const p = v.play(); if (p && p.catch) p.catch(() => {});
}
function exitTheater() {
  if (cur) { cur.classList.remove('theater-on'); cur = null; }
  document.body.classList.remove('theater');
}
document.querySelectorAll('.fs').forEach(b => b.addEventListener('click', e => {
  e.stopPropagation();
  const card = b.closest('.card');
  card.classList.contains('theater-on') ? exitTheater() : enterTheater(card);
}));
// 双击画面也能进出
document.querySelectorAll('.vw').forEach(w => w.addEventListener('dblclick', e => {
  if (e.target.tagName !== 'VIDEO') return;
  const card = w.closest('.card');
  card.classList.contains('theater-on') ? exitTheater() : enterTheater(card);
}));
document.addEventListener('keydown', e => { if (e.key === 'Escape') exitTheater(); });
// 防滚动穿透
document.addEventListener('wheel',
  e => { if (document.body.classList.contains('theater')) e.stopPropagation(); },
  { passive:false });
```

**必须加全屏能力诊断条**，直接告诉用户原因而不是让人猜：

```js
window.addEventListener('load', () => {
  const p = document.createElement('video');
  const hasApi = !!(p.requestFullscreen || p.webkitRequestFullscreen || p.webkitEnterFullscreen);
  const inFrame = window.self !== window.top;
  const el = document.getElementById('diag');
  el.textContent = '全屏API:' + (hasApi ? '可用' : '不可用') + ' · 运行环境:' +
    (inFrame ? 'iframe 内嵌（原生全屏被宿主限制，请用右侧 ⤢ 按钮或双击）'
            : '独立标签页（原生全屏可用）');
  el.className = 'diag ' + (hasApi ? 'ok' : 'warn');
});
```

## 六、批量引擎骨架

```python
import json, os

STATE = "recipes/_state.json"

def load_state():
    return json.load(open(STATE, encoding="utf-8")) if os.path.exists(STATE) else {}

def save_state(s):
    os.makedirs(os.path.dirname(STATE), exist_ok=True)
    json.dump(s, open(STATE, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

def run_queue(recipes, build_and_run):
    """整个队列共享一个 Comfy 实例 —— 关键。"""
    from comfy_client import Comfy          # 按实际包名替换
    state = load_state()
    todo = [r for r in recipes if state.get(r["name"], {}).get("status") != "ok"]
    print("待跑 %d / 共 %d" % (len(todo), len(recipes)))
    with Comfy() as c:                      # 单实例，不要每片 with
        for r in todo:
            try:
                prof = auto_profile(*r["wh"], frames_for_sec(r["duration_sec"]))
                if not prof["ok"]:
                    print("[SKIP] %s %s" % (r["name"], prof["advice"]))
                    continue
                out = build_and_run(c, r)  # 生成 + 提交 + 落盘
                state[r["name"]] = {
                    "status": "ok", "file": os.path.basename(out),
                    "duration": r["duration_sec"], "wh": list(r["wh"]),
                }
                save_state(state)          # 每片即落盘 → 可断点续跑
            except Exception as e:
                state[r["name"]] = {"status": "fail", "err": repr(e)[:200]}
                save_state(state)
                print("[FAIL] %s %r" % (r["name"], e))
    return state
```

**三个必守点**：
1. `Comfy` 是上下文管理器 → **全队列共享一个**，别每片 `with Comfy()`
2. **别用 nohup** 托管长任务，父进程退出会连带中断
3. 每片完成即写 `_state.json`，重跑跳过 `status=="ok"`

## 八、复刻网站 skill 的提示词模板

h3skills.com 的 SKILL.md 只给**分镜大纲**，不给打包 prompt。下面是补齐三类
易丢指令后的可直接复制骨架：

```python
def build_prompt(desc, facing="FACES THE CAMERA", framing=None,
                 audio_cues=(), dialogue=None):
    """复刻 h3skills skill 时必须显式补的三类：朝向 / 构图 / 音效。"""
    parts = ["integrated_multimodal_description: [Shot 1] " + desc.strip()]
    if facing:
        parts.append("The product %s" % facing)          # 朝向
    if framing:
        parts.append("Framing: %s" % framing)            # 构图比例
    if dialogue:
        # H3 会吞字：对白写明确、避免弱语气字开头
        parts.append('She says clearly: "%s"' % dialogue)

    sounds = list(audio_cues)
    if sounds:
        # 关键音效必须显式点名 "clearly heard"，否则会被环境音盖掉
        parts.append("overall_soundscape: " +
                     "; ".join("AUDIO: %s must be clearly heard" % s for s in sounds) +
                     ". No reverb tail, dry and close-mic.")
    else:
        parts.append("overall_soundscape: N/A")
    parts.append("non_diegetic_music: N/A")
    return "\n\n".join(parts)


# 实测调用示例
build_prompt(
    desc="a woman opens a paper bag of chips, crisp close-up",
    framing="face occupies one third of the frame, medium shot",
    audio_cues=["the paper bag rustle", "the chip pour"],
)
```

**R2V 侧配套**：

```python
out = h3_shot(..., steps=4, ref_image_size="max")   # 默认 "match" 会降细节60%
```

## 九、配方 JSON 读取（顶层是数组）

```python
import json

def load_recipe(path, name):
    data = json.load(open(path, encoding="utf-8"))    # list，不是 dict
    for r in data:
        if r["name"] == name:
            return r
    raise KeyError(name)# 匹配不到必须抛错，禁止静默返回默认值
```

字段：`name / title_cn / mode / needs_first_frame / duration_sec / aspect /
style / desc / prompt / beats / qc / source_prompt_in_doc / notes`

## 十、提交前自检清单

```python
def precheck(w, h, frames, prompt):
    errs = []
    if w % 32 or h % 32:
        errs.append("画幅边长非 32 倍数 → latent 奇数会崩（%dx%d）" % (w, h))
    if snap17(frames) != frames:
        errs.append("帧数 %d 不在 17k+5 → 应为 %d" % (frames, snap17(frames)))
    p = auto_profile(w, h, frames)
    if not p["ok"]:
        errs.append(p["advice"])
    for ph in ("<Picture", "<Subject"):
        if ph in prompt:
            errs.append("提示词残留官方占位符 %s>" % ph)
    if len(prompt) > 7000:
        errs.append("提示词超 7000 字符")
    return errs
```
