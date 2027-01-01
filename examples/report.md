# DEMO — SIMULATION ONLY
As of: 2026-12-29 | Snapshot: 61c053c0125fa4db0898d6fd1e41c117d2ae5a515986579efa7871c4675e1cc1
NOT INVESTMENT ADVICE. NO TRADING.

## 研究摘要
模拟数据不可用于真实投资；仅比较假设。
- **data**: 模拟事实快照已锁定；报价与财报披露口径不同。 [evidence: price, revenue, shares]
- `price`: 80 (USD/share; 2026-12-24 close; available 2026-12-24; fact; hash 25825662521c)
- `valuation_range`: [81.21064429024928,136.85905068750276] (USD/share; scenario + comparable range; available 2026-12-29; computed; hash 06394a9bab13)
- `valuation_mid`: 105.1976 (USD/share; equal-weight illustrative midpoint; available 2026-12-29; computed; hash afff08b1ea44)
- `revenue`: 4800 (USD million; TTM 2026-09-30; available 2026-11-05; fact; hash 5871f5261e42)
- `shares`: 100 (million shares; 2026-09-30; available 2026-11-05; fact; hash 04c45f0c99d1)

## 公司与业务
Demo Cloud Systems (fictional)
- `revenue`: 4800 (USD million; TTM 2026-09-30; available 2026-11-05; fact; hash 5871f5261e42)
- `shares`: 100 (million shares; 2026-09-30; available 2026-11-05; fact; hash 04c45f0c99d1)

## 财务表现
模拟财务指标
- **analysis**: 基于模拟财报分析收入变化、盈利与现金流。 [evidence: revenue, revenue_growth, ebitda_margin, net_margin, fcff]
- **analysis**: 该模拟催化事件的预期日期须跟踪，不代表确定发生。 [evidence: catalyst, catalyst_date]
- `revenue`: 4800 (USD million; TTM 2026-09-30; available 2026-11-05; fact; hash 5871f5261e42)
- `revenue_prior`: 4200 (USD million; TTM 2025-09-30; available 2025-11-05; fact; hash a76bb56cf8d8)
- `revenue_growth`: 14.29% (ratio; TTM 2026-09-30; available 2026-11-05; computed; hash e9ffa58f97f9)
- `ebitda`: 950 (USD million; TTM 2026-09-30; available 2026-11-05; fact; hash ec1a8179baa5)
- `ebitda_margin`: 19.79% (ratio; TTM 2026-09-30; available 2026-11-05; computed; hash f53bb61cb231)
- `net_income`: 470 (USD million; TTM 2026-09-30; available 2026-11-05; fact; hash 7fb2b4b5e8c8)
- `net_margin`: 9.79% (ratio; TTM 2026-09-30; available 2026-11-05; computed; hash 58349c6545dd)
- `fcff`: 530 (USD million; TTM 2026-09-30; available 2026-11-05; fact; hash 59f83960613a)
- `catalyst`: Fictional product release and renewal cycle; announcement is synthetic, not verified news. (text; announced 2026-12-20; available 2026-12-20; fact; hash fe346b55d4f0)
- `catalyst_date`: 2027-01-20 (date; scheduled event; available 2026-12-20; fact; hash d1b720c406ee)

