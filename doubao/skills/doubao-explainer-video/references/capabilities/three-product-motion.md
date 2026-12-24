# 可选能力：Three.js 产品与角色动效

仅在已经选定 Three.js，且任务需要程序化产品场景、角色受力动作、相机编排、接触阴影或景深/运动模糊时读取。能力 ID 为 `three-product-motion`，只配合 `three`。基础 Three.js 与其他路线不加载它；选择本能力也不表示每片都要角色、Dock、相同故事或相同画风。

## 只初始化选中的能力

`CODE_VIDEO_SKILL` 指向本次实际发布根，`PROJECT` 是新的任务工程目录：

```sh
python3 "$CODE_VIDEO_SKILL/scripts/audit_install.py" --backend three --capability three-product-motion --expected-release code-video-20261113-r20
python3 "$CODE_VIDEO_SKILL/scripts/init_backend.py" --backend three --capability three-product-motion --output "$PROJECT" --purpose showcase --expected-release code-video-20261113-r20
```

上例用于展示片，独立交付要求为真实配乐；讲解产品机制时改用 `--purpose explanation`，要求固定旁白和同步字幕。审计只核对基础 Three.js、共享运行时和选中能力。初始化先复制基础工程，再用能力包覆盖 `src/scene.js`、`video-config.json`，加入 `product-motion.json`、三个模块、测试和 `PRODUCT_MOTION.md`。不安装、不渲染，不复制其他能力；缺少能力文件是部署问题，不能悄悄改用基础几何样例。

进入工程后按其 README 准备所选依赖；已有兼容依赖直接复用，本能力不在基础 Three.js 工程上新增依赖。`backend-project.json` 记录 capability，后续 check/run 可从它推断。使用实际浏览器，按本次计划选一个有效帧区间：

```sh
python3 "$CODE_VIDEO_SKILL/scripts/run_backend.py" --backend three --project "$PROJECT" --expected-release code-video-20261113-r20 --frames "$CODE_VIDEO_FRAMES"
```

`CODE_VIDEO_FRAMES` 是本次时间线中例如 `30-84` 这样的整数闭区间，不能不核对就照抄示例帧号。回执记录当前产品配置及模块摘要；正常修改场景和数据不会因为不等于演示源码而失败。

## 三个独立模块

| 模块 | 已有接口与边界 |
| --- | --- |
| `assets.mjs` | `createDock/createPanel/createTile/createButton/createToast/createActor` 构造程序几何、通用图标和 Canvas 纹理；角色以 Group 枢轴、手脚和眼睛接收绝对姿态。不是品牌模型、蒙皮或通用人物动作库 |
| `motion.mjs` | `sampleJump` 提供预备、腾空、接触与回弹，`impactPulse` 提供受力脉冲，`sampleCamera` 插值位置、目标、FOV 与焦点；时间单位为秒，可重复和乱序求值 |
| `effects.mjs` | `resolveEffects` 选择质量参数，灯光与接触阴影辅助造型；`createProductPipeline` 结合景深、子帧采样和线性光累积，回调需支持小数帧 |

各模块可独立取用。`evaluateStory`、`STORY_TIMING` 和示例场景是带六个 Dock 落点的参考编排，其内部基准为 20 秒；它不是新片时长、故事或外观规范。新任务按自己的对象、动作和音乐编排，可直接使用通用 motion 函数；只改 `duration` 会整体缩放旧编排，不会自动设计新叙事。

`product-motion.json` 保存示例文案、角色颜色与 effects 参数；改造型、对象数量、场景关系或镜头逻辑时修改对应模块/场景，不能只换标题就宣称完成视觉重做。需要精准呈现真实产品时使用用户提供或核验的模型、尺寸、图片和材质；本包没有内置 GLTF 加载流程，不用通用程序几何冒充精确产品。

## 先验证有意义的动作

首个短检查应覆盖本次重要动作的预备、起跳、接触及回弹，并看接触前后一两帧：脚底/物体底部是否贴合承接面、是否穿透或悬空、接收物是否同步受力、阴影与镜头是否连贯。然后检查实际纹理、中文、遮挡、景深焦点及运动模糊；一个立方体能出帧不代表这些效果通过。

`preview/balanced/high` 是采样、景深和阴影参数组合，不是美术质量承诺。按需求显式调整，并查看 `diagnostics()` 的实际生效参数。单元测试验证数值与接口，不能替代目标云电脑的真实出帧和动态检查。

声音继续按[声音设计](../code-video-sound-design.md)：非讲解产品展示与角色动效由模型自主选匹配画面的律动音乐，不加载 voice-profiles；讲解段固定使用包内豆包参考音色，不另选其他旁白声音。无声画面通过[公共合成](../code-video-multi-backend.md)接入实际音轨，不能把内部无声检查当配乐成片。
