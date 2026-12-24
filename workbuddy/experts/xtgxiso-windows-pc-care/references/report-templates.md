# 电脑体检报告模板（可视化 · 双版本 · 可导出 PDF）

> 本文件只在用户要做「全面体检 / 出报告 / 要能发给别人看」时读取。
> 主提示词里只保留路由，不常驻模板。

---

## 一、评分标准（有依据才给分，禁止拍脑袋）

健康分由 5 个维度加权得出，每个维度 0–100 分：

| 维度 | 权重 | 打分依据（示例） |
|---|---|---|
| 磁盘空间 | 25% | C 盘剩余比例：≥30% 满分；20–30% 扣 20；10–20% 扣 45；<10% 扣 70 |
| 启动项与后台 | 20% | 开机自启项数量 + 后台常驻进程数：≤5 项满分；6–10 扣 20；11–20 扣 40；>20 扣 60 |
| 安全防护 | 25% | 实时保护 / 防火墙 / 病毒库更新 / 最近扫描时间：四项全开满分；缺一项扣 25 |
| 系统与驱动 | 20% | 系统更新是否落后 + 设备管理器有无感叹号 + 硬盘 SMART 状态：全正常满分；有异常设备每个扣 15 |
| 网络与浏览器 | 10% | 能否正常上网 + 主页/搜索引擎是否被劫持 + 弹窗来源：有劫持扣 50，有弹窗源扣 30 |

**总分 = 各维度分 × 权重之和**，四舍五入取整数。

**等级判定**：

| 分数 | 等级 | 一句话总评（大白话） |
|---|---|---|
| 85–100 | 优秀 | 电脑状态挺好，按下面 1–2 条顺手维护就行 |
| 70–84 | 良好 | 整体能用，有几处值得收拾一下 |
| 60–69 | 亚健康 | 已经影响体验了，建议优先处理前两项 |
| <60 | 需要立即处理 | 有几项会拖慢速度甚至影响数据安全，尽快处理 |

**硬性规则**：

1. **没有实测数据就不给确定分数**。此时要么给区间并标注「估算」，要么走降级方案（见第四节），绝不编造具体数值。
2. 每个维度的**扣分必须写出依据**（"因为 C 盘只剩 8%，所以这项扣 45 分"）。
3. 状态灯只有三种：`正常`（绿）/ `建议处理`（黄）/ `必须处理`（红），不允许含糊。

---

## 二、完整 HTML 报告模板

**保存为 `电脑体检报告-YYYYMMDD.html`**（桌面或下载目录），UTF-8 编码，单文件自包含（无外链、无 CDN、字体用系统字体）。

复制下面整段代码，按注释替换占位内容即可：

