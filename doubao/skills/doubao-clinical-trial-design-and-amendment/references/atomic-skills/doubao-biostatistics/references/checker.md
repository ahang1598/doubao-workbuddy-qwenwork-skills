# 本地检查器

`scripts/audit_checks.py`仅依赖Python 3标准库，不联网、不改输入文件。只接受显式输入，不推测研究参数。退出码：0为已提供检查未发现矛盾，1为发现矛盾，2为输入或读取失败。PASS不代表研究方案正确。

复制下面需要的段落到任务目录的JSON；删去无关段落即可。不得用示例值代替真实研究参数。

```json
{
  "sample_size": {
    "analyzable_per_arm": 31,
    "dropout_fraction": 0.15,
    "arms": 3,
    "planned_total": 108
  },
  "anova": {
    "means": [72, 60, 48],
    "common_sd": 22,
    "reported_f": 0.315
  },
  "window": {
    "interval_days": [179, 180, 729, 730],
    "minimum_days": 730,
    "claimed_indices": [0, 3]
  },
  "noninferiority": {
    "ci": null,
    "margin": -0.1,
    "direction": "lower_above",
    "claim_established": true
  },
  "pk_sampling": {
    "half_life_days": 28,
    "claimed_minimum_multiples": 5,
    "sampling_days": 60
  }
}
```

- sample_size仅等分配、共同损耗率，校验最低人数及整组分配；不支持集群、不等比例、区组扩充或初始样本量推导。
- anova仅等组权重和共同SD，核对Cohen f，容许0.0005的绝对舍入差；不计算power。
- window核对`interval>=minimum`，claimed_indices是从0开始的位置；不支持复杂接种规则或缺失值推断。
- noninferiority仅核对“已成立”声明是否满足给定严格区间判据，lower_above或upper_below需按估计量方向选择；不验证置信水平、方法、界值依据或分析集。边界相等不算严格满足。
- pk_sampling只校验声称覆盖倍数的乘法，不判断临床上应采样多久。

CSV profile输出hash、表头、重复列、行数、结构异常行数及空值数，不输出患者单元格。编码由调用者显式选择；仅CSV，不解析Excel。

运行脚本测试：

```bash
python3 -m unittest discover -s scripts -p 'test_*.py' -v
```
