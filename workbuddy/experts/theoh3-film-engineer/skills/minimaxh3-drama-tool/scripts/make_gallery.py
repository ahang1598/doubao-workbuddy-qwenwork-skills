# -*- coding: utf-8 -*-
"""生成 H3 批量出片清单页（HTML 可逐个播放 + Markdown 表 + 纯文本表）。

用法:
    python make_gallery.py --root<成片根目录> --audit audit.json \
        [--recipes recipes] [--out 清单] [--port 8777]

成片根目录结构:
    <root>/<skill>/<skill>_<画幅>.mp4     成片
    <root>/<skill>/seg*_*.mp4             分段原件（被自动排除）

⚠️ 三大必守（都是踩过的坑）:
  1. 视频必须走本地 HTTP 服务，不能用 file:// 双击打开
     （浏览器安全策略拦截跨目录引用）—— 起 serve_range.py
  2. 42 个 video 不能同时预加载，否则抢带宽全超时
     → preload="none" + data-src + IntersectionObserver
  3. 全屏不能依赖 Fullscreen API：预览面板是 iframe，宿主不给 allowfullscreen
     → 自实现 theater 模式（纯 CSS）
"""
import argparse
import glob
import html
import json
import os
import sys

# 语义抽检（多模态看画面）发现的 P1，程序化审计检不出。
# 每次跑完新批次请更新此表。
P1 = {
    # 已修复（2026-10-06 重跑）：保留说明供对照，不再标红
    "suv-commercial": "已修复：车身文字原落在内饰镜头被座椅遮挡，现已移至车外翼子板镜头的右侧负空间，并加安全边距",
    "music-video-subtitle-generator": "已修复：发型由高风险的侧剃改为齐肩中分，跨三段发色/服装一致；字幕改为整词完整显示",
}
# 遗留项：不标红但需在页面提示（时序类约束 H3 不执行）
NOTE = {
    "suv-commercial": "遗留：五组文字目前为常驻显示（fades in/out 属弱约束，H3 不执行时序）",
}

# 成片排除规则：分段原件与中间产物
EXCLUDE = ("_raw.mp4", "_v1preCLIP.mp4")


def collect(root, audit_path, recipes_dir=None, out_dir=None):
    audit = {}
    if audit_path and os.path.exists(audit_path):
        audit = {d["name"]: d for d in json.load(open(audit_path, encoding="utf-8"))}
    for k, v in P1.items():
        if k in audit:
            audit[k]["issues"] = list(audit[k].get("issues") or []) + [v]

    # 配方：附中文标题/画幅/风格
    recipes = {}
    if recipes_dir and os.path.isdir(recipes_dir):
        for f in sorted(glob.glob(os.path.join(recipes_dir, "*.json"))):
            if os.path.basename(f).startswith("_"):
                continue
            try:
                data = json.load(open(f, encoding="utf-8"))
            except Exception:
                continue
            src = os.path.splitext(os.path.basename(f))[0]
            for item in data if isinstance(data, list) else []:
                if isinstance(item, dict) and item.get("name"):
                    recipes.setdefault(item["name"], (item, src))

    out_dir = out_dir or os.path.join(root, "清单")
    os.makedirs(out_dir, exist_ok=True)

    rows = []
    names = audit.keys() if audit else []
    for name in sorted(names):
        a = audit[name]
        fn = a.get("file")
        if not fn:
            cands = [f for f in sorted(os.listdir(os.path.join(root, name)))
                     if f.endswith(".mp4") and not f.startswith("seg")
                     and "_native_" not in f and not f.endswith(EXCLUDE)]
            if not cands:
                continue
            fn = cands[0]
        if not os.path.exists(os.path.join(root, name, fn)):
            continue
        rec, src = recipes.get(name, ({}, "?"))
        rows.append({
            "name": name, "title_cn": rec.get("title_cn", ""),
            "aspect": rec.get("aspect", ""), "style": rec.get("style", ""),
            "src": src, "file": fn, "rel": "../%s/%s" % (name, fn),
            "wh": a.get("wh", ""), "dur": a.get("duration", 0),
            "mb": a.get("size_mb", 0), "kbps": a.get("kbps", 0),
            "peak": a.get("peak_db", 0) or 0, "rms": a.get("rms_db", 0) or 0,
            "motion": a.get("motion_mean", 0) or 0, "grade": a.get("grade", ""),
            "issues": a.get("issues") or [],
        })
    rows.sort(key=lambda r: -r["dur"])
    return rows, out_dir


