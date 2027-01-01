"""Reproducible budget scenarios, USD/mo. Assumptions only; no network."""
import json
from math import ceil

DAYS = 22
DAU_RATIO = .20
QUOTE_LOOKS = 12
HIT_RATE = .95
MARKET_MINUTES = 390
NIGHT_MINUTES = (20 * 8 * 60)
HEADROOM = .7
SCENARIOS = [
    (100, 100, 149, 610, 500, 0, 75),
    (1000, 300, 299, 1597, 1500, 299, 200),
    (10000, 1200, 499, 2584, 2500, 299, 800),
    (100000, 5000, 1099, 10946, 10000, 299, 3000),
]

def calculate(mau, hot, td, api_min, ws_symbols, sentiment_fee, infra, hit=HIT_RATE):
    cold = round(mau * DAU_RATIO * DAYS * QUOTE_LOOKS * (1 - hit))
    daily_bars = hot * DAYS
    statements = hot * 3 * 100 * 4
    peak_cold = ceil(cold / (DAYS * MARKET_MINUTES) * 5)
    night_statement_peak_avg = ceil(statements / NIGHT_MINUTES)
    sentiment = 3 * ceil(hot / 10) * 7 * DAYS if sentiment_fee else 0
    # Sentiment polling spread over the hour, all 3 sources combined
    sentiment_burst = ceil((3 * ceil(hot / 10)) / 60) if sentiment_fee else 0
    base_data = td + sentiment_fee
    subtotal = base_data + infra
    return {
        "mau":mau, "hot_symbols":hot,
        "twelve_data_month_usd":td, "adanos_month_usd":sentiment_fee,
        "public_data_base_usd":base_data,"infra_assumption_usd":infra,
        "subtotal_before_unknown_usd":subtotal,
        "with_twenty_percent_reserve_usd":round(subtotal*1.2, 2),
        "subtotal_per_mau_usd":round(subtotal/mau,4),
        "cold_quote_credits_month":cold, "daily_bar_credits_month":daily_bars,
        "statement_credits_month":statements,
        "estimated_quote_peak_credits_min":peak_cold,
        "statement_paced_credits_min":night_statement_peak_avg,
        "api_credit_limit_min":api_min,"ws_symbol_limit":ws_symbols,
        "quote_and_night_load_under_70pct_separately":max(peak_cold,night_statement_peak_avg)<=api_min*HEADROOM,
        "ws_under_70pct":hot<=ws_symbols*HEADROOM,
        "sentiment_calls_month":sentiment,
        "sentiment_paced_calls_min":sentiment_burst,
        "sentiment_under_70pct":sentiment<=2_500_000*HEADROOM and sentiment_burst<=1000*HEADROOM,
        "utp_only_sensitivity_10pct_realtime_2pct_prof_usd":round(mau*.1*(.98*1+.02*24),2),
        "unknown_contract_exchange_news_and_non_display_fees_usd":None,
        "unknown_llm_tax_backfill_extras_usd":None,
    }

if __name__ == "__main__":
    scenarios = [calculate(*s) for s in SCENARIOS]
    sensitivity = [calculate(*SCENARIOS[-1],hit=h) for h in (.95,.8,.5)]
    print(json.dumps({"currency":"USD","billing":"monthly","not_a_quote":True,
       "network":False,"assumptions":{"trading_days":DAYS,"dau_ratio":DAU_RATIO,
       "quote_looks_per_dau_day":QUOTE_LOOKS,"cache_hit":HIT_RATE,
       "regular_market_minutes":MARKET_MINUTES,"night_paced_minutes":NIGHT_MINUTES,
       "legal_grants_unverified":True},
       "scenarios":scenarios, "cache_sensitivity_100k":sensitivity},indent=2))