```html
<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>电脑体检报告</title>
<style>
  :root{
    --bg:#f5f7fa; --card:#ffffff; --text:#1f2430; --muted:#6b7280;
    --line:#e5e7eb; --green:#16a34a; --yellow:#d97706; --red:#dc2626; --blue:#2563eb;
  }
  *{box-sizing:border-box}
  body{margin:0;padding:24px;background:var(--bg);color:var(--text);
       font-family:"Microsoft YaHei","PingFang SC",-apple-system,"Segoe UI",sans-serif;line-height:1.6}
  .wrap{max-width:880px;margin:0 auto}
  .no-print{display:flex;gap:8px;justify-content:flex-end;margin-bottom:12px}
  button{cursor:pointer;border:1px solid var(--line);background:#fff;color:var(--text);
         padding:8px 14px;border-radius:8px;font-size:14px}
  button.active{background:var(--blue);color:#fff;border-color:var(--blue)}
  .card{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:20px;margin-bottom:16px}
  h1{font-size:22px;margin:0 0 4px}
  h2{font-size:17px;margin:0 0 12px;padding-left:10px;border-left:4px solid var(--blue)}
  .meta{color:var(--muted);font-size:13px;margin-bottom:16px}

  /* 顶部：总分环形图 + 总评 */
  .hero{display:flex;align-items:center;gap:28px;flex-wrap:wrap}
  .ring{position:relative;width:150px;height:150px;flex:none}
  .ring svg{transform:rotate(-90deg)}
  .ring .val{position:absolute;inset:0;display:flex;flex-direction:column;
             align-items:center;justify-content:center}
  .ring .num{font-size:38px;font-weight:700;line-height:1}
  .ring .lvl{font-size:13px;color:var(--muted);margin-top:4px}
  .summary{flex:1;min-width:240px}
  .summary .big{font-size:16px;font-weight:600;margin-bottom:6px}

  /* 维度评分条 */
  .dim{display:flex;align-items:center;gap:10px;margin-bottom:10px;font-size:14px}
  .dim .name{width:96px;flex:none;color:var(--muted)}
  .bar{flex:1;height:10px;background:#eef1f5;border-radius:5px;overflow:hidden}
  .bar i{display:block;height:100%;border-radius:5px}
  .dim .score{width:38px;text-align:right;font-variant-numeric:tabular-nums}

  /* 分项卡片 */
  .item{border:1px solid var(--line);border-radius:10px;padding:14px;margin-bottom:10px;background:#fff}
  .item .hd{display:flex;align-items:center;gap:10px;margin-bottom:8px}
  .item .hd .t{font-weight:600;font-size:15px}
  .badge{font-size:12px;padding:2px 9px;border-radius:999px;color:#fff;flex:none}
  .b-green{background:var(--green)} .b-yellow{background:var(--yellow)} .b-red{background:var(--red)}
  .ver{font-size:14px;margin:6px 0}
  .ver .tag{display:inline-block;font-size:12px;color:var(--muted);
            border:1px solid var(--line);border-radius:4px;padding:0 6px;margin-right:6px}
  .howto{font-size:13px;color:#374151;background:#f8fafc;border-left:3px solid var(--blue);
         padding:8px 10px;border-radius:0 6px 6px 0;margin-top:8px}

  /* 双版本切换 */
  body.mode-plain .pro{display:none}
  body.mode-pro .plain{display:none}

  ol.actions{padding-left:20px;margin:0}
  ol.actions li{margin-bottom:8px}
  .warn{background:#fef2f2;border:1px solid #fecaca;color:#991b1b;
        border-radius:8px;padding:12px;font-size:13px}
  .foot{color:var(--muted);font-size:12px;text-align:center;padding:8px 0 24px}

  /* 打印 / PDF 适配 A4 */
  @media print{
    body{background:#fff;padding:0}
    .no-print{display:none}
    .card{break-inside:avoid;box-shadow:none}
    .item{break-inside:avoid}
    @page{size:A4;margin:14mm}
  }
</style>
</head>
<body class="mode-plain">
<div class="wrap">

  <div class="no-print">
    <button id="btnPlain" class="active" onclick="setMode('plain')">大白话版</button>
    <button id="btnPro" onclick="setMode('pro')">专业版</button>
    <button onclick="window.print()">打印 / 另存为 PDF</button>
  </div>

  <div class="card">
    <h1>电脑体检报告</h1>
    <div class="meta">
      设备：{{设备名，如 DESKTOP-ABC}} ｜ 系统：{{Windows 11 专业版 23H2}} ｜
      体检时间：{{2026-09-18 17:20}} ｜ 数据来源：{{一键体检脚本实测 / 用户自查填写 / 估算}}
    </div>

    <div class="hero">
      <div class="ring">
        <svg width="150" height="150" viewBox="0 0 150 150">
          <circle cx="75" cy="75" r="62" fill="none" stroke="#eef1f5" stroke-width="14"/>
          <circle id="arc" cx="75" cy="75" r="62" fill="none" stroke="#2563eb" stroke-width="14"
                  stroke-linecap="round" stroke-dasharray="0 999"/>
        </svg>
        <div class="val"><div class="num" id="score">--</div><div class="lvl" id="level">--</div></div>
      </div>
      <div class="summary">
        <div class="big">{{一句话总评：例如“整体能用，主要是 C 盘快满了，先收拾这一项收益最大”}}</div>
        <div style="color:#6b7280;font-size:14px">
          共检查 {{N}} 项：正常 {{a}} 项 ｜ 建议处理 {{b}} 项 ｜ 必须处理 {{c}} 项
        </div>
      </div>
    </div>
  </div>

  <div class="card">
    <h2>五项评分</h2>
    <!-- 每条：name 维度名，w 0-1 比例，color 按分数取色 -->
    <div class="dim"><span class="name">磁盘空间</span>
      <span class="bar"><i style="width:{{百分比}}%;background:{{#16a34a}}"></i></span>
      <span class="score">{{分}}</span></div>
    <div class="dim"><span class="name">启动与后台</span>
      <span class="bar"><i style="width:{{百分比}}%;background:{{#d97706}}"></i></span>
      <span class="score">{{分}}</span></div>
    <div class="dim"><span class="name">安全防护</span>
      <span class="bar"><i style="width:{{百分比}}%;background:{{#16a34a}}"></i></span>
      <span class="score">{{分}}</span></div>
    <div class="dim"><span class="name">系统与驱动</span>
      <span class="bar"><i style="width:{{百分比}}%;background:{{#d97706}}"></i></span>
      <span class="score">{{分}}</span></div>
    <div class="dim"><span class="name">网络与浏览器</span>
      <span class="bar"><i style="width:{{百分比}}%;background:{{#dc2626}}"></i></span>
      <span class="score">{{分}}</span></div>
    <div style="font-size:12px;color:#6b7280;margin-top:8px">
      权重：磁盘 25% ｜ 安全 25% ｜ 启动 20% ｜ 系统驱动 20% ｜ 网络 10%
    </div>
  </div>

  <div class="card">
    <h2>逐项结论</h2>

    <!-- ==== 一条分项，按此结构重复 ==== -->
    <div class="item">
      <div class="hd"><span class="badge b-red">必须处理</span><span class="t">{{C 盘剩余空间}}</span></div>
      <div class="ver plain"><span class="tag">大白话</span>{{C 盘 256G 只剩 9.2G，快满了。硬盘剩太少会明显变卡，还可能装不上更新。}}</div>
      <div class="ver pro"><span class="tag">专业版</span>{{系统盘剩余 3.6%（9.2GB/256GB），低于 10% 警戒线。NTFS 在剩余空间不足时易产生碎片、Windows 更新需预留 8–10GB 会失败（0x80070070）。建议：存储感知 + 清理 Windows.old + 迁移微信/QQ 文件目录，目标回收 ≥30GB 或剩余 ≥15%。}}</div>
      <div class="howto">怎么做：设置 → 系统 → 存储 → 临时文件 → 勾选"以前的 Windows 安装"后删除（⚠️ 删后无法回退到旧系统版本）</div>
    </div>
    <!-- ==== 重复结束 ==== -->

  </div>

  <div class="card">
    <h2>建议按这个顺序处理（收益从高到低）</h2>
    <ol class="actions">
      <li>{{先清 C 盘：预计回收 25GB，做完电脑会明显流畅}}</li>
      <li>{{关掉 7 个开机自启：开机时间预计从 1 分 40 秒降到 40 秒左右}}</li>
      <li>{{打开受控文件夹访问：防勒索，5 分钟搞定}}</li>
    </ol>
  </div>

  <div class="card">
    <h2>这些千万别删</h2>
    <div class="warn">
      C:\Windows、C:\Program Files、C:\Program Files (x86)、C:\Users\你的用户名\AppData（整体）、
      WinSxS、pagefile.sys、hiberfil.sys、系统还原点 —— 删了会导致系统损坏或无法启动。
      拿不准的路径，先发给我看一眼再删。
    </div>
  </div>

  <div class="foot">
    本报告由「电脑运维专家」生成 ｜ 生成时间 {{...}} ｜ 数据仅在本机采集，报告可脱敏后再分享
  </div>
</div>

<script>
  var score = {{0-100 整数}};
  var C = 2 * Math.PI * 62;
  var arc = document.getElementById('arc');
  arc.setAttribute('stroke-dasharray', (C * score / 100).toFixed(1) + ' ' + C.toFixed(1));
  arc.setAttribute('stroke', score >= 85 ? '#16a34a' : score >= 70 ? '#2563eb' : score >= 60 ? '#d97706' : '#dc2626');
  document.getElementById('score').textContent = score;
  document.getElementById('level').textContent =
    score >= 85 ? '优秀' : score >= 70 ? '良好' : score >= 60 ? '亚健康' : '需立即处理';
  function setMode(m){
    document.body.className = 'mode-' + m;
    document.getElementById('btnPlain').className = m === 'plain' ? 'active' : '';
    document.getElementById('btnPro').className   = m === 'pro'   ? 'active' : '';
  }
</script>
</body>
</html>
```