def esc(s):
    return html.escape(str(s))


def build_html(rows):
    """由数据行生成完整 HTML 文本。"""
    total_dur = sum(r["dur"] for r in rows)
    total_mb = sum(r["mb"] for r in rows)

    cards = []
    for i, r in enumerate(rows, 1):
        badges = f'<span class="b">{esc(r["wh"])}</span><span class="b">{r["dur"]:.2f}s</span><span class="b">{r["mb"]:.1f}MB</span>'
        if r["aspect"]:
            badges += f'<span class="b">{esc(r["aspect"])}</span>'
        grade_cls = "g-a" if r["grade"] == "A" else ("g-b" if r["grade"] in ("B", "A-") else "g-c")
        style_txt = r["style"] or ""
        flag = ""
        if r["name"] in NOTE:
            flag = '<span class="b p2">有遗留项</span>'
        elif r["name"] in P1:
            flag = '<span class="b p3">已修复</span>'
        cards.append(f"""
    <div class="card" data-idx="{i}">
      <div class="hd">
        <div class="num">{i:02d}</div>
        <div class="ti">
          <div class="t1">{esc(r['title_cn'] or r['name'])}</div>
          <div class="t2">{esc(r['name'])}</div>
        </div>
        <div class="gr {grade_cls}">{esc(r['grade'])}</div>
      </div>
      <div class="vw">
        <video controls preload="none" playsinline data-src="{esc(r['rel'])}"></video>
        <button class="fs" data-fs title="theater 全屏（不受浏览器 iframe 限制，双击画面也可）">⤢</button>
      </div>
      <div class="bd">
        <div class="badges">{badges}{flag}<span class="st">待加载</span></div>
        <div class="tip">⤢ 按钮或双击画面 = theater 全屏 · Esc 退出</div>
        <div class="meta">码率 {r['kbps']} kbps · 峰值 {r['peak']:.1f} dB · RMS {r['rms']:.1f} dB · 运动量 {r['motion']:.1f} · 来源 {esc(r['src'])}</div>
        {f'<div class="style">{esc(style_txt)}</div>' if style_txt else ''}
        {f'<div class="iss">⚠ {"；".join(esc(x) for x in r["issues"])}</div>' if r['issues'] else '<div class="ok">✓ 程序化审计无异常</div>'}
        <div class="path">{esc(r['file'])}</div>
      </div>
    </div>""")

    filter_js = """
    const cards=[...document.querySelectorAll('.card')];
    const q=document.getElementById('q');
    const flt=document.getElementById('flt');
    function apply(){
      const kw=q.value.trim().toLowerCase(); const f=flt.value;
      cards.forEach(c=>{
        const t=c.innerText.toLowerCase();
        let ok=(!kw||t.includes(kw));
        if(ok&&f==='issue') ok=c.querySelector('.iss')!==null;
        if(ok&&f==='A') ok=c.querySelector('.gr').textContent.trim()==='A';
        c.style.display=ok?'':'none';
      });
      const n=cards.filter(c=>c.style.display!=='none').length;
      document.getElementById('cnt').textContent=n;
    }
    q.addEventListener('input',apply); flt.addEventListener('change',apply);

    // 懒加载：进入视口才挂 src，避免 42 个视频同时抢带宽
    const io=new IntersectionObserver(es=>{
      es.forEach(e=>{
        if(e.isIntersecting){
          const v=e.target;
          if(!v.src) v.src=v.dataset.src;
          io.unobserve(v);
        }
      });
    },{rootMargin:'300px'});
    document.querySelectorAll('video[data-src]').forEach(v=>io.observe(v));

    // 加载状态提示
    document.querySelectorAll('video[data-src]').forEach(v=>{
      const mark=(txt,cls)=>{ v.closest('.card').querySelector('.st').textContent=txt; v.closest('.card').querySelector('.st').className='st '+cls; };
      v.addEventListener('loadstart',()=>mark('加载中…','ld'));
      v.addEventListener('loadedmetadata',()=>mark('就绪 '+v.videoWidth+'×'+v.videoHeight+' · '+v.duration.toFixed(2)+'s','rd'));
      v.addEventListener('error',()=>mark('✗ 加载失败，请确认本地服务是否在运行','er'));
    });

    document.getElementById('playAll').addEventListener('click',()=>{
      const vs=[...document.querySelectorAll('.card')].filter(c=>c.style.display!=='none').map(c=>c.querySelector('video'));
      vs.forEach(v=>{
        if(!v.src) v.src=v.dataset.src;
        v.muted=true; v.scrollIntoView({block:'center'});
        const p=v.play(); if(p&&p.catch)p.catch(()=>{});
      });
    });
    document.getElementById('stopAll').addEventListener('click',()=>{
      document.querySelectorAll('video').forEach(v=>v.pause());
    });

    // ---- theater 模式全屏：绕开浏览器 Fullscreen API，iframe 内同样有效 ----
    let cur=null;
    function enterTheater(card){
      if(cur) cur.classList.remove('theater-on');
      cur=card; card.classList.add('theater-on');
      document.body.classList.add('theater');
      const v=card.querySelector('video');
      if(!v.src) v.src=v.dataset.src;
      const p=v.play(); if(p&&p.catch)p.catch(()=>{});
    }
    function exitTheater(){
      if(cur){ cur.classList.remove('theater-on'); cur=null; }
      document.body.classList.remove('theater');
    }
    document.querySelectorAll('.fs').forEach(b=>{
      b.addEventListener('click',e=>{
        e.stopPropagation();
        const card=b.closest('.card');
        card.classList.contains('theater-on')?exitTheater():enterTheater(card);
      });
    });
    // 双击视频区也能进出 theater
    document.querySelectorAll('.vw').forEach(w=>{
      w.addEventListener('dblclick',e=>{
        if(e.target.tagName==='VIDEO'&&e.detail>0&&!e.target.closest('.fs')){
          const card=w.closest('.card');
          card.classList.contains('theater-on')?exitTheater():enterTheater(card);
        }
      });
    });
    document.addEventListener('keydown',e=>{ if(e.key==='Escape') exitTheater(); });
    // theater 中屏蔽页面滚动穿透
    document.addEventListener('wheel',e=>{ if(document.body.classList.contains('theater')) e.stopPropagation(); },{passive:false});

    // ---- 诊断：报告全屏能力 ----
    window.addEventListener('load',()=>{
      const probe=document.createElement('video');
      const hasApi=!!(probe.requestFullscreen||probe.webkitRequestFullscreen||probe.webkitEnterFullscreen);
      const inFrame=window.self!==window.top;
      const el=document.getElementById('diag');
      el.textContent='全屏API:'+(hasApi?'可用':'不可用')+' · 运行环境:'+(inFrame?'iframe 内嵌（原生全屏被宿主限制，请用右侧 ⤢ 按钮或双击）':'独立标签页（原生全屏可用）');
      el.className='diag '+(hasApi?'ok':'warn');
    });
    """

    html_doc = f"""<!DOCTYPE html>
    <html lang="zh-CN"><head><meta charset="utf-8">
    <meta name="viewport" content="width=device-width,initial-scale=1">
    <title>h3skills 批量出片清单 · {len(rows)} 件</title>
    <style>
    :root{{--bg:#0f1115;--card:#171a21;--line:#262b35;--tx:#e6e9ef;--tx2:#98a2b3;--ac:#4da3ff;--ok:#3ecf8e;--warn:#ffb020;--bad:#ff5c5c}}
    *{{box-sizing:border-box}}
    body{{margin:0;background:var(--bg);color:var(--tx);font:14px/1.6 "Segoe UI","Microsoft YaHei",system-ui,sans-serif}}
    header{{position:sticky;top:0;z-index:20;background:rgba(15,17,21,.94);backdrop-filter:blur(10px);border-bottom:1px solid var(--line);padding:14px 20px}}
    h1{{margin:0 0 4px;font-size:19px;letter-spacing:.3px}}
    .sub{{color:var(--tx2);font-size:12px}}
    .bar{{display:flex;gap:10px;margin-top:12px;flex-wrap:wrap;align-items:center}}
    input,select,button{{background:#1c2029;color:var(--tx);border:1px solid var(--line);border-radius:8px;padding:8px 11px;font-size:13px;outline:none}}
    input{{flex:1;min-width:220px}}
    input:focus,select:focus{{border-color:var(--ac)}}
    button{{cursor:pointer}}
    button:hover{{border-color:var(--ac);color:var(--ac)}}
    #cnt{{color:var(--tx2);font-size:12px}}
    .grid{{display:grid;grid-template-columns:repeat(auto-fill,minmax(420px,1fr));gap:16px;padding:20px}}
    .card{{background:var(--card);border:1px solid var(--line);border-radius:12px;overflow:hidden;display:flex;flex-direction:column}}
    .hd{{display:flex;align-items:center;gap:11px;padding:12px 14px;border-bottom:1px solid var(--line)}}
    .num{{font:700 15px/1 ui-monospace,monospace;color:#0f1115;background:var(--ac);border-radius:7px;padding:7px 9px}}
    .ti{{flex:1;min-width:0}}
    .t1{{font-size:15px;font-weight:600}}
    .t2{{font:11px/1.4 ui-monospace,monospace;color:var(--tx2);overflow:hidden;text-overflow:ellipsis;white-space:nowrap}}
    .gr{{font:700 12px/1 ui-monospace,monospace;padding:6px 9px;border-radius:6px}}
    .g-a{{background:rgba(62,207,142,.15);color:var(--ok)}}
    .g-b{{background:rgba(255,176,32,.15);color:var(--warn)}}
    .g-c{{background:rgba(255,92,92,.15);color:var(--bad)}}
    video{{width:100%;display:block;background:#000;max-height:260px}}
    .vw{{position:relative;background:#000;display:flex;align-items:center;justify-content:center}}
    .vw video{{width:100%}}
    .fs{{position:absolute;right:9px;bottom:9px;z-index:5;width:34px;height:34px;border-radius:8px;
      background:rgba(12,14,18,.72);border:1px solid rgba(255,255,255,.22);color:#fff;font-size:16px;line-height:1;
      cursor:pointer;opacity:.55;transition:.15s;display:flex;align-items:center;justify-content:center}}
    .vw:hover .fs{{opacity:1}}
    .fs:hover{{background:var(--ac);border-color:var(--ac)}}
    /* theater 模式：纯 CSS 全屏，不依赖 Fullscreen API，因此 iframe 内也有效 */
    body.theater{{overflow:hidden}}
    body.theater .grid{{display:block;padding:0}}
    body.theater .card{{display:none}}
    body.theater .card.theater-on{{display:flex;position:fixed;inset:0;z-index:9999;border:0;border-radius:0;background:#000}}
    body.theater .card.theater-on .hd{{background:#0b0d11}}
    body.theater .card.theater-on .vw{{flex:1;align-items:center;min-height:0}}
    body.theater .card.theater-on video{{width:auto;height:100%;max-height:none;max-width:100%;object-fit:contain}}
    body.theater .card.theater-on .fs{{opacity:1;right:16px;bottom:16px;width:44px;height:44px;font-size:22px}}
    body.theater .card.theater-on .bd{{display:none}}
    body.theater #escHint{{display:block}}
    #escHint{{display:none;position:fixed;top:14px;left:50%;transform:translateX(-50%);z-index:10000;
      background:rgba(12,14,18,.9);border:1px solid var(--line);border-radius:8px;padding:7px 13px;font-size:12px;color:var(--tx2)}}
    .bd{{padding:11px 14px;display:flex;flex-direction:column;gap:7px}}
    .badges{{display:flex;gap:6px;flex-wrap:wrap}}
    .b{{background:#1c2029;border:1px solid var(--line);border-radius:6px;padding:3px 8px;font:11px/1.5 ui-monospace,monospace;color:var(--tx2)}}
    .p1{{background:rgba(255,92,92,.15);border-color:rgba(255,92,92,.4);color:#ff8f8f}}
    .p2{{background:rgba(255,176,46,.14);border-color:rgba(255,176,46,.38);color:#ffc46b}}
    .p3{{background:rgba(88,214,141,.13);border-color:rgba(88,214,141,.35);color:#8fdca8}}
    .st{{margin-left:auto;font:11px/1.5 ui-monospace,monospace}}
    .st.ld{{color:var(--warn)}} .st.rd{{color:var(--ok)}} .st.er{{color:var(--bad)}}
    .tip{{font-size:11px;color:#5b6472}}
    .diag{{font:11px/1.6 ui-monospace,monospace;padding:3px 9px;border-radius:6px}}
    .diag.ok{{background:rgba(62,207,142,.1);color:var(--ok)}}
    .diag.warn{{background:rgba(255,176,32,.12);color:var(--warn)}}
    .meta{{font:11px/1.6 ui-monospace,monospace;color:var(--tx2)}}
    .style{{font-size:12px;color:var(--tx2);border-left:2px solid var(--line);padding-left:8px}}
    .iss{{font-size:12px;color:var(--warn);background:rgba(255,176,32,.08);border:1px solid rgba(255,176,32,.25);border-radius:6px;padding:6px 9px}}
    .ok{{font-size:12px;color:var(--ok)}}
    .path{{font:10px/1.5 ui-monospace,monospace;color:#5b6472;word-break:break-all}}
    footer{{padding:20px;color:var(--tx2);font-size:12px;text-align:center}}
    </style></head><body>
    <header>
      <h1>h3skills 批量出片清单</h1>
      <div class="sub">共 {len(rows)} 件成片 · 总时长 {total_dur:.1f} 秒 · 合计 {total_mb:.0f} MB · 全部 24fps / AAC 48kHz 立体声</div>
      <div class="bar">
        <input id="q" placeholder="搜索 skill 名 / 中文名 / 风格关键词…">
        <select id="flt">
          <option value="">全部</option>
          <option value="issue">仅看有审计问题</option>
          <option value="A">仅看 A 级</option>
        </select>
        <button id="playAll">逐个静音连播</button>
        <button id="stopAll">全部暂停</button>
        <span id="diag" class="diag">全屏能力检测中…</span>
        <span id="cnt">{len(rows)}</span>
      </div>
    </header>
    <div id="escHint">theater 模式 · 按 Esc 或再次点击 ⤢ 退出</div>
    <div class="grid">{''.join(cards)}</div>
    <footer>根目录：<code>&lt;成片根目录&gt;/&lt;skill&gt;/</code> · 必须经本地 HTTP 服务访问，不能用 file:// 双击打开</footer>
    <script>{filter_js}</script>
    </body></html>"""
    return html_doc


