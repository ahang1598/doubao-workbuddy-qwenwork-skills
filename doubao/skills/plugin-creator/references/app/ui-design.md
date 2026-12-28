# 界面设计与验收

用于 Page / Widget 的新建和视觉调整。

## 信息与布局

Page 承载完整任务，Widget 提供对话中的摘要、选择或轻操作；不要把整页内容缩小塞进卡片。

| 实现任务 | 按需读取 |
| --- | --- |
| 页面布局、安全区、固定区 | [组件开发](https://open.doubao.com/document/plugin-docs-center/build/interface-development/overview.md)、[布局规则](https://open.doubao.com/document/plugin-docs-center/build/client-framework/styling.md) |
| 按钮文案、样式与事件 | [交互组件](https://open.doubao.com/document/plugin-docs-center/reference/components/form/button.md)；以项目依赖版本的 Props 为准 |
| 滚动与列表 | [滚动组件](https://open.doubao.com/document/plugin-docs-center/reference/components/view-container/scroll-view.md)；视口需有限高度，`min-height` 不能替代，`height: 100%` 需有效父高度 |
| Widget 选型、字段、扩展槽位 | [卡片模板与 Props](https://open.doubao.com/document/plugin-docs-center/build/interface-development/widget.md) |
| Lynx 样式与 Web 差异 | [Lynx 索引](https://open.doubao.com/document/plugin-docs-center/build/client-framework/styling.md) |

Widget 的外壳、header、footer 与槽位约束以模板专项为唯一依据；自定义业务内容的样式限定作用范围，避免共享选择器覆盖模板。模板无法表达时说明具体限制，再选择业务取舍。

包内图片按模板资源约定静态导入，远端地址需在运行环境可访问，处理加载失败。正常、加载、空态和错误状态都保留业务含义；未知数据不按零值展示，开发夹具不冒充正式结果。Page 与 Widget 的业务对象、名称、状态和单位一致。

## 实际渲染验收

在本次目标模拟器或客户端查看实际界面。Web 模拟器按[本地调试与预览](app-development.md#本地调试)查看截图、视口、日志和元素边界。真机上若发现间距或尺寸异常，按[定位真机布局偏差](single-page-verification.md#定位真机布局偏差)核对当前会话的盒模型。设计稿、HTML 仿制图、编译成功不代替应用实际效果。

| 检查 | 通过依据 |
| --- | --- |
| 内容与重点 | 主要结果与操作清楚，按钮文案可见、未裁切，点击反馈与动态状态正确 |
| 数据边界 | 使用本项目长标题、大数值、多记录及空/错数据检查换行、截断与列表高度 |
| 容器与滚动 | 在目标宽度检查重叠与溢出；多屏内容到底可见最后一项，再返回顶部；新增内容后复查，固定区、胶囊、安全区和键盘不遮挡操作 |
| 模板与链路 | Widget 符合模板边界；包含 Page 时按 [实现与验证](app-development.md#实现与验证) 走通同一对象的卡片、导航和页面操作 |

源码已改而效果不变时，先确认运行态资源和样式生效，必要时刷新并重载；不要在旧资源上继续叠加样式。缺少浏览器或设备时记录具体未验证项。
