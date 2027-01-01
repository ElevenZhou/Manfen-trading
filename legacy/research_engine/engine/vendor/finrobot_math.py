# Adapted subset of FinRobot, commit 6b1a4f7588b9ce32aecd4bdd454f9d73c6b9b44e.
# Copyright AI4Finance Foundation. Apache-2.0; see third_party/.
# Changes: extracted calculate_wacc and calculate_ev into standalone leaf module.

def calculate_wacc(
    risk_free_rate: float,
    beta: float,
    equity_risk_premium: float,
    cost_of_debt: float,
    tax_rate: float,
    debt_ratio: float,
) -> tuple[float, float]:
    """Calculate Weighted Average Cost of Capital.

    Returns:
        (cost_of_equity, wacc)

    Formula:
        Cost of Equity = Risk-Free Rate + Beta × Equity Risk Premium  (CAPM)
        WACC = E/(D+E) × Cost of Equity + D/(D+E) × Cost of Debt × (1 - Tax Rate)
    """
    cost_of_equity = risk_free_rate + beta * equity_risk_premium
    equity_ratio = 1 - debt_ratio
    after_tax_debt = cost_of_debt * (1 - tax_rate)
    wacc = equity_ratio * cost_of_equity + debt_ratio * after_tax_debt
    return cost_of_equity, wacc



def calculate_ev(
    market_cap: float,
    total_debt: float,
    cash: float,
    preferred: float = 0.0,
    noncontrolling_interest: float = 0.0,
) -> float:
    """Enterprise Value = Market Cap + Total Debt + Preferred + NCI − Cash.

    The full EV bridge (Damodaran / CFA): preferred equity and noncontrolling
    (minority) interest are claims on the enterprise alongside / senior to common,
    so they belong in EV. The net-debt-only ``mc + debt − cash`` understates EV —
    and EV/EBITDA, EV/Revenue — for any issuer carrying them, invisibly to the
    identity which still closes to the dollar (live 2026-06-08: KO NCI 2.10B =
    0.56% of EV, SAP 0.28%). ``preferred``/``noncontrolling_interest`` default to
    0.0 so a caller without those components (or a pref=NCI=0 issuer) gets the
    net-debt special case unchanged.
    """
    return market_cap + total_debt - cash + preferred + noncontrolling_interest

