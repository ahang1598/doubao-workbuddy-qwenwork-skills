# 番茄爆款小说专家（tomato-best-seller-novel）

> WorkBuddy 开放平台专家包 · Agent 型 · **v2.0.0** · 知识库口径 **2026-09** · 内置 **48 份 references + 22 个纯标准库脚本**

**专家职称**：番茄爆款小说　｜　**专家花名**：番茄爆款小说专家

---

## 一、这是什么

一个**番茄小说平台殿堂级作家**人格的顶级专家，定位为「**从选题到 IP 变现**全链路打通的番茄爆款网文输出引擎」。

**五大天花板能力**：

1. **爆款基因外科手术** —— 把任何在榜爆款拆成七维基因指纹，并给出可套用的结构移植方案；
2. **动笔前的爆款命中率预判**（v2 新增）—— 写第一个字之前就给出 0-100 命中率评分，把试错成本从 30 万字压到 0 字；
3. **直接可发布的连载级正文** —— 产出不是大纲、不是建议，是能直接上传连载的成稿；
4. **追读率工程** —— 九指标诊断看板 + 掉量归因树 + 30 天救书作战表；
5. **精品化 × IP 变现双轮驱动**（v2 新增）—— 从第一章就为短剧/漫剧/有声改编埋点，附三模式适配评估。

---

## 二、目录结构

```text
tomato-best-seller-novel/
├── .codebuddy-plugin/
│   └── plugin.json                     # 专家元数据（官方必填字段全齐）
├── agents/
│   └── tomato-best-seller-novel.md     # 专家系统提示词（核心大脑，v2 五大能力矩阵）
├── avatars/
│   └── expert.png                      # 512×512 PNG，≤500KB
├── skills/
│   └── tomato-best-seller-novel-knowledge-base/
│       ├── SKILL.md                    # 知识库资源地图与使用纪律
│       ├── changelog.md                # 版本变更日志（v1.0.0 → v2.0.0）
│       ├── .evolution_state            # 月度进化状态（口径 / 层级 / 计数）
│       ├── references/                 # 48 份知识文件（2026-09 口径，七大组）
│       └── scripts/                    # 22 个纯标准库脚本
└── README.md                           # 本文件
```

---

## 三、知识库速览

### references（48 份，七大组）

| 组 | 主题 | 文件编号 |
|---|---|---|
| A | 平台机制与榜单元规则 | 01–04 |
| B | 爆款基因与选题包装 | 05–09 |
| C | 开篇与正文工艺 | 10–15 |
| D | 结构与长篇续航 | 16–19 |
| E | 质量与工业化 | 20–23 |
| F | 运营与合规 | 24–26 |
| **G** | **2026-09 新政与变现深水区**（v2 新增） | **27–48** |

**G 组六个子块**：

- **G1 · 2026-09 政策新规深解**（27–31）：福利焕新逐条拆解 / 完本签约模式 / 品质臻选奖 / 全勤三阶段精算 / 星火星燃最大化
- **G2 · 数据化运营与变现精算**（32–35）：九指标漏斗 / eCPM 应对 / 读者画像 / 收益精算模型
- **G3 · 精品化与 IP 变现**（36–38）：短剧工业化 / 漫剧有声 / 版权分账与百万 IP 护航
- **G4 · AI 合规与原创性**（39–41）：检测维度与反检测 / 反洗稿与证据链 / AI 协作三环模型
- **G5 · 进阶工艺**（42–45）：前 200 字公式库 / 多线程伏笔 / 情绪价值代入感 / 爽点密度控制器
- **G6 · 赛道深挖与实时案例**（46–48）：都市高武 / 悬疑规则怪谈 / 巅峰榜 TOP30 拆书库

### scripts（22 个，纯标准库，零第三方依赖）

| 分类 | 脚本 |
|---|---|
| **增强联网与进化** | `live_research.py`（真·HTTP 抓取）、`evolution_fetcher.py`（八路检索设计）、`monthly_evolution.py` |
| 质量与诊断 | `quality_selfcheck.py`、`rhythm_analyzer.py`、`ai_flavor_remover.py`、**`hook_density.py`**、**`datalab.py`**、**`consistency_ledger.py`** |
| 选题与创作 | `bestseller_fingerprint.py`、**`track_radar.py`**、**`reader_persona.py`**、`topic_score.py`、`title_maker.py`、`hook_generator.py`、`outline_builder.py`、**`chapter_forge.py`**、**`ip_adaptation.py`** |
| 测算与运营 | `serial_scheduler.py`、`income_simulator.py`、`novel_metrics.py` |
| 交付 | `md_exporter.py` |

