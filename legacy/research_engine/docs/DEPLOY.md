# 部署说明
## 本地（已验证）
Python 3.12，安装 requirements-dev，执行 unittest 与 scripts/smoke_http.py。scripts/local_demo.py 生成一次随机 Bearer token 与 digest，监听 127.0.0.1:8000。安装步骤见 README。独立运行 uvicorn：
```bash
export RESEARCH_AUTH_JSON='[{"token_sha256":"<实际64位SHA256十六进制>","tenant":"local","subject":"developer","scopes":["research:read","research:run"]}]'
export RESEARCH_DB=./var/reports.sqlite3
python -m uvicorn engine.api:create_app --factory --host 127.0.0.1 --port 8000 --no-access-log
```
占位符不是有效配置。用 secrets.token_urlsafe(32) 生成 token，hashlib.sha256(token.encode()).hexdigest() 得到 digest。只把 digest 配置到后端；每身份独立 token，明文仅交给本地操作员。不得写入 git 或共享终端日志。

|环境变量|用途|
|---|---|
|RESEARCH_AUTH_JSON|必填，token digest、tenant、subject、scopes JSON array|
|RESEARCH_DB|默认 ./var/reports.sqlite3|
|RESEARCH_ALLOWED_HOSTS|逗号分隔；默认localhost,127.0.0.1；禁止*|
|RESEARCH_ALLOWED_ORIGINS|逗号分隔；默认 http://localhost:8000,http://127.0.0.1:8000；禁止*|

报告 DB 应放用户专属目录、限制文件权限。无认证配置启动失败；不要公网暴露。

## Docker Compose（未构建测试）
```bash
# 已配置合法 RESEARCH_AUTH_JSON 后
docker compose build
docker compose up -d
docker compose logs research
curl -fsS http://127.0.0.1:8000/health
docker compose down
```
容器内监听 0.0.0.0，主机仅映射127.0.0.1；非root UID10001、read-only root FS、cap drop、no-new-privileges、/data持久卷；检查卷归属和权限，不要改为 root。单 worker；部署运行阶段禁止外部网络。当前环境 Docker CLI 不存在，未验证镜像构建/卷行为。生产只用私网、TLS gateway，见 SECURITY。

依赖固定了本环境实测主要版本；docs/tested-dependencies.txt 记录观察到的传递依赖。未在干净 venv/Docker 重新解析全部依赖，非完整哈希 lock/SBOM；Codex 第一步在目标系统 clean install、生成完整锁/SBOM、审查漏洞/许可并跑 CI。TestClient 有 HTTPX 兼容弃用提示，测试通过。
验收：无 token /v1/reports 401，有 token 生成 201，其他 owner 404，/api/settings未挂载，verify valid；使用 SQLite backup API 或停机备份。不得将合成报告用于真实荐股/交易/绩效宣称。