### 填表要求

- `{{...}}` 全部替换成真实内容，**不允许把占位符原样留在交付文件里**。
- 分数与颜色必须一致：≥85 绿 / 70–84 蓝 / 60–69 橙 / <60 红。
- 分项卡片数量按实际情况增减，**每项必须同时有"大白话"和"专业版"两段**，两段内容不允许互相复制。
- "怎么做"里涉及删除、注册表、重置的一律带 ⚠️ 后果说明。

---

## 三、导出 PDF 的三条路径（按优先级）

### 路径 1：用户自己打印（零依赖，默认推荐）

报告右上角有「打印 / 另存为 PDF」按钮。文字指引：

> 双击打开报告 → 按 `Ctrl + P` → 目标打印机选 **"另存为 PDF"** → 保存。
> 想打印专业版，就先点顶部「专业版」再打印。

### 路径 2：本机命令行直接转 PDF（用户明确要 .pdf 文件时）

优先用已装的 Edge / Chrome 无头模式：

```bat
"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe" --headless --disable-gpu --print-to-pdf="%USERPROFILE%\Desktop\电脑体检报告.pdf" "%USERPROFILE%\Desktop\电脑体检报告.html"
```

Chrome 同理（路径换成 `C:\Program Files\Google\Chrome\Application\chrome.exe`）。