INDEX_HTML = """<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8">
<title>成片清单</title>
<meta http-equiv="refresh" content="0; url=%s">
<style>body{background:#0f1115;color:#98a2b3;font:14px "Segoe UI","Microsoft YaHei";
display:flex;align-items:center;justify-content:center;height:100vh;margin:0}a{color:#4da3ff}</style>
</head><body><p>正在跳转…若未自动跳转，<a href="%s">点此打开成片清单</a></p></body></html>
"""


def main():
    ap = argparse.ArgumentParser(description="生成 H3 批量出片清单页")
    ap.add_argument("--root", required=True, help="成片根目录（各 skill 子目录的上级）")
    ap.add_argument("--audit", default="", help="audit_batch.py 产出的 JSON")
    ap.add_argument("--recipes", default="", help="配方目录，用于取中文名/画幅/风格")
    ap.add_argument("--out", default="", help="清单输出目录，默认 <root>/清单")
    ap.add_argument("--port", type=int, default=8777, help="提示用的服务端口")
    a = ap.parse_args()

    root = os.path.abspath(a.root)
    rows, out = collect(root, a.audit, a.recipes or None, a.out or None)
    if not rows:
        print("未找到成片: %s" % root)
        sys.exit(1)
    total_dur = sum(r["dur"] for r in rows)
    total_mb = sum(r["mb"] for r in rows)

    # Markdown 表
    md = ["# H3 批量出片清单（共 %d 件）" % len(rows), "",
          "总时长 %.1f 秒，合计 %.0f MB。目录：`%s/<skill>/<成片>.mp4`"
          % (total_dur, total_mb, root), "",
          "| # | skill | 中文名 | 画幅 | 分辨率 | 时长(s) | 大小(MB) | 码率(kbps) | 峰值dB | 评级 | 问题 |",
          "|---|---|---|---|---|---|---|---|---|---|---|"]
    for i, r in enumerate(rows, 1):
        iss = "；".join(r["issues"]) if r["issues"] else "—"
        md.append("| %d | `%s` | %s | %s | %s | %.2f | %.1f | %d | %.1f | %s | %s |" % (
            i, r["name"], r["title_cn"] or "—", r["aspect"] or "—", r["wh"],
            r["dur"], r["mb"], r["kbps"], r["peak"], r["grade"], iss))
    open(os.path.join(out, "成片清单.md"), "w", encoding="utf-8").write("\n".join(md))

    # 纯文本表
    lines = ["# H3 批量成片（%d 件）" % len(rows), ""]
    for i, r in enumerate(rows, 1):
        lines.append("%2d. %-46s %-10s %-10s %6.2fs %7.1fMB  %s" % (
            i, r["name"], r["wh"], r["title_cn"] or "-", r["dur"], r["mb"], r["grade"]))
    open(os.path.join(out, "成片清单.txt"), "w", encoding="utf-8").write("\n".join(lines))

    p = os.path.join(out, "成片清单.html")
    open(p, "w", encoding="utf-8").write(build_html(rows))
    rel = "%E6%B8%85%E5%8D%95/%E6%88%90%E7%89%87%E6%B8%85%E5%8D%95.html"
    open(os.path.join(root, "index.html"), "w", encoding="utf-8").write(INDEX_HTML % (rel, rel))

    print("件数=%d 总时长=%.1fs 总体积=%.0fMB" % (len(rows), total_dur, total_mb))
    print("清单页: %s" % p)
    print("\n下一步 —— 起本地服务（不能用 file:// 双击打开，浏览器会拦截跨目录视频）:")
    print('  python serve_range.py "%s" %d' % (root, a.port))
    print("  然后访问 http://127.0.0.1:%d/" % a.port)
    n_note = sum(1 for r in rows if r["name"] in NOTE)
    if n_note:
        print("\nℹ️ %d 件带遗留项提示: %s"
              % (n_note, "、".join(r["name"] for r in rows if r["name"] in NOTE)))


if __name__ == "__main__":
    main()
