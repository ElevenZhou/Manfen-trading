from datetime import date
from pathlib import Path
import json
from .evidence import Evidence, digest

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "fixtures/demo.json"

class MockProvider:
    """No sockets, system credentials, external URLs or broker methods."""
    def snapshot(self, symbol: str, as_of: date) -> dict:
        fixture = json.loads(FIXTURE.read_text(encoding="utf-8"))
        if symbol != fixture["symbol"]:
            raise LookupError("Unsupported fictional symbol; use DEMO")
        eligible = [row for row in fixture["rows"] if date.fromisoformat(row["available_at"]) <= as_of]
        latest = {}
        for row in sorted(eligible, key=lambda r: r["available_at"]):
            latest[row["key"]] = row
        return {"fixture_version": fixture["fixture_version"], "symbol": symbol,
                "company":fixture["company"], "asset_type":fixture["asset_type"],
                "as_of":as_of.isoformat(), "rows":list(latest.values())}

REQUIRED = {"price","shares","revenue","revenue_prior","ebitda","net_income","fcff",
            "debt","cash","preferred","nci","previous_price",
            "peer_a_ev_ebitda","peer_b_ev_ebitda","peer_c_ev_ebitda","catalyst","catalyst_date"}

def ingest(snapshot: dict) -> Evidence:
    e = Evidence(snapshot["as_of"])
    actual = {row["key"] for row in snapshot["rows"]}
    if REQUIRED - actual:
        raise ValueError("Insufficient point-in-time fixture coverage: " + ",".join(sorted(REQUIRED-actual)))
    expected_units = {k:"USD million" for k in ("revenue","revenue_prior","ebitda","net_income","fcff","debt","cash","preferred","nci")}
    expected_units.update(price="USD/share",previous_price="USD/share",shares="million shares",catalyst="text",catalyst_date="date")
    expected_units.update({k:"x" for k in REQUIRED if k.startswith("peer_")})
    for row in snapshot["rows"]:
        if row["key"] not in expected_units or row["unit"] != expected_units[row["key"]]:
            raise ValueError("Unit mismatch")
        if row["unit"] not in ("text","date"):
            if isinstance(row["value"], bool) or not isinstance(row["value"], (int,float)):
                raise ValueError("Non-numeric fixture value")
        e.add(row["key"], row["value"], row["unit"], row["period"], row["available_at"],
              kind="fact", source=f"mock://{snapshot['fixture_version']}/{row['key']}/{digest(row)}")
    for k in ("price","shares","revenue","revenue_prior","ebitda","previous_price"):
        if e.value(k) <= 0:
            raise ValueError("Nonpositive critical denominator")
    for k in ("cash","debt","preferred","nci"):
        if e.value(k) < 0:
            raise ValueError("Negative EV bridge component")
    for k in ("revenue","ebitda","net_income","fcff","peer_a_ev_ebitda","peer_b_ev_ebitda","peer_c_ev_ebitda"):
        if e.items[k]["period"] != "TTM 2026-09-30":
            raise ValueError("Inconsistent TTM period")
    return e
