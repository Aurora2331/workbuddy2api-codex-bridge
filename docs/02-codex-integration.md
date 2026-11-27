# Codex 接入与模型名统一

前置条件：网关已在 `127.0.0.1:7863` 跑起来，至少一个账号授权成功且状态为「可用」。

## 1 确认网关暴露了 Responses 协议

网关同时提供三套入站协议，共用同一个账号池。

| 协议 | 方法 | 路径 |
|---|---|---|
| OpenAI Chat Completions | POST | `/v1/chat/completions` |
| OpenAI Responses | POST | `/v1/responses` |
| Anthropic Messages | POST | `/v1/messages` |

Codex 用第二套。Claude Code 用第三套。

## 2 生成 Codex 模型目录

Codex 的模型选择器读一个本地 JSON 文件，字段结构和 OpenAI 内部目录一致。网关的 `/v1/models` 已经带了大部分需要的字段，用脚本转一下即可。

```powershell
python scripts\gen-model-catalog.py --api-key sk-你的密钥 --out "$env:USERPROFILE\.codex\model-catalogs\workbuddy-local.json"
```

默认行为是去掉 `cn:` 和 `global:` 前缀，让选择器显示干净的名字。如果你有国际版账号，并且想显式钉住某个域，加 `--keep-prefix`。

模型太多会让选择器变乱，用 `--limit 12` 只保留前 12 个。

脚本会把 `name` 字段塞进 `display_name`，把 `context_length` 映射到 `context_window`，把 `supports_tool_call` 映射到 `supports_parallel_tool_calls`。这些对应关系就是名称统一的客户端侧部分。

## 3 配置 Codex provider

编辑 `%USERPROFILE%\.codex\config.toml`，加入：

```toml
model = "cn:deepseek-v4.1-flash"
model_provider = "workbuddy"
model_catalog_json = 'C:\Users\YOURNAME\.codex\model-catalogs\workbuddy-local.json'
model_reasoning_effort = "low"

[model_providers.workbuddy]
name = "workbuddy"
wire_api = "responses"
requires_openai_auth = true
base_url = "http://127.0.0.1:7863/v1"
```

三个参数容易写错。

`wire_api` 必须是 `responses`。写成 `chat` 会走 Completions 协议，Codex 的推理档位和工具调用链会失效。

`requires_openai_auth` 设 `true`，否则 Codex 会要求自己的 ChatGPT 登录态，导致请求根本发不到网关。

`base_url` 结尾已经带 `/v1`，不要再叠加。

## 4 配置模型名改写

Codex 内部会硬编码请求 `gpt-5` 系列的名字，而 WorkBuddy 上游没有这些模型。名字对不上，上游直接拒。

在网关 `config.json` 里加 `model_routes`：

```json
"model_routes": [
  { "match": "gpt-*-astra", "target": "cn:glm-5.3-flash" },
  { "match": "gpt-daybreak-*", "target": "cn:glm-5.3-flash" },
  { "match": "gpt-*", "target": "cn:deepseek-v4.1-flash" }
]
```

规则按顺序匹配，越具体的放越前面。最后一条 `gpt-*` 是兜底，把 Codex 所有默认请求都落到一个便宜且够用的模型上。

`model_routes` 是热生效字段，改完保存即可，不用重启。

也可以在面板「模型与档位 → 模型路由」里可视化编辑，那里有「添加 Claude Code 三档」按钮，一次给 opus / sonnet / haiku 配好三条规则。

## 5 名称统一的两层含义

很多人只做了其中一层，然后发现要么界面没模型，要么请求全报错。

**第一层是网关侧改写。** 这一层让请求能落地。Codex 发 `gpt-5-codex`，网关按规则改成 `cn:deepseek-v4.1-flash`，上游认得，正常返回。

**第二层是客户端侧对齐。** 这一层让界面可读。catalog 里 `display_name` 写 `DeepSeek-V4.1-Flash`，模型选择器就显示这个名字，而不是 `gpt-5-codex` 或者 `cn:deepseek-v4.1-flash`。

只改第一层，Codex 界面里看不到可用模型，选择器是空的。

只改第二层，界面有名字了，但请求发出去仍然是模型名不匹配，上游拒绝。

两层配合才是完整的名称统一：**用户看到规范名，网关收到旧名，上游收到真名。**

## 6 重启并验证

改完 `config.toml` 必须完全退出 Codex 再启动，它只在启动时读配置。

验证顺序。

一，在 Codex 里打开模型选择器，应该能看到 catalog 里的名字。

二，发一句最简单的话，看是否有回复。

三，回来看面板「请求记录」，应该有一条记录，`模型` 一列显示的是改写后的真实模型名，而不是 `gpt-*`。这一条能同时证明路由生效和请求落地。

四，看「用量」页，token 数和积分扣减有增长。

## 7 接 Claude Code 的差异

同一个网关，换一套环境变量就行。

```bash
export ANTHROPIC_BASE_URL=http://127.0.0.1:7863
export ANTHROPIC_AUTH_TOKEN=sk-你的密钥
```

注意 `ANTHROPIC_BASE_URL` 不带 `/v1`，和 Codex 的 `base_url` 相反。写错会 404。

模型配法有两种，推荐在面板里配路由，客户端不用改任何东西。另一种是设 `ANTHROPIC_MODEL` 直接指定上游模型名。
