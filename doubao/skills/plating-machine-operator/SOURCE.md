# 来源与审计说明

- Skill：plating-machine-operator（电镀沉积参数复核）
- 类别：工程类
- 完整开源地址：https://github.com/wonsukchoi/domain-experts/tree/main/roles/plating-machine-operator
- 抓取日期：2026-10-19；GitHub main为可变引用，未取得commit，不宣称固定提交。
- 本次原文渠道：https://cdn.jsdelivr.net/gh/wonsukchoi/domain-experts@main/roles/plating-machine-operator/SKILL.md
- 许可原文：https://cdn.jsdelivr.net/gh/wonsukchoi/domain-experts@main/LICENSE
- 许可SHA-256：f7cb14446ec035b188d38be0c2c0ef7b2c990a17e2e4e9426f7e43b2469acae3
- 仓库Stars：21；来源 https://img.shields.io/github/stars/wonsukchoi/domain-experts.json （GitHub指标的Shields缓存，不是Skill收藏数，也不宣称GitHub实时直连值）。
- 衍生版本：20261019-normalized；不是上游原样ZIP。MIT版权及许可已保留。
- 去重范围：与用户所给名称和用途描述对照，未取得其所有原包全文，因此不宣称逐文件全量语义去重。
- 功能边界：电化学沉积制造工艺；区别于电磁器件设计、腐蚀失效调查。
- 上游成熟度：draft，未见独立工程师认证记录。

## 修改记录

- description规范化为200字符以内的单行普通标量；保留原名称与作者元数据
- 补充离线资料审查范围、输入/输出、缺项处理和真实操作确认门禁
- 新增领域适用边界说明；原始示例不作为生产参数或放行授权

## 原文文件指纹

- `SKILL.md` SHA-256 `660e818930f21ef9a34af9d94e4679bb7e73f6c2a1c296c322fbdfcb48a25750`；下载 `https://cdn.jsdelivr.net/gh/wonsukchoi/domain-experts@main/roles/plating-machine-operator/SKILL.md`
- `references/playbook.md` SHA-256 `73fb1a70ebd6721c3ee3351802d2186598340ace3e90f44bdb3628777a1810f1`；下载 `https://cdn.jsdelivr.net/gh/wonsukchoi/domain-experts@main/roles/plating-machine-operator/references/playbook.md`
- `references/red-flags.md` SHA-256 `54105f62a7053a1995cf9a92b121f0557a9de69b797c33265c9f7078ab2e0ea9`；下载 `https://cdn.jsdelivr.net/gh/wonsukchoi/domain-experts@main/roles/plating-machine-operator/references/red-flags.md`
- `references/vocabulary.md` SHA-256 `173aa285d66d9283ed5029f18299c2540cec92dc35ebedc9fec3e284486e4e62`；下载 `https://cdn.jsdelivr.net/gh/wonsukchoi/domain-experts@main/roles/plating-machine-operator/references/vocabulary.md`

## 独立审计门

| 门 | 结论与证据 |
|---|---|
| 结构及配套 | 单一根目录/唯一SKILL.md，正文相对引用的配套完整，UTF-8可读 |
| 项目及文件许可 | MIT原文已取得并随包保留；新增整理内容同按MIT提供 |
| 包及运行依赖 | 纯文本知识衍生包，工作流无需额外可执行文件/库/CLI/API/MCP；未继承原仓库CLI安装图；没有删除任何锁文件来伪造依赖许可 |
| 宿主与隔离 | 使用宿主读取Skill的既有能力；本包没有Shell/JS/CDP/凭据/网络操作，相关主动执行隔离门不适用 |
| ActionHub实测 | 未执行挂载和效果评测；不等于已验证可在ActionHub运行 |
| 挂载建议 | 静态审查范围内可供另行授权导入试用；本次没有安装、挂载或设备动作 |

工程数据、专用标准和设备均属于用户提供证据的背景，不包含仪器软件、标准全文或厂商模型。若扩展成主动控制、采集或软件求解版本，必须重新审查实际软件和运行闭包。
