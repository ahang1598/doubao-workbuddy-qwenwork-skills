# 青橙知识点速查 - 参考说明

## 数据概览（v2.1）

- **知识点总数**：10367（主库 UKS v2.10 共 9960 知识点，消费端按学科拆分导出为 10367 节点）
- **学科文件数**：29
- **四维图谱字段**：课标依据 / 核心素养 / 方法参考 / 先修路径 全量覆盖
- **前置关系**：0环依赖
- **数据版本**：UKS v2.10

## 文件结构

| 文件 | 说明 |
|---|---|
| subject_index.json.gz | 学科索引（29个学科基本信息） |
| subject_*.json.gz | 各学科独立知识点文件（UKS v2.10 拆分导出） |

## 四维知识点字段说明

| 字段 | 类型 | 说明 |
|---|---|---|
| uks_id / id | string | UKS 六段编码主键（如 UKS-SCI-JH-WL-GD-0007） |
| name | string | 知识点名称 |
| subject | string | 所属学科（消费端命名，如 初中物理 / 小学英语） |
| stage | string | 学段（小学/初中/高中） |
| domain / subdomain | string | 知识领域/子领域 |
| level | int | 层级 |
| parent_id | string/null | 父知识点ID |
| prerequisites | string[] | 前置知识点ID列表（先修路径） |
| applicable_versions | array | 适用教材版本及年级（教材挂接） |
| description | string | 知识点描述 |
| difficulty | int | 难度等级（1-5） |
| curriculum_alignment | dict | **课标对标**：{aligned_kb_subject, anchor_level} |
| core_literacy | dict | **核心素养**：{dimensions[], primary} |
| method_refs | array | **方法参考**：[{module, methods[]}]，关联 study-methods-lookup 方法库 |
| exam_info | dict | 高频考点：{common_question_types, is_core_exam_point, ...} |
| first_grade / reinforce_grades | string/list | 适用/强化年级 |
| source | string | 数据来源（UKS v2.10） |

## 消费端学科命名（25 → 29）

v2.0 将粗学科（物理/化学/生物/地理/英语）按学段拆分为细化文件，并新增小学语文/小学音乐/小学美术/小学体育与健康，共 29 学科：

- 物理→初中物理/高中物理；化学、生物、地理同理拆分
- 英语→小学英语/初中英语/高中英语
- 高中政治→高中思想政治
- 小学科学/小学数学/初中数学/高中数学/信息科技/科技通识等直接对应
- 新增：小学语文/小学音乐/小学美术/小学体育与健康

## 查询能力

`scripts/kb_query.py` 支持 `--detail` 输出五个增强板块：📍课标依据、🧭核心素养、🛠方法参考、🔗前置知识、📈高频考点。