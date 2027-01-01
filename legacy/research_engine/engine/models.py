from __future__ import annotations
from datetime import date
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field, FiniteFloat

class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)

class ReportRequest(Strict):
    symbol: str = Field(pattern=r"^[A-Z][A-Z0-9.]{0,9}$")
    as_of: date
    language: Literal["zh", "en"] = "zh"

class Holding(Strict):
    symbol: Literal["DEMO"] = "DEMO"
    quantity: FiniteFloat = Field(gt=0, le=1000000)
    average_cost: FiniteFloat = Field(gt=0, le=1000000)

class PortfolioRequest(Strict):
    as_of: date
    holdings: list[Holding] = Field(min_length=1, max_length=20)
    cash: FiniteFloat = Field(default=0, ge=0, le=1e12)

class Claim(Strict):
    role: str
    text: str
    evidence_ids: list[str] = Field(min_length=1)

from typing import Any

class EvidenceItem(Strict):
    id: str
    value: Any
    unit: str
    period: str
    available_at: date
    kind: Literal["fact","computed","assumption"]
    source: str
    source_license: str
    inputs: list[str]
    operator: str | None
    hash: str

class ReportSection(Strict):
    id: str
    title: str
    text: str
    evidence_ids: list[str]
    claims: list[Claim]

class AuditEvent(Strict):
    sequence: int
    stage: str
    payload: dict[str,Any]
    previous_hash: str
    hash: str

class Audit(Strict):
    status: Literal["PASS_MOCK"]
    events: list[AuditEvent]
    head_hash: str

class ReportArtifact(Strict):
    schema_version: str
    engine_version: str
    mode: Literal["SIMULATION_ONLY"]
    as_of: date
    symbol: str
    language: Literal["zh","en"]
    snapshot: dict[str,Any]
    snapshot_id: str
    skills: dict[str,str]
    model_id: str
    agent_outputs: dict[str,list[Claim]]
    claims: list[Claim]
    evidence: list[EvidenceItem]
    sections: list[ReportSection]
    committee: dict[str,Any]
    forecast: dict[str,Any]
    warnings: list[str]
    missing_data: list[str]
    audit: Audit
    artifact_hash: str

class StoredReport(Strict):
    id: str
    created_at: str
    report: ReportArtifact

class ReportSummary(Strict):
    id: str
    created_at: str
    symbol: str
    as_of: date
    artifact_hash: str

class Verification(Strict):
    valid: bool
    artifact_hash: str

class PortfolioPosition(Strict):
    symbol: str
    quantity: float
    cost_usd: float
    market_value_usd: float
    unrealized_pnl_usd: float

class PortfolioPreview(Strict):
    mode: Literal["SIMULATION_ONLY"]
    snapshot_id: str
    price_evidence: EvidenceItem
    positions: list[PortfolioPosition]
    cash_usd: float
    total_usd: float
    equity_exposure: float
    execution_allowed: Literal[False]
