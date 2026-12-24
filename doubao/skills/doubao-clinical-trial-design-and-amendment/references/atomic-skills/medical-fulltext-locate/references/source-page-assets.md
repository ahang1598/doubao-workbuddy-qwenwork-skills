# 原页与表图素材交接

仅在任务要求引用或插入原图/原表时执行。沿用来源编号，先确认同篇文章、版本及目标图表；记录实际物理页、可得的印刷页、图表编号/图注、读取范围和取得状态。链接已定位、PDF已下载、原页已取得、图表已视觉核对是不同状态。按来源许可及本次授权使用，不以相似研究或生成示意图填补原图。

已取得本地PDF时，可在本Skill目录运行离线工具：

```bash
python3 scripts/collect_source_pages.py collect --source /absolute/source.pdf --source-id S1 --pages 2,4-5 --out-dir /absolute/new-assets
python3 scripts/collect_source_pages.py verify --manifest /absolute/new-assets/manifest.json
python3 scripts/collect_source_pages.py verify --manifest /absolute/new-assets/manifest.json --document /absolute/final.docx --asset-id S1-p0002
```

依赖环境已有的Poppler `pdfinfo/pdftoppm`；缺失时使用环境已授权的PDF阅读/导出能力，不自动安装或联网。每次最多25页、72–300 DPI，输出目录必须新建；中途失败保留现场，不能将残留PNG视为成功。manifest只在本次完整成功后生成。

该工具生成保留上下文的整页PNG（`source_page_render`），不是提取出版方嵌入图像的原始字节。视觉核对图注、轴、单位、脚注、可读性及来源版本后再使用；记录实际核对结果，不能因SHA相符自动标成内容已核。需要裁切时保留整页和关联来源，核对关键上下文没有丢失。

交回主流程：来源身份/版本、源PDF及SHA、原页素材路径及SHA、页码、实际确认的图表编号/图注和取得/核对状态。证据提取沿用同一来源与素材ID。主流程负责把实际图片/表格插入目标文档并核对图题、引用和排版；内部manifest不是额外正式交付物。

DOCX验证只检查`word/document.xml`正文绘图实际引用的图片关系及相同字节，不接受只藏在media目录的孤立图片。它不证明图片在页面可见、图注正确或语义支持。文档工具压缩/转换图片导致字节变化时，保留原素材，用实际渲染页视觉核对并记录对应，不能改SHA让检查通过。其他成品格式用该格式的实际回读与视觉核验，不伪称本工具已支持。
