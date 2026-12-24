# 绿联 NAS 断电邮件告警

家里断电、NAS 切换到 UPS 供电时，自动发邮件到 your-mailbox@example.com；
市电恢复、电量低时也会各发一封。

## 前提

1. 光猫和路由器也接在 UPS 上，否则断电时邮件发不出去。
2. 绿联 NAS 已通过 USB 通讯线连接 UPS，并在
   「控制面板 → 硬件与电源 → 不断电系统」里连接成功。
3. 在同一页面开启 **NUT Server**。
4. UPS 保护方式选「自动关机」，等待时间选自定义 5–10 分钟
   （不要选立即执行，否则通知脚本来不及发邮件）。

## 部署（UGOS Docker）

1. 把本目录上传到 NAS，例如 `/docker/ups-alert/`。
2. 编辑 `docker-compose.yml`，填发件邮箱的 SMTP 信息：
   - QQ 邮箱：`smtp.qq.com`，端口 465，密码填 QQ 邮箱设置里生成的授权码；
   - Gmail：`smtp.gmail.com`，端口 465，密码填 Google 应用专用密码；
   - 163 邮箱：`smtp.163.com`，端口 465，密码填授权码。
   不要填邮箱登录密码，也不要把授权码发到聊天里。
3. 在 UGOS 的 Docker 应用里用该 compose 文件创建项目并启动，
   或 SSH 到 NAS 后在目录里执行 `docker compose up -d`。
4. 看容器日志，出现 `ups-alert started` 即正常。

## 测试

拔掉 UPS 的市电插头（不要拔 NAS 的电源），等十几秒，
Gmail 应收到「【断电告警】」邮件；插回市电后应收到「【来电通知】」。

## 说明

- 脚本每 10 秒通过 NUT 协议（端口 3493）查询 UPS 状态，
  状态从 OL（市电）变为 OB（电池）时发告警，LB（电量低）时发紧急邮件。
- 如果 NUT 的 UPS 标识符不是 `ups`、账号不是 `nut/nut`，
  改 compose 里的 `UPS_NAME`、`NUT_USER`、`NUT_PASSWORD`。
- 容器跑在 NAS 本机时 `NUT_HOST` 用 `127.0.0.1`；
  跑在别的机器上则填 NAS 的局域网 IP。