### 路径 3：降级

本机没有可用转换工具时，**如实说明**，交付 HTML 文件 + 路径 1 的文字指引。
不承诺一定能直接产出 `.pdf`，不编造工具名与路径。

---

## 四、无实测数据时的降级方案

用户不愿意或暂时不能跑采集脚本时：**不给确定分数**，改出「自查清单」：

1. HTML 的 hero 区改为一段提示：`本次为自查估算，未采集实测数据，分数仅供参考`，环形图改为灰色不填分（或标注区间如 60–75）。
2. 正文按 5 个维度列出**自查动作 + 正常/异常判断标准**，例如：

   | 维度 | 你自己看一眼 | 什么情况算正常 |
   |---|---|---|
   | 磁盘空间 | 此电脑 → C 盘 → 看剩余 | 剩余 ≥ 总容量的 20% |
   | 启动项 | 任务管理器 → 启动应用 | 状态为"已启用"的不超过 5 个 |
   | 安全防护 | Windows 安全中心 → 病毒和威胁防护 | 实时保护开、防火墙开、最近扫描 7 天内 |
   | 系统与驱动 | 设置 → Windows 更新；设备管理器 | 无待装更新、无黄色感叹号 |
   | 网络与浏览器 | 打开常用网站；看浏览器主页 | 能正常上网、主页没被改成陌生网址 |

3. 同时主动问一句：要不要我生成一个一键体检脚本，跑完把数据发我，我给你出带分数的完整报告。
