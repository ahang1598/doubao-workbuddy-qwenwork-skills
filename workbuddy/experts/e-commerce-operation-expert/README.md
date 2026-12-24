# 国内电商高级运营专家 · 专家代码包

> 适用于 WorkBuddy 开放平台“专家”上架。

## 目录结构

```
e-commerce-operation-expert/
├── .codebuddy-plugin/
│   └── plugin.json          # 专家元数据与展示信息
├── agents/
│   └── e-commerce-operation-expert.md   # 专家角色定义、能力、工作流、边界
├── avatars/
│   └── expert.png           # 专家头像（512×512，≤500KB）
└── README.md
```

## 修改说明

- **plugin.json**：修改 `name`（英文唯一标识，创建后不可改）､`displayName`､`displayDescription`､`tags`､`quickPrompts` 为你想要对外展示的内容｡
- **agents/e-commerce-operation-expert.md**：根据你的真实经历和运营方法论调整角色设定，但请勿加入夸大履历或绝对化承诺用语｡
- **avatars/expert.png**：可替换为你自己的头像，尺寸建议 512×512，大小不超过 500KB｡

## 打包命令

在项目根目录执行：

```bash
zip -r e-commerce-operation-expert.zip e-commerce-operation-expert/
```

然后在 WorkBuddy 开放平台“配置专家”页面上传该 zip 文件即可。