## 估值与敏感性
情景估值不是目标价。
- **modeling**: 自由现金流模型依赖折现率与长期增长假设，结果须与可比估值交叉验证。 [evidence: wacc, tg, growth_base, dcf_base, comps_price, valuation_range, sensitivity]
- `market_cap`: 8000 (USD million; quote × last disclosed shares; available 2026-12-24; computed; hash 8d8bb3608751)
- `ev`: 8500 (USD million; quote × last disclosed balance sheet; available 2026-12-24; computed; hash c727562e82e9)
- `net_claims`: 500 (USD million; 2026-09-30; available 2026-11-05; computed; hash 1f13bedb6e85)
- `cost_equity`: 9.75% (ratio; CAPM assumption; available 2026-12-29; computed; hash fa9e1ef755c3)
- `wacc`: 8.94% (ratio; discount rate assumption; available 2026-12-29; computed; hash 438be0caca05)
- `tg`: 2.50% (ratio; synthetic analyst scenario; not observed; available 2026-12-29; assumption; hash 05cd16881caf)
- `years`: 5 (years; explicit projection horizon; available 2026-12-29; assumption; hash 5f01e5779a23)
- `dcf_base_detail`: {"cashflows_usd_m":[577.7,629.6930000000001,686.3653700000001,748.1382533000002,815.4706960970002],"pv_explicit_usd_m":2654.4366171889446,"pv_terminal_usd_m":8460.09097020838,"enterprise_value_usd_m":11114.527587397326,"equity_value_usd_m":10614.527587397326,"price":106.14527587397326} (structured USD million and USD/share; 5-year FCFF model; available 2026-12-29; computed; hash f3eeb2406bef)
- `dcf_bear`: 81.2106 (USD/share; as-of intrinsic valuation; available 2026-12-29; computed; hash 493972a7750c)
- `dcf_base`: 106.1453 (USD/share; as-of intrinsic valuation; available 2026-12-29; computed; hash d1f3fcea34a4)
- `dcf_bull`: 136.8591 (USD/share; as-of intrinsic valuation; available 2026-12-29; computed; hash 9f035854dc73)
- `comps_price`: 104.2500 (USD/share; as-of relative valuation; available 2026-12-24; computed; hash 925c44c09377)
- `method_divergence`: 1.0182 (x; base DCF vs comps; available 2026-12-29; computed; hash d5d68f047884)
- `valuation_range`: [81.21064429024928,136.85905068750276] (USD/share; scenario + comparable range; available 2026-12-29; computed; hash 06394a9bab13)
- `terminal_share`: 76.12% (ratio; base DCF; available 2026-12-29; computed; hash a24bcf09e579)
- `sensitivity`: {"wacc":[0.0793925,0.0893925,0.0993925],"terminal_growth":[0.02,0.025,0.030000000000000002],"prices":[[117.87442513009927,127.17243820249962,138.35292595676475],[99.66649906635612,106.14527587397326,113.71489358029261],[86.06116810080657,90.78678654219435,96.1934034259769]]} (USD/share; base FCFF, row WACC, column terminal growth; available 2026-12-29; computed; hash 7d305fce22da)
- `growth_base`: 9.00% (ratio; synthetic analyst scenario; not observed; available 2026-12-29; assumption; hash d52261c5014e)

## 事件与催化剂
模拟催化事件，非新闻源。
- `catalyst`: Fictional product release and renewal cycle; announcement is synthetic, not verified news. (text; announced 2026-12-20; available 2026-12-20; fact; hash fe346b55d4f0)
- `catalyst_date`: 2027-01-20 (date; scheduled event; available 2026-12-20; fact; hash d1b720c406ee)

## 技术与趋势
非复权模拟报价变化，不能视为技术因子回测。
- `price`: 80 (USD/share; 2026-12-24 close; available 2026-12-24; fact; hash 25825662521c)
- `previous_price`: 75 (USD/share; 2026-11-24 close; available 2026-11-24; fact; hash 4b1fd0671863)
- `return_lookback`: 6.67% (ratio; fixture quote-to-quote (not annualized); available 2026-12-24; computed; hash cb95c5a003b3)

## 竞争与可比公司
同业样本为人工构造。
- `ev_ebitda`: 8.9474 (x; TTM 2026-09-30; available 2026-12-24; computed; hash 024bca677177)
- `peer_a_ev_ebitda`: 9.8000 (x; TTM 2026-09-30; available 2026-12-24; fact; hash 8e71ff08542d)
- `peer_b_ev_ebitda`: 11.5000 (x; TTM 2026-09-30; available 2026-12-24; fact; hash 338a237625aa)
- `peer_c_ev_ebitda`: 12.2000 (x; TTM 2026-09-30; available 2026-12-24; fact; hash 45e81c11bb89)
- `peer_median`: 11.5000 (x; TTM 2026-09-30; available 2026-12-24; computed; hash d2f1721cbcbc)

## 多头论证
条件性论证
- **bull**: 若收入与盈利持续改善，现金流扩张可支撑较高内在价值；该条件尚待验证。 [evidence: revenue_growth, ebitda_margin, growth_bull, dcf_bull]
- `growth_bull`: 15.00% (ratio; synthetic analyst scenario; not observed; available 2026-12-29; assumption; hash 4527119b1893)
- `dcf_bull`: 136.8591 (USD/share; as-of intrinsic valuation; available 2026-12-29; computed; hash 9f035854dc73)
- `revenue_growth`: 14.29% (ratio; TTM 2026-09-30; available 2026-11-05; computed; hash e9ffa58f97f9)
- `ebitda_margin`: 19.79% (ratio; TTM 2026-09-30; available 2026-11-05; computed; hash f53bb61cb231)