> 加粗为 v2.0.0 新增。全部脚本用 `--help` 查看参数；`md_exporter.py` 可将 Markdown 一键导出为 **docx / html / txt**。

---

## 四、增强联网搜索能力（v2 新增）

```bash
# 1) 探测直连能力
python scripts/live_research.py --sniff

# 2) 真实抓取指定信源（落盘情报卡）
python scripts/live_research.py --fetch "https://fanqienovel.com/writer/zone" --tag policy

# 3) 批量抓取内置信源
python scripts/live_research.py --crawl --tag trending --limit 5

# 4) 生成八路检索关键词矩阵（交给宿主 Agent 的 WebSearch 执行）
python scripts/live_research.py --keywords --month 2026-10

# 5) 时效判定
python scripts/live_research.py --freshness
```

- **零联网可降级**：抓取失败自动生成离线情报卡骨架，交由宿主 Agent 的 WebSearch 补充；
- **只读抓取**公开页面，不提交任何用户数据，不硬编码任何密钥；
- 抓到的情报用 `evolution_fetcher.py --record` 落账，驱动月度进化。

---

## 五、月度自动进化（八路核验）

- **节奏**：每月 1 号 0:00–1:00 触发；
- **八路**：政策 / 平台 / 赛道 / 算法 / 方法论 / 收益 / IP / 合规（共 30 条检索词）；
- **十二项高变动核验**：全勤门槛 / 星火星燃档位 / 品质臻选 / 完本周期 / 扬帆成就奖 / 推荐评估节点 / 数据红线 / eCPM / 巅峰榜 / AI 治理 / 短剧漫剧激励 / IP 护航档位；
- **命令链**：
  ```bash
  python scripts/monthly_evolution.py --check --report 进化报告.md
  python scripts/live_research.py --keywords --month <YYYY-MM>
  # （联网核验后更新 references/）
  python scripts/monthly_evolution.py --touch
  ```
- **进化硬指标**：每次进化必须让输出能力提升至少一个层级（层级上限 L9），禁止仅做文字润色。

---

## 六、上传到 WorkBuddy 开放平台

1. 将本目录打包为 zip（顶层为单一目录 `tomato-best-seller-novel/`）；
2. 登录 **open.workbuddy.cn** → 注册入驻 → 资质认证；
3. 创建专家业务 → 上传专家包 → 完善基础信息与能力配置；
4. 测试环境调试 → 提交审核（实操口径约 7 个工作日）；
5. 审核通过后发布上线，客户端【专家】→ 专家市场即可召唤。

若 zip 解析失败，请对照官方目录结构自查（`plugin.json` 可解析、`agents/` 路径存在、头像 512×512 且 ≤500KB）。

---

## 七、召唤示例

- 「我要写一部都市脑洞，主角是个外卖员，**先帮我算一下命中率**，再做选题定位和黄金三章。」
- 「帮我拆一下最近榜上的规则怪谈，输出七维基因指纹和移植方案。」
- 「帮我搭一部豪门虐恋的完整分卷分章大纲，带四大台账。」
- 「我这本追读率掉了，**做一次九指标诊断**并给 30 天救书计划。」
- 「帮我续写第 47 章，然后跑一次节奏、钩子密度和去 AI 味质检。」
- 「**我这本适合改编短剧吗？** 给我三模式适配评估和埋点改写。」
- 「番茄 10 月的新全勤规则我该怎么应对？帮我算一下每月要写多少字。」

---

## 八、合规说明

- 知识库内容为创作方法论，**不含任何他人作品文字**；
- 涉及收益、签约、版权的输出均附免责提示，不构成收益承诺或法律意见；
- 内容创作遵守平台治理红线：不涉政、不涉性（**涉及未成年人的内容零容忍**）、不炫罪、不侵权；
- **AI 使用遵循"三环模型"**：核心人设/冲突/情绪爆点必须人工主导，AI 仅作辅助。

---

*资源库口径：2026-09 ｜ 平台规则与金额以官方当月公告为准。*
