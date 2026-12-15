# 自定义业务账号登录

适用于已有业务账号系统的豆包小程序插件。直接使用当前豆包账号时，沿用[豆包账号登录示例](../doubao-account-auth/README.md)。

登录页调用 `login()`，将 `login_code`、AppID 和业务凭证交给业务认证服务。服务校验业务凭证，用豆包 `get_openid` 核对身份，将豆包用户、业务账号和 Supabase 用户关联，再签发短期一次性 developer code。登录页通过 `postLoginResult` 回传该 code。

按[工程接入](../../../references/platforms/volcengine-supabase/app-plugin-login.md#工程接入)在 Manifest 中配置业务服务的回调地址。

| 回调字段 | 职责 |
| --- | --- |
| `fetch_token_url` | 按 AppID 和用户绑定原子消费未过期的 code，返回该用户的 access token、refresh token 和有效期。 |
| `refresh_token_url` | 校验并刷新该用户的令牌。 |
| `delete_userinfo_url` | 按平台协议撤销用户授权。 |

AppSecret、私钥和服务角色凭据留在服务端。先验证业务登录能换取用户 JWT，再用两个账号验证[数据隔离](../../../references/platforms/volcengine-supabase/app-plugin-login.md#数据隔离)。
