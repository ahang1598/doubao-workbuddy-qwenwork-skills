# 模板文件

本目录存放输出格式模板与要素映射资产。

---

## 目录结构

```
templates/
├── element-based/              # 要素式答辩状模板（法〔2025〕82号）
│   ├── field-mapping.json      # 通用要素-分析结果映射规则
│   └── case-types/             # 案由要素表
│       ├── contract-dispute.json   # 合同纠纷
│       ├── tort-dispute.json       # 侵权纠纷
│       ├── labor-dispute.json      # 劳动争议
│       ├── loan-dispute.json       # 民间借贷
│       ├── property-service.json   # 物业合同
│       └── traffic-accident.json   # 交通事故
```

---

## 要素式答辩状说明

### 依据

法〔2025〕82号（最高人民法院、司法部、中华全国律师协会2025年5月28日印发，2025年7月14日起全面推广使用），两批共67类示范文本，覆盖刑事自诉、民事、商事、知识产权、海事、行政、环境资源、国家赔偿、执行9个领域；原法〔2024〕46号试行文本同时废止。本技能只对其中的民事、商事类案由做要素映射。

### 使用方式

通过输入参数 `output_format=element-based` 或 `output_format=both` 触发。

### 架构

分析层（Phase 1-3）与渲染层（Phase 4）分离。要素式输出仅影响渲染步骤，分析深度完全相同。

### 案由覆盖

初期支持6类高频案由，其余案由自动回退到传统式并提示：

| 案由 | 映射文件 | 状态 |
|------|----------|------|
| 合同纠纷 | contract-dispute.json | 已支持 |
| 侵权纠纷 | tort-dispute.json | 已支持 |
| 劳动争议 | labor-dispute.json | 已支持 |
| 民间借贷 | loan-dispute.json | 已支持 |
| 物业合同 | property-service.json | 已支持 |
| 交通事故 | traffic-accident.json | 已支持 |

### 扩展方式

新增案由要素表：

1. 在 `case-types/` 目录下创建 `{case-type}.json` 文件
2. 遵循现有映射文件结构（section_1_parties / section_2_claims / section_3_facts / section_4_evidence）
3. 在 `element-based/field-mapping.json` 的 `case_type_mapping` 中注册
4. 在 `../references/input-spec.md` 的 case_type 枚举中添加要素式支持标注

---

## 传统式答辩状说明

传统式答辩状格式定义在 `../references/output-spec.md` 中，基于最高院/司法部/律协联合发布的《民事起诉状、答辩状示范文本（试行）》（2024年3月）。
