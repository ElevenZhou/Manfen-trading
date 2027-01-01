# PanXianzhi Data Gateway V1.0 — Codex handoff

仅离线验证，无任何付费数据调用、订阅、密钥或真实/模拟券商连接。商业选型待书面合同及使用许可；不是实时服务或已部署程序。

- SELECTION.md: 供应商官方证据、FinRobot七类映射、分版和规模成本。
- CODEX_SPEC.md: 接口、PIT、授权、运行架构、Codex执行顺序与验收。
- provider_registry.json: 默认关闭所有真实 provider 的计划登记信息，不是合法合同。
- contracts.py: Python 3.12 依赖零的最小 mock QUOTE 参考、权限/PIT/输出复核；不是完整网关，缺少真实适配器、DB、API、认证、生产并发、缓存和全数据类型校验。
- test_contracts.py / TEST_RESULTS.txt: 已执行离线参考测试，不是原项目既有测试或实盘测试。
- cost_model.py / cost_scenarios.json: 可修改并重算的成本模型，未报价字段为 null。
- 本包是对 12/29 PanXianzhi 交接书的增量提案，未修改原始 repo/ZIP。

Run in isolated workspace:
  python -m unittest -v
  python cost_model.py

Start with CODEX_SPEC.md §8, and existing project safety rules; stop before any D7 real-data action.
