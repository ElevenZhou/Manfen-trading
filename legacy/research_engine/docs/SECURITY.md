# 浏览器 API 认证：源代码问题、修复与剩余风险

固定 FinRobot HEAD 如 upstream-sources.json：
- finrobot/auth.py 的 CapabilityAuthMiddleware.dispatch 在 get_capability_token 为空时直接调用 next，认证关闭；有 token 才恒时比较。桌面 Tauri IPC 提供随机 capability token，普通浏览器无 IPC；query token 为 EventSource 路径。
- dev.sh 启动 finrobot serve --host 127.0.0.1 --port 8321；Vite 代理 /api、/chat、/health、/openapi.json。localhost、TrustedHost/CORS 不能阻止其他进程访问 loopback。
- server.py 安装鉴权/CORS/TrustedHost 并挂载 settings router。routes/settings.py 的 GET SettingsResponse 主要返回 provider 配置与 key_set 标记（不能断言 GET 一定明文返回所有 key）；PUT 可更新配置/secret、clear-secret 及 provider 测试接口可能被未授权调用；runs/chat 也可能耗额度。
- URL token 可能经代理/日志/历史泄露。不应复制上游 no-op 或 URL token。

|威胁|原型已实现的控制|
|---|---|
|未配置认证|启动失败；无 dev bypass|
|匿名访问/错误 token|401；仅 /health 与无敏感信息静态 / 公开|
|URL token|拒绝 token/access_token/api_key/apikey；仅 Authorization header|
|身份伪造/IDOR|token SHA256→服务端 tenant/subject/scopes；SQL owner 约束，其他用户报告404|
|越权生成|read+run 才可 POST，read-only 禁止|
|跨域/DNS rebinding|明确 Origin / TrustedHost allowlist，无 CORS、无 cookie|
|凭证泄露|随机256-bit token；digest；恒时比较；内存输入；no-store；access log off；无密钥 API|
|资源滥用|JSON 16KiB、每身份每分钟20次、固定 mock|
|交易权限|无路由、券商 SDK、外部 LLM/数据连接；skill deny|
|篡改|insert-only API、SQLite trigger、POSIX DB权限0600、audit/evidence hash、确定性重放|

## 未实现与生产要求
本地 token 无内建过期/撤销管理；local_demo 重启随机换 token，手动配置不适用于生产 IAM。浏览器内联 script 的 CSP 不如生产严格，未来使用受审静态脚本+nonce；XSS/本机内存访问仍有风险。query credential 在到达 API 前可能被上游日志记录，生产代理禁记并脱敏。当前 body cap 使用固定 Starlette 版本 Request 缓存，未来改纯 ASGI receive wrapper并重测 chunked/大包/并发。

建议生产 Browser/APP → TLS gateway/BFF（OIDC authorization code + PKCE；HttpOnly Secure SameSite 会话 cookie、CSRF与Origin；短期 issuer/audience/expiry 验证）→ 仅私网 Research API/worker → Postgres tenant RLS、Object Store、Redis durable queue；Secret Manager、审计签名/WORM、统一限流/超时/日志脱敏。浏览器不获得供应商长期 key。SSE 用 fetch stream header或同源BFF，而非长效 URL token。若复用 FinRobot 内网服务，不直接运行原始 dev.sh 或转发 settings/chat；server 和 gateway 共同验证身份与权限。研究进程没有券商 credential。
SQLite/hash 检测非协同修改，非不可篡改：持有文件权限者可以重写 DB、snapshot、hash，需外部签名/锚定和原始事实验证。生产安全渗透、依赖漏洞、OIDC撤销、多worker限流和备份恢复均未做。
参考 OWASP REST Security Cheat Sheet: https://cheatsheetseries.owasp.org/cheatsheets/REST_Security_Cheat_Sheet.html ；FinRobot 固定链接见 upstream-sources.json。
