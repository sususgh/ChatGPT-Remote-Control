# 配对与设备生命周期（开发预览实现状态）

> 当前已实现预览版六位配对码、一次性兑换、Windows 控制台批准、状态查询、设备列表与撤销接口。配对记录暂存内存；Windows 远程 Agent 仍使用预配置的共享 `CHATGPT_RC_DEVICE_TOKEN`，尚未签发独立设备凭据。

## 1. 配对体验

- Windows Agent 启动后在本机界面显示 6 位数字配对码。
- 默认有效期：5 分钟；过期自动失效。
- 每个配对码只能兑换一次。
- 插件端输入配对码后，Windows 本机必须显示待批准请求。
- 用户批准后才签发设备凭据；拒绝、超时或撤销后不得继续使用。
- 配对码不得作为长期访问令牌，也不得出现在 URL、日志或遥测中。

## 2. 配对安全要求

6 位数字码只有约 20 bit 熵，因此必须搭配服务端强制限制：

- 对设备、账号、IP/会话维度实施速率限制和指数退避。
- 多次错误后短期锁定配对尝试；不能无限猜码。
- 配对码使用密码学安全随机数生成器。
- 服务端只保存配对码的安全摘要，不保存明文。
- 兑换请求必须绑定请求 ID、设备 ID、过期时间和一次性状态。
- 配对成功后立即将该码标记为已使用，并拒绝并发重复兑换。
- 用户批准信息必须与明确的 ChatGPT 账号/连接身份绑定。
- 所有传输使用 HTTPS/WSS；禁止在明文 HTTP 上兑换。
- 不在日志记录配对码、设备 token、controller token 或 MCP access token。

## 3. 目标 API 契约

以下接口已在预览代码中实现：

### Windows Agent

- `POST /v1/pairing/code`：为本机设备申请短期配对码。
- `GET /v1/pairing/pending`：本机 UI 查询待批准请求。
- `POST /v1/pairing/approve`：本机用户批准指定请求。
- `POST /v1/pairing/reject`：本机用户拒绝指定请求。

### Pairing Service

- `POST /v1/pairing/redeem`：插件提交配对码，返回待本机批准的请求 ID。
- `GET /v1/pairing/status/{request_id}`：查询批准状态。
- `DELETE /v1/pairing/requests/{request_id}`：控制端取消尚未完成本机批准的配对请求；已完成或已拒绝的请求不可再次取消。
- `DELETE /v1/devices/{device_id}/revoke`：撤销设备配对。\n- `GET /v1/paired-devices`：列出已绑定设备。

成功兑换只返回短时配对请求 ID；必须在 Windows 本机明确批准后才登记设备。当前仍未签发每台设备独立的长期凭据。

## 4. 凭据生命周期

1. 配对成功时为设备生成独立高熵随机凭据。
2. 凭据只在必要的设备端与 Relay 端安全存储。
3. Windows 端优先使用 DPAPI 或 Windows Credential Manager 等系统安全存储。
4. 支持主动撤销、轮换和设备移除。
5. 撤销应立即关闭已建立的 WSS 连接，并拒绝旧 token。
6. 不复用设备 token、Relay controller token 和 MCP access token。

## 5. 设备记录字段

建议持久化：

- `device_id`：稳定随机 ID
- `display_name`：用户可编辑名称
- `owner_subject`：配对用户的稳定身份标识
- `credential_hash`：凭据验证材料，不存明文 token
- `created_at`、`last_seen_at`、`revoked_at`
- `permission_profile`：当前授权档案
- `status`：pending / paired / online / offline / revoked
- `audit_cursor`：审计事件位置

## 6. 配对状态机

```text
UNPAIRED
  └─ generate code → CODE_PENDING
       ├─ expired → UNPAIRED
       ├─ rejected → UNPAIRED
       └─ plugin redeem → AWAITING_LOCAL_APPROVAL
            ├─ controller cancel / local reject / timeout → UNPAIRED
            └─ local approve → PAIRED
                 ├─ connect → ONLINE
                 ├─ disconnect → OFFLINE
                 └─ revoke → REVOKED
```

## 7. 验收测试

- 5 分钟后配对码失效。
- 成功兑换后旧码立即失效。
- 同一配对码并发兑换只能有一个成功。
- 错误码达到限制后触发退避/锁定。
- 未经 Windows 本机批准，不能创建可控制设备的凭据。
- 撤销设备后，旧连接与旧 token 均失效。
- 日志、错误响应和监控指标中不出现秘密。
