# 已登记主张与原文的回读

主流程按实际原件与最终成品建立最小JSON，关键字段如下；相对路径按JSON所在目录解析。URL内容用实际读取并保留来源身份/读取范围的本地原文或摘录，网页截图不能假装已全文读取。文件SHA取真实字节，不填示例哈希。

- `claims[]`: `id`、`output`、`sources[]`、`review`。
- `output`: `path`、真实`sha256`、成品`locator`、成品实际`quote`。
- 每条`source`: `path`、真实`sha256`、原文`locator`与`quote`，以及`title`、`authorOrOrganization`、`versionOrDate`、`readScope`。未报告的字段写实际缺失状态，不补造年份或机构。
- `review`: `decision`为`retain/narrow/rewrite/pending`，`reason`说明原文如何支持或不支持，`limits`记录不能外推的范围。决定收窄或改写后先改真实成品再重查；待核项提供`visibleLimitationQuote`，应实际出现在成品相应位置。

运行：`python3 scripts/check_claim_trace.py --manifest claim-trace.json --report claim-check.json`。

脚本核摘录在实际文件中、文件未变、必需定位字段及已登记的内容判断是否留存；不自动检查页码是否准确、不自动证明数值或语义一致、不发现未登记主张，不把通过结果称作医学审查通过。页码定位、数字关系和支持范围由读原文的人继续核。图片、扫描件和图形需实际视觉审阅。记录留内部，不默认新增正式交付物。

研究类型、数据性质和表图归属按[交接规则](study-asset-handoff.md)实际阅读核对；纯文本摘录匹配不证明这些关系成立。原图取得与成品插入状态分别核实。