## 空头论证
反证与不确定性
- **bear**: 低增长情景及终值集中会放大模型对假设的依赖，盈利承压可削弱估值。 [evidence: growth_bear, dcf_bear, terminal_share, wacc]
- `growth_bear`: 3.00% (ratio; synthetic analyst scenario; not observed; available 2026-12-29; assumption; hash de90284d36a4)
- `dcf_bear`: 81.2106 (USD/share; as-of intrinsic valuation; available 2026-12-29; computed; hash 493972a7750c)
- `terminal_share`: 76.12% (ratio; base DCF; available 2026-12-29; computed; hash a24bcf09e579)
- `wacc`: 8.94% (ratio; discount rate assumption; available 2026-12-29; computed; hash 438be0caca05)

## 投委会与反证
模拟数据不可用于真实投资；仅比较假设。
- **judge**: 若现金流增速或折现率假设失效，应重做估值而不是自动交易。 [evidence: growth_base, wacc, tg, terminal_share, growth_bear, dcf_bear, comps_price]
- `growth_base`: 9.00% (ratio; synthetic analyst scenario; not observed; available 2026-12-29; assumption; hash d52261c5014e)
- `wacc`: 8.94% (ratio; discount rate assumption; available 2026-12-29; computed; hash 438be0caca05)
- `tg`: 2.50% (ratio; synthetic analyst scenario; not observed; available 2026-12-29; assumption; hash 05cd16881caf)
- `terminal_share`: 76.12% (ratio; base DCF; available 2026-12-29; computed; hash a24bcf09e579)
- `growth_bear`: 3.00% (ratio; synthetic analyst scenario; not observed; available 2026-12-29; assumption; hash de90284d36a4)
- `dcf_bear`: 81.2106 (USD/share; as-of intrinsic valuation; available 2026-12-29; computed; hash 493972a7750c)
- `comps_price`: 104.2500 (USD/share; as-of relative valuation; available 2026-12-24; computed; hash 925c44c09377)

## 预测情景（未校准）
人工情景权重；非时序预测、非校准概率。
- **report**: 情景权重为人为输入，不能视为经过历史校准的市场概率。 [evidence: prob_bear, prob_base, prob_bull, scenario_weighted_value]
- `prob_bear`: 25.00% (ratio; synthetic analyst scenario; not observed; available 2026-12-29; assumption; hash d9013c5f4922)
- `prob_base`: 50.00% (ratio; synthetic analyst scenario; not observed; available 2026-12-29; assumption; hash eb02ba36c6f1)
- `prob_bull`: 25.00% (ratio; synthetic analyst scenario; not observed; available 2026-12-29; assumption; hash 1f8e4048478f)
- `dcf_bear`: 81.2106 (USD/share; as-of intrinsic valuation; available 2026-12-29; computed; hash 493972a7750c)
- `dcf_base`: 106.1453 (USD/share; as-of intrinsic valuation; available 2026-12-29; computed; hash d1f3fcea34a4)
- `dcf_bull`: 136.8591 (USD/share; as-of intrinsic valuation; available 2026-12-29; computed; hash 9f035854dc73)
- `scenario_weighted_value`: 107.5901 (USD/share; weighted intrinsic scenario, not expected trading return; available 2026-12-29; computed; hash 0dc703183a80)

## 持仓与论点追踪
监控模拟事件与现金流假设；持仓另由只读诊断接口处理。
- `catalyst_date`: 2027-01-20 (date; scheduled event; available 2026-12-20; fact; hash d1b720c406ee)
- `fcff`: 530 (USD million; TTM 2026-09-30; available 2026-11-05; fact; hash 59f83960613a)
- `growth_base`: 9.00% (ratio; synthetic analyst scenario; not observed; available 2026-12-29; assumption; hash d52261c5014e)

## 数据限制及声明
无真实数据、新闻、宏观、机构资金、ETF、交易账户或交易执行。

## Warnings
- Synthetic data; not market data or investment advice.
- No calibrated forecast, price prediction or trading recommendation.

## Audit
Artifact SHA256: 7a973ad8b6018a3e83c39853bc720de93d10bc2fec5fc3a09d9118469bb23bab
Audit head: 4e4c694562b25b397c4f996b479cbf8e388b870465d519bd577783f41d9cf915
