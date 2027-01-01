# Manfen Trading / PanXianzhi — AI Trading Agent OS V1.2.1
第三阶段研发基线。只使用虚构证券 DEMO、模拟账户 paper:demo、本地合成行情。
**不会连接真实券商、券商模拟账户、真实资金、市场数据 API、LLM 或远程 MCP。**

## 运行
Python 3.12；依赖见 requirements.txt（验证环境已有；离线运行需提前在可信环境准备依赖，禁止此工程自动联网安装）。在本目录：
    python -m manfen.demo --out output
    python -m manfen.demo --out output --confirm-demo
    python tests/run_offline.py
第一命令仅生成研究报告及待确认模拟订单；第二命令明确确认独立虚构交易演练，不是根据报告发单。可用 examples/report.json, report.md, paper.json 查看实际输出。时钟固定为合成时间；不代表真实市场。
    python tests/run_legacy.py panxianzhi_data_v1
    python tests/run_legacy.py research_engine
    python tests/run_legacy.py v11
生产执行、真实数据和网络服务均禁止。manfen/api.py 提供内存 ASGI 测试型 BFF；无启动公网服务的命令。详见 docs/ACCEPTANCE_V1.2.1.md。
## 目录
manfen/ 新模块；skills/ 新技能注册；tests/ 新验收；examples/ 演练输出；validation/ 运行记录；evidence/ 原始输入 SHA256 与 93 条上游固定证据；legacy/ 原始前期成果（保留许可及 NOTICE）；docs/ 兼容映射、研发路线、历史交接。
## GitHub 管理
中央仓库为 ElevenZhou/Manfen-trading。V1.2.1 代码、测试和验收文档持续提交到该仓库；不提交数据库、密钥、用户数据、环境变量或本地凭据。所有交易能力保持模拟模式。
