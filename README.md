# 绿联 NAS 断电邮件告警

家里断电、NAS 切换到 UPS 供电时自动发邮件告警；
市电恢复、UPS 电量低时也会各发一封。邮件里带电量、预计剩余供电时间和负载。

脚本每 10 秒通过 NUT 协议（端口 3493）轮询 UPS 状态：
OL（市电）→ OB（电池）发断电告警，OB → OL 发来电通知，LB（电量低）发紧急邮件。
无第三方依赖，单文件 Python。

## 前提

1. 光猫和路由器也接在 UPS 上，否则断电时邮件发不出去。
2. 绿联 NAS 已通过 USB 通讯线连接 UPS，并在
   「控制面板 → 硬件与电源 → 不断电系统」里连接成功。
3. 在同一页面开启 **NUT Server**。
4. UPS 保护等待时间选自定义 5–10 分钟，不要选「立即执行」，
   否则 NAS 一断电就停服务，告警脚本来不及发邮件。

## 部署（绿联云 UGOS Docker）

不用下载代码。容器每次启动会自动从 GitHub 拉取最新脚本，
所以仓库更新后，重启容器即可更新。

1. 打开 Docker 应用 → 左侧「项目」→ 创建。
2. 项目名称填 `nas-ups-email-alert`。
3. 把本仓库 `docker-compose.yml` 的内容粘贴到「Compose配置」里。
4. 按下文改好邮箱配置，勾选「创建完成后立即运行」，点「立即部署」。
5. 看容器日志：出现 `ups-alert started` 且不再报错，即正常轮询中。

镜像显示为 `python` 是正常的：容器用 python 基础镜像，
脚本是启动时拉进去运行的。

拉镜像慢的话，在 Docker → 设置 → 镜像加速器里添加
`https://docker.1ms.run` 后重新部署。

### UPS 标识符

绿联 NAS 的 UPS 标识符默认是 `ups0`，账号 `nut/nut`。
脚本会自动检测：配置的 `UPS_NAME` 不存在时，会向 NUT Server
查询实际标识符并自动切换，所以一般不用改。

## 邮箱配置

在 Compose 配置里改这几行：

| 变量 | 说明 |
| --- | --- |
| `SMTP_HOST` | 发件邮箱的 SMTP 服务器 |
| `SMTP_PORT` | 一般填 `465` |
| `SMTP_USER` | 发件邮箱地址 |
| `SMTP_PASSWORD` | 授权码 / 应用专用密码，**不是登录密码** |
| `MAIL_TO` | 收件邮箱，告警发到这里 |

### Gmail

1. Google 账号开启「两步验证」。
2. 打开 https://myaccount.google.com/apppasswords 生成应用专用密码（16 位字母）。
3. 配置：`SMTP_HOST: "smtp.gmail.com"`，`SMTP_PORT: "465"`，
   `SMTP_USER` 填 Gmail 地址，`SMTP_PASSWORD` 填应用专用密码。

### QQ 邮箱

1. 打开 mail.qq.com → 设置 → 账号 → 开启「POP3/IMAP/SMTP 服务」→ 生成授权码。
2. 配置：`SMTP_HOST: "smtp.qq.com"`，`SMTP_PORT: "465"`，
   `SMTP_USER` 填 QQ 邮箱地址，`SMTP_PASSWORD` 填授权码。

### 163 邮箱

在 163 邮箱设置里开启 SMTP 服务并生成授权码，
`SMTP_HOST: "smtp.163.com"`，端口 `465`。

### Outlook 个人邮箱不支持

Outlook.com 个人账号已停用密码/应用密码登录 SMTP，只支持 OAuth，
本脚本无法使用 Outlook 作为发件邮箱。

授权码只填在 NAS 的 Compose 配置里，不要发到聊天里，也不要提交到 GitHub。

## 测试

拔掉 UPS 的市电插头（不要拔 NAS 的电源），等十几秒，
收件邮箱应收到「【断电告警】」；插回市电后应收到「【来电通知】」。

## 其他说明

- 容器跑在 NAS 本机时 `NUT_HOST` 用 `127.0.0.1`（compose 已设
  `network_mode: host`）；跑在别的机器上则填 NAS 的局域网 IP。
- 轮询间隔由 `POLL_SECONDS` 控制，默认 10 秒。
- 更新脚本：重启容器即可，它会重新从 GitHub 拉取。
  改 Compose 配置（邮箱等）则需在「项目」页编辑后重新部署；
  容器菜单里的「编辑」是灰的，这是 UGOS 对项目容器的限制，属正常现象。

## License

MIT
