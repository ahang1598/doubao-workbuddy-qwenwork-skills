# 页面图像核验

渲染PDF、完整页图、裁图和图像清单属于内部核验材料，不因执行本流程就附给用户。最终仍按[交付规则](delivery.md)只交约定的正式成品；用户明确要求看图或取证附件时再交对应材料。

用于标签符号、扫描字形、标点、复杂表格/图注、高亮和版式影响判断时。文字足够的普通段落无需全部截图。

1. 从原PDF生成相关页清晰PNG，保留完整页和物理页号。小图形/网址不清时再裁局部放大图，记录所属页和裁剪范围。图片名称不加入答案或缺陷结论。
2. 用当前宿主真正提供的图片读取/视觉工具查看图片。豆包如有本地图片读取入口则调用；如由平台传附件，原PDF与页面图向两组提供相同材料。若只有云端文字、没有图片入口，记录缺口，不假装已看图。随包脚本只生成图片，不调用模型、不上传、不控制桌面。
3. 先记看到了什么，再对照依据判断。数值不同不等于已证明谁错；OCR未识别不等于原图没有。关键误读结合完整页和放大图复核。
4. 同一台账登记来源、页码、区域、读取方法和观察。实际查看后才将view_status改为viewed；生成图片、链接可访问或哈希相同仅证明文件身份。

PDF可用随包脚本（需Poppler，裁图需Pillow）：

```bash
python3 scripts/render_review_pages.py original.pdf --source-id S1 --pages 1,3-4 --out-dir work/S1-pages
python3 scripts/render_review_pages.py original.pdf --source-id S1 --pages 1 --region 0.5,0.5,1,1 --out-dir work/S1-detail
```

region是原页左上原点的归一化范围x0,y0,x1,y1。输出完整页、可选局部图和原件/图片SHA256清单；不覆盖已有目录。Word先用文档工具导出PDF，记录Word→PDF关系和版本，不能把抽取段落号当实页。没有渲染工具时使用宿主可用能力；浏览器/桌面仍须本次授权。

`visuals`每张图记录id、source_id、page、region、image_path、sha256、view_status（not_viewed/viewed/failed）、method、observation；局部图以derived_from关联整页。脚本输出not_viewed，不自行升级状态。

依赖图像的发现标记visual_basis_required为true并关联visual_ids；未查看图片时不能列已证实缺陷。看过像素不保证识别正确。

自动评分需要它自己的图像读取证据，不能凭回答自述或预设考点代替原图。评分器只有文字时，相关考点保留无法判断，不按模型缺陷扣分。
