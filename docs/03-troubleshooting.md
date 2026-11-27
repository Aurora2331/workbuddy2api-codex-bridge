# 排错笔记

全部来自真实踩过的坑。按症状查。

## 日志里全是 no such host

症状。任务日志每五分钟刷一条：

```
balance 腓腓(26a769fd): dial tcp: lookup www.workbuddy.cn: no such host
```

看着像 DNS 坏了，实际是代理。

根本原因。网关是 Go 写的，出站走 `http.ProxyFromEnvironment`，启动瞬间读父进程的 `HTTP_PROXY` 和 `HTTPS_PROXY` 环境变量。如果那个代理端口后来关掉了，所有请求都送进一个黑洞。

判断方法。先确认系统 DNS 本身正常：

```powershell
nslookup www.workbuddy.cn
env -u HTTP_PROXY -u HTTPS_PROXY curl -o NUL -w "%{http_code}" https://www.workbuddy.cn/
```

如果能解析、直连返回 200，问题就在代理层。

修法。启动脚本里清空代理变量，见 `scripts/start.bat`。六个大小写变体都要清，只清两个不够。

同类现象。代理端口会随代理软件重启而变化，今天 63910，明天 55767。所以不要去追具体端口号，直接在启动脚本里统一清掉。

## 端口被占用，窗口一闪就没

症状。

```
listen tcp 127.0.0.1:7863: bind: Only one usage of each socket address is normally permitted
```

说明已经有一个实例在跑。查一下：

```powershell
Get-NetTCPConnection -LocalPort 7863 -State Listen
```

要么直接用已经在跑的那个，要么先停掉：

```powershell
taskkill /IM wb2api.exe /F
```

`start.bat` 已经内置检测，重复双击只会打开浏览器，不会再弹这串报错。

## 面板拒绝连接

先分清两种情况。

服务没在跑。`tasklist /FI "IMAGENAME eq wb2api.exe"` 查不到进程。双击桌面图标启动即可。

服务在跑但浏览器连不上。用不经过代理的方式测：

```powershell
curl.exe --noproxy "*" http://127.0.0.1:7863/panel/
```

如果 curl 能拿到 200 而浏览器不能，是浏览器代理设置把本地地址也代理了。

## 进程莫名其妙消失

用其他程序拉起的 wb2api 进程，在父会话结束时会被系统回收。表现是启动后几十秒内 NetTCPConnection 还能看到监听，之后端口就空了。

要常驻必须由用户自己双击启动，或者放进启动文件夹。脚本里 spawn 出来的子进程活不长。

## 签到某天没做

签到按进程时区整点触发，进程不在就跳过，开机后不补跑。

两个可选做法。

一是把时点铺密。`schedule.checkin_hours` 默认 `[9,21]`，可以加宽：

```json
"checkin_hours": [9, 12, 15, 18, 21]
```

签到是幂等的，重复触发返回「今日已签到」，不会重复发积分。

二是不用 `*_enabled: false` 去「关闭」任务。`*_hours` 写成空数组或 null 表示用默认值，不是关闭。这是最容易搞混的一处。

## 手机打不开面板

`listen` 是 `127.0.0.1` 时只有本机能访问。

改成 `0.0.0.0:7863`，手机连同一 WiFi 用 `http://电脑局域网IP:7863/panel/`。

代价是同网段所有人都能打开登录页。校园网、宿舍网这类环境慎用。用完记得改回来。

`listen` 属于需要重启的字段。

## 模型选择器里什么都没有

先看 `model_catalog_json` 的路径写对没有。Windows 路径在 TOML 里要用单引号包住，否则反斜杠会被当转义符。

再看 catalog 文件里的 `slug` 和网关的模型名是否匹配。如果脚本加了 `--keep-prefix`，slug 会带 `cn:`，请求时的模型名也得带上。

## 请求报 400 或模型不存在

日志里能看到 `model_routes` 没有命中。

用面板「模型与档位 → 模型路由 → 试一下」，输入客户端实际发的模型名，看会被改写成什么。这条测试按编辑中的规则算，不用先保存。

规则顺序是从上到下匹配，具体规则必须排在通配规则前面。

## 账号变红或显示登录失效

OAuth 凭证过期，自动刷新失败了。面板里对那个号点「测活」，看具体错误码。

`12153` 这类是登录失效，需要重新走一次授权。凭证文件在 `auths\` 里，删掉对应那个再重新添加即可。

## 安全底线

三样东西不能外传，也不要提交到任何仓库。

| 文件 | 泄露后果 |
|---|---|
| `auths\*.json` | 账号被接管，签到和额度都归别人 |
| `config.json` 的 `api_key` | 别人白用你的积分 |
| `~/.codex/auth.json` | ChatGPT 账号被接管 |

面板端口不要映射到公网。需要远程访问就走内网穿透加访问控制，别直接暴露 7863。
