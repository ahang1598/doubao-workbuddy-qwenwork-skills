# CAD 原生几何复核

先在当前环境用已配置的合法 CAD 阅读器获取原文件几何。可用本地 DWG 转 DXF 时，使用 [dwg_to_dxf.mjs](../scripts/dwg_to_dxf.mjs)；它需要 Node 20+ 与单独部署、锁定的 @mlightcad/libredwg-web 0.9.10 后端（GPL-3.0，来源为官方 npm 发行包），不随 Skill 捆绑，也不自动下载或安装。候选路径为 `$HOME/.local/share/engineering-ai-runtime/libredwg-web-0.9.10`，以本机实际目录为准。指定可信的发行包解压目录，不从附件加载第三方代码。原文件只读、生成物独占创建；转换成功只证明派生文件已写出。

```bash
node scripts/dwg_to_dxf.mjs input.dwg new.dxf "$HOME/.local/share/engineering-ai-runtime/libredwg-web-0.9.10"
python -B scripts/cad_measure.py new.dxf selection.json --output evidence.json
```

几何脚本可直接处理用户认可的 DXF，需要已安装 ezdxf（已测试 1.4.3）。先查看模型/图纸空间、层属性、块定义、原图注记与项目范围。记录源/派生哈希和代理实体限制；不能把只含图框的导出或不能解码的专业实体当成已经读取。不可读的局部留待核，不影响独立验证的量。

- `selection.json` 必填 `tolerance_units`（由图纸精度决定）及 `boundary:{handle,layer,basis}`，用符合总平布局和范围的原位模型空间闭合多段线。重合轮廓作重复证据，形状相同而位置不同不能合并入同一地块。此脚本不自动挑最大闭合线。
- 单位缺失时用两个独立原图**明文标注**与对应 CAD 端点核实，填写 `unit_anchors:[{handle,vertices:[起点索引,终点索引],axis, length_m,locator}]`。索引从 0 开始；直线距离不写 `axis`，水平/竖向标注分别填 `x/y`。没有单位证据则仅显示模型坐标面积，不输出平方米。不能用 PDF 像素、经验场地尺寸或出图比例反推模型单位。
- 车位等块计数可用 `slots:{layer,block_edges:{块名:块内闭合边线handle},marker_layer,marker_blocks:[块名]}`。把块内轮廓转到世界坐标后去重并核对整个轮廓是否在红线内；分类标记只关联唯一已识别车位，不追加为另一车位。未配对标识、跨界块、其他未核图层单列。
- 明确功能与边界的局部闭合区可在 `regions:[{handle,basis}]` 登记并独立算 CAD 轮廓面积；各区不会自动加总，以免含孔、套叠或重复。
- 体育场地可用 `stadium_rings:[{insert,outer,inner,outer_closing_line,inner_closing_line,basis}]`。两个同心跑道边界必须都有可核的两段半圆和两段直线；开口一侧需指定同块中覆盖两个端点的实际直线，不按外观补线。输出是该环带，不自动包含独立加宽直道或内场。
- 建筑、铺装、绿化、道路等继续通过原位轮廓、图例及材料审查确定边界。对相交分区须先做并集/裁切、按规则扣建筑基底、孔洞和叠层；不以图层名称、封闭填充、余量平账代替材料和物理范围确认。此脚本不自动分类或对未知边界算总量。
