# Windows 安装

## 环境

Windows 10 或 11，64 位。不需要 Docker，不需要 Node，不需要 Go。单个 exe 自带运行时。

## 1 下载与校验

到 [releases](https://github.com/yreidev/workbuddy2api-panel/releases) 拿最新版 `wb2api-panel-<版本>-windows-amd64.zip`，同时下载 `checksums.txt`。

解压前先对一下哈希，PowerShell 里执行：

```powershell
Get-FileHash .\wb2api-panel-v1.15.0-windows-amd64.zip -Algorithm SHA256
```

结果要能和 `checksums.txt` 里对应那行对上。

## 2 解压到固定目录

建议放在一个不会随手删掉的位置，比如 `D:\Tools\workbuddy2api`。程序用相对路径读写 `auths\` 和 `data\`，目录一挪，凭证和状态就找不到了。

解压后应该看到：

```
wb2api.exe
config.example.json
README.md
LICENSE
```

## 3 首次启动

在目录里双击 `wb2api.exe`，或者在 cmd 里跑：

```
wb2api.exe
```

首次启动会做三件事：

1. 生成 `config.json`，其中 `api_key` 是随机值
2. 生成 `data\` 目录
3. 监听 `:7863`

终端最后一行会打印：

```
workbuddy2api listening on :7863 (api_key=true)，管理面板 http://127.0.0.1:7863/panel/
```

密钥在 `config.json` 里，也可以从启动那一行日志里抄。

## 4 把监听收到本机

默认的 `:7863` 意味着监听所有网卡，同一局域网的人扫端口能打开你的面板。改成只绑回环地址。

打开 `config.json`，第一行附近：

```json
"listen": "127.0.0.1:7863",
```

改完必须重启进程才生效。`listen` 属于需要重启的字段，面板里改也一样。

## 5 授权账号

浏览器打开 `http://127.0.0.1:7863/panel/`，输入 `api_key` 登录。

右上角「添加账号」，选「WorkBuddy 国内版」，走 OAuth 授权。授权成功后凭证立刻落盘进池，不用重启。

账号数量没有上限。每个账号都会参与签到和可用号轮换。

## 6 启动脚本

直接跑 `wb2api.exe` 有两个问题：黑窗口关了服务就停，以及控制台输出会丢失。

仓库里 `scripts/start.bat` 处理了这些。要点有三条。

一是启动前清空代理变量。父进程环境里如果带着失效的 `HTTPS_PROXY`，所有出站请求都会送进一个不存在的代理，日志里表现为 DNS 解析失败。具体原因见[排错笔记](03-troubleshooting.md)。

二是启动前检测端口。已经在跑就只打开浏览器，不再弹 bind 报错。

三是启动后延迟三秒自动开面板。

## 7 桌面图标与开机自启

桌面快捷方式指向 `start.bat`，窗口样式设成常规，能看到启动日志。

开机自启指向 `start_silent.bat`，窗口样式设成最小化。两者分开是为了避免每次开机弹一个浏览器页面。

自启的快捷方式放在：

```
%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup
```

## 8 验证

面板里账号卡片显示「可用」就算装完。

再发一条真请求确认出站通畅：

```powershell
curl.exe http://127.0.0.1:7863/v1/chat/completions `
  -H "Authorization: Bearer sk-你的密钥" `
  -H "Content-Type: application/json" `
  -d '{\"model\":\"glm-5.4\",\"messages\":[{\"role\":\"user\",\"content\":\"hi\"}],\"max_tokens\":8}'
```

返回带 `choices` 的 JSON 就通了。返回错误信息指向 `no such host` 就是代理没清干净。

下一步去配 [Codex 接入](02-codex-integration.md)。
