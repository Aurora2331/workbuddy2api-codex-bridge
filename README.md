# WorkBuddy2API + Codex 桥接

把腾讯 WorkBuddy 账号变成 Codex 可以直接调用的模型后端，并让两边的模型命名对齐。

## 这是什么

三件事的组合，缺一件都跑不起来。

| 层 | 角色 | 位置 |
|---|---|---|
| WorkBuddy 账号 | 提供积分和模型额度 | 腾讯云侧 |
| WorkBuddy2API 网关 | 把账号 OAuth 凭证转成 OpenAI 兼容 API，管账号池、签到、限流 | 本机 `127.0.0.1:7863` |
| Codex | 消费方，按 OpenAI Responses 协议发请求 | 本机桌面端 |

## 数据流

```
Codex 桌面端
   |  model = "cn:deepseek-v4.1-flash"
   |  POST /v1/responses
   v
WorkBuddy2API 网关 127.0.0.1:7863
   |  命中 model_routes: gpt-* -> cn:deepseek-v4.1-flash
   |  从账号池挑一个可用号
   v
www.workbuddy.cn 上游
```

## 为什么需要名称统一

Codex 内部会硬编码请求 `gpt-5` 系列的模型名，而 WorkBuddy 上游只有 `deepseek-v4.1-flash`、`glm-5.3` 这些名字。名字对不上，请求直接 400。

解法是两侧同时做。

**网关侧改写**，在 `config.json` 的 `model_routes` 里配置规则，把客户端发来的名字改写到真实模型。客户端不用改任何代码，切档位就是切规则。

**客户端侧对齐**，在 Codex 的 `model_catalog_json` 里给模型配统一的 `display_name`。这样模型选择器里看到的是 `DeepSeek-V4.1-Flash`，而不是一串带前缀的原始 slug。

两条路必须都走。只改路由，Codex 界面上看不到模型；只改目录，请求发出去还是会被上游拒。

## 快速开始

1. 按 [Windows 安装](docs/01-windows-install.md) 装网关并授权账号
2. 按 [Codex 接入](docs/02-codex-integration.md) 配 provider、模型路由、模型目录
3. 出问题查 [排错笔记](docs/03-troubleshooting.md)

## 目录说明

```
configs/    脱敏后的配置模板，直接抄改
  wb2api.config.example.json   网关配置样例
  codex.config.example.toml    Codex provider 样例
  model-routes.json            名称改写规则
scripts/    可复用的辅助脚本
  gen-model-catalog.py         从 /v1/models 生成 Codex 模型目录
  start.bat                    手动启动，带端口检测
  start_silent.bat             开机自启，静默最小化
docs/       详细步骤与踩坑记录
```

## 安全须知

这个仓库里不含任何凭证。你部署时会产生三类敏感文件，都不要提交。

| 文件 | 内容 | 后果 |
|---|---|---|
| `auths/*.json` | WorkBuddy 账号 OAuth 凭证 | 泄露等于账号被接管 |
| `config.json` 里的 `api_key` | 网关管理员密钥 | 泄露等于别人白用你的积分 |
| `~/.codex/auth.json` | Codex 自身登录态 | 泄露等于 ChatGPT 账号被接管 |

`.gitignore` 已经把这些排除了，别手动加回去。

另外，本项目依赖非官方网关。上游升级可能随时打断链路，官方不为此提供支持。只用自己授权的账号，不要转售额度。
