# 运动鞋性能分析与选购顾问 · SkillHub 上架物料

## 1. 基础信息

- **slug（手填，提交后不可改）**：`sports-shoes-advisor`
- **name**：运动鞋性能分析与选购顾问
- **version**：1.0.1
- **author**：Biofarm Jay
- **license**：MIT
- **category**：生活 / 消费决策 / 运动
- **tags**：`shopping, sports, footwear, buying-guide, performance-analysis, running, basketball, hiking`

## 2. 简介文案（用于上架页面的简短介绍）

> 客观、真实、不夸大的运动鞋性能分析与选购顾问。覆盖篮球、综训、登山徒步、慢跑、越野跑、羽毛球、网球、乒乓球 8 类鞋款，支持反向推荐、横向对比、单款评测、品类科普 4 种使用模式。所有评分均标注数据来源等级与查询日期，禁用夸大与绝对化用词，不使用 AI 生成鞋款图，输出交互式 HTML / Markdown / 可打印 PDF 报告。

## 3. 打包规范（红线，复用前一个技能踩坑后的硬规范）

**打包前自检（每一项必须打勾）**

1. [ ] ZIP 包内**仅含纯文本**（.md / .py / .json / .yaml / .txt），**禁止任何二进制文件**（.png / .jpg / .gif / .pdf / .zip 等）
2. [ ] **SKILL.md 直接位于 zip 根目录**，不可嵌套子文件夹
3. [ ] references/、scripts/ 为 SKILL.md 的同级子目录
4. [ ] assets/icon-512.png **不进 zip**，在发布表单「图标」字段单独上传
5. [ ] SKILL.md 的 frontmatter **不包含**指向 PNG 的 `icon` 字段
6. [ ] 所有 scripts/*.py 已在托管 Python 3.13.12 实跑验证（含 `render_charts.py --demo` 与 `audit_report.py`）
7. [ ] README 与说明不写「请先安装 X 依赖」——本技能零第三方 Python 依赖

**打包命令示例**（在 Windows PowerShell 或 Git Bash 中）

```bash
# 关键：进入技能目录后再打包，使 SKILL.md 直接位于 zip 根目录（不套外层文件夹）
# 排除 assets/、SKILL_PUBLISH.md、隐藏目录；仅保留 SKILL.md + references/ + scripts/

# 用 Git Bash（zip 需在 PATH）：
cd .workbuddy/skills/sports-shoes-advisor
zip -r ../../sports-shoes-advisor.zip SKILL.md references scripts -x '*/__pycache__/*'

# 或用 Python 标准库（最可控，无外部依赖）：
python - <<'PY'
import os, zipfile
skill = r'D:/Bulid Skills/.workbuddy/skills/sports-shoes-advisor'
out   = r'D:/Bulid Skills/sports-shoes-advisor.zip'
items = ['SKILL.md']
for d in ('references','scripts'):
    for root,_,fnames in os.walk(os.path.join(skill,d)):
        for fn in fnames:
            if os.path.splitext(fn)[1].lower() in ('.md','.py','.json','.yaml','.yml','.txt'):
                items.append(os.path.relpath(os.path.join(root,fn), skill))
items.sort()
with zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED) as z:
    for it in items: z.write(os.path.join(skill,it), it)
print('条目数', len(items), '| 大小', os.path.getsize(out), '字节')
PY
```

**解压后目录结构应严格为（SKILL.md 直接位于 zip 根目录，不套外层文件夹）**：

```
zip 根/
├── SKILL.md
├── references/
│   ├── anti-hype-rules.md
│   ├── biomechanics.md
│   ├── brand-tech-glossary.md
│   ├── foot-fitting.md
│   ├── scoring-system.md
│   └── sources.md
└── scripts/
    ├── audit_report.py
    ├── html_to_pdf.py
    └── render_charts.py
```

## 4. 图标设计提示（仅供后续设计用，当前不强制生成）

- 尺寸 512×512 PNG，纯色背景或透明
- 极简：一只鞋侧视轮廓 + 跑道或波形线，无文字、无品牌 Logo
- 配色与本技能主色（蓝 #2563eb）呼应即可
- 在上架页面的「图标」字段上传

## 5. 权限与依赖声明

- **网络访问**：需要联网检索（WebSearch / WebFetch）以取最新规格与评测
- **本地依赖**：零（三个脚本均仅用 Python 标准库）
- **外部命令**：仅 PDF 转换时调用 Edge / Chrome headless（已实测 win32 默认可探测）
- **数据存储**：不保存用户隐私数据，所有报告由用户自行管理
- **商业关系**：无。本技能不推荐任何特定电商、不接受品牌赞助、不放联盟链接

## 6. 合规与风险声明

- 涉及脚型、足弓、运动损伤的输出为穿着适配参考，**非医疗建议**；如用户有持续疼痛或既往伤病，建议咨询足踝专科或运动医学医师
- 全部评测结论与价格带「查询日期」字段，型号迭代与价格波动频繁，请以实际页面为准
- 标注为「模型推断」的内容为基于公开资料的推演，非实测数据
- 港澳台地名一律标「中国香港 / 中国台湾 / 中国澳门」

## 7. 触发词与使用示例（用于上架页面的「使用方法」字段）

**触发词**：
- 选鞋 / 求推荐 / 这双值不值 / 帮我对比
- 球鞋 / 跑鞋 / 篮球鞋 / 登山鞋 / 羽毛球鞋 / 网球鞋 / 乒乓球鞋 / 越野跑
- 脚宽 / 扁平足 / 500 块以内 / 室内木地板

**示例 1（反向推荐）**：
> 用户："每周打 3 次羽毛球，室内木地板，脚宽有点扁平足，预算 500 内有什么可选？"
> → 模式 A：按脚型矩阵锁定宽楦 + 按羽球力学锁抗扭权重 + 联网取在售型号 + 排序说明理由 + 给「不适合谁」

**示例 2（横向对比）**：
> 用户："HOKA Speedgoat 5、Salomon Speedcross 6、Merrell Moab 3 三双越野跑鞋差在哪？"
> → 模式 B：统一品类与权重，逐款打分，出雷达 + 条形 + 价格，结论分场景

**示例 3（品类科普）**：
> 用户："第一次买登山鞋，怎么选？"
> → 模式 D：讲轻装/重装/技术攀登差异、防水与透气权衡、避坑指南，不涉具体型号

## 8. 反馈与更新

- v1.0.0（2026-08-21）首发，覆盖 8 品类、4 模式、零第三方依赖
- v1.0.1（2026-08-26）在报告中新增独立「材料与科技拆解」节（中底/抗扭/鞋面/外底/防水五部位的特殊科技与材质，对照词典给出真实结构含义），四种使用模式均接上；SKILL.md 版本随之升至 1.0.1
- v1.1 计划：足球鞋 / 板鞋品类、PDF 更优排版、更多语言信源
- bug 反馈与改进建议：联系作者 Biofarm Jay
