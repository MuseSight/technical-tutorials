---
layout: tutorial
title: "提取成功，本地检查也通过，Python 为什么还报 407？"
topic: Networking
published_at: "2026-12-30T05:54:37Z"
description: "Python 程序部署后收到 HTTP 407？用三行演示日志区分提取接口、代理认证和目标服务授权，检查账密和白名单，不输出密钥。"
---

# 提取成功，本地检查也通过，Python 为什么还报 407？

**极安代理 · Python 开发者教程**

*An HTTP 407 after a successful local check usually calls for a look at the running process, not another address. This guide separates proxy authentication from API access and origin login.*

假设你把一段在笔记本上运行正常的 Python 程序移到了服务器。部署日志里连续出现三条消息：

```text
09:10  短效代理提取接口：已返回一条地址
09:11  ja-proxy-check：OK: HTTP proxy format (no credentials). No network request made.
09:12  应用连接代理：HTTP 407 Proxy Authentication Required
```

最有用的线索是第二行括号里的 **`no credentials`**。如果这项业务使用账密认证，程序所在环境可能根本没有收到用户名和密码。若使用 IP 白名单，这行输出反而很正常，应该先查服务器从哪个公网 IP 出去。

这是一组演示日志。`ja-proxy-check` 是[极安代理 Python 配置工具](https://github.com/MuseSight/ja-proxy-sdk)附带的本地检查命令，在项目根目录运行 `python -m pip install .` 后即可使用。下面的步骤只需检查本地设置，不需要把密钥贴给别人。

## 第一步：确认是谁在要求认证

| 你看到的结果 | 它说明什么 | 先查哪里 |
| --- | --- | --- |
| 提取接口返回 `API_AUTH_DENY` | 提取请求未通过鉴权 | API 鉴权设置 |
| `ja-proxy-check` 输出 `OK` | 地址和可选凭据的格式符合要求 | 这一步没有联网，不能证明密码有效 |
| HTTP `407` | 代理要求客户端提供有效的代理认证 | 代理凭据或授权方式 |
| 目标服务返回 HTTP `401` | 目标服务要求认证 | 目标应用自身的登录状态或访问权限 |

如果用的是隧道代理，可跳过提取环节，直接核对控制台里的隧道地址。不要把提取链接粘进 `JA_PROXY_ENDPOINT`。

## 第二步：在应用运行的地方检查，不在自己的电脑上猜

下面这段代码只输出字段的状态，不打印值。把它放在应用读取配置的位置执行一次。如果应用运行在容器或后台服务里，只在个人终端运行这段代码，结果未必能代表应用。

```python
import os

for name in ("JA_PROXY_ENDPOINT", "JA_PROXY_USERNAME", "JA_PROXY_PASSWORD"):
    value = os.getenv(name)
    state = "未设置" if value is None else ("有值" if value.strip() else "空值")
    print(f"{name}: {state}")
```

在开头的例子里，假如地址显示「有值」，另两项均为「未设置」，应该根据业务的认证方式采取不同操作。

### 使用账密认证

在部署环境的密钥管理设置中，把同一项代理业务的 `AuthKey` 对应到 `JA_PROXY_USERNAME`，`AuthPwd` 对应到 `JA_PROXY_PASSWORD`。两项都要设置，不要填极安官网登录密码。更新后按部署方式重新加载配置，再从应用内部复查这三个状态。

如果两个变量都有值，确认它们属于当前地址对应的业务。使用 `ProxyConfig` 时应传入原始值，工具会处理 `@`、`#` 等特殊字符。重复编码可能改变实际提交的凭据。

### 使用 IP 白名单

对照运维配置，检查服务器的实际公网出口是否已在当前业务的白名单中。服务器内网地址、办公网络出口和云服务器出口可能是三个不同的地址。如果使用短效代理，按极安使用说明先配置白名单，再提取地址。两项账密变量应不设置，不要留成空字符串。

## 第三步：验证修复，不泄露配置

在同一运行环境重新执行 `ja-proxy-check`，确认输出的认证模式符合预期。随后用自己的应用向获准访问的测试服务发起一次正常请求。若不再出现 407，说明这次请求没有再触发相同的代理认证错误；如果变成目标服务的 401，就转去核对目标服务的授权。

若问题仍在，可以把下面的信息交给技术支持。请勿附上原始请求头、完整提取链接、`proxies` 字典或包含密钥的截图。

```text
产品：短效 / 隧道
运行环境：本机 / 云服务器 / 容器
认证方式：账密 / IP 白名单
时间与时区：
出错环节及错误码：
本地检查模式：credentials / no credentials / 格式报错
最近的变化：例如从办公网络迁移至云服务器
```

**参考资料**：[极安开发接入指南](https://www.ja.cn/doc/2788.html) · [代理可用性检测](https://www.ja.cn/doc/2789.html) · [接口错误码](https://www.ja.cn/doc/2776.html) · [HTTP 407 定义](https://www.rfc-editor.org/rfc/rfc9110.html#section-15.5.8)

[工具源码](https://github.com/MuseSight/ja-proxy-sdk) · [查看本地配置示例](https://github.com/MuseSight/ja-proxy-sdk/blob/main/docs/setup.md)
