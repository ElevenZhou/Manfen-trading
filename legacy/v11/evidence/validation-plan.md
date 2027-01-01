# 实际运行范围
四项上游纯模块为固定 commit 的未经修改源文件，依赖逐文件抓取到临时目录 /tmp/trading-audit/{0,1,6,7}，无完整克隆、不安装新依赖、不传凭据；审查后 env -i 与 Python audit hook 拒绝 connect/getaddrinfo/subprocess/os.system（非 OS 沙箱）。运行脚本 validation/upstream_check.py（恢复路径按 source-lock，未附第三方代码）。Python3.12，pydantic2.13.4，numpy/pandas 已装。日志 upstream.log。四项通过：Vibe bootstrap 固定种子及非法权益；FinRobot DCF利率单调；Claude 条件解析器拒绝重复键及NaN；AI Hedge Fund 模拟成交和负现金反例（上游限制非风控通过）。
其余静态：TradingAgents TS runtime依赖未安装；LangAlpha DB/审批/API环境；RD-Agent Qlib/LLM/数据依赖；QuantDinger Flask/DB/Redis/MCP服务。完整 quickstart、上游pytest/CI、远程协议握手、交易链、真实数据均未运行。GitHub code search 429，改用固定路径读取。
独立参考：cd 库根目录；env -i PATH="$PATH" HOME=/tmp PYTHONDONTWRITEBYTECODE=1 python tests/run_offline.py。22 tests PASS；日志 reference.log。参考仅DEMO、一账户、全量即时模拟成交；不含数据库、多租户、签名托管或UI；replay前收盘决策/下一开盘成交，非完整滚动OOS。
