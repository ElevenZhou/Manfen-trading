"""Offline-only reference contracts, NOT production connector or auth system."""
from dataclasses import dataclass
from datetime import datetime, timezone
from decimal import Decimal
from enum import StrEnum
from typing import Any, Mapping, Protocol

class Dataset(StrEnum):
    INSTRUMENT="INSTRUMENT"; QUOTE="QUOTE"; BARS="BARS"; STATEMENTS="STATEMENTS"
    FILINGS="FILINGS"; CORPORATE_ACTIONS="CORPORATE_ACTIONS"; ESTIMATES="ESTIMATES"
    NEWS="NEWS"; SENTIMENT="SENTIMENT"; FX="FX"; MACRO="MACRO"; OWNERSHIP="OWNERSHIP"; ETF="ETF"

class Feed(StrEnum):
    MOCK="MOCK"; LIMITED_VENUE="LIMITED_VENUE"; SIP="SIP"; FMV="FMV"
    DELAYED="DELAYED"; EOD="EOD"; FILING="FILING"; REFERENCE="REFERENCE"
    NORMALIZED="NORMALIZED"; AGGREGATED="AGGREGATED"

class Purpose(StrEnum):
    INTERNAL_RESEARCH="INTERNAL_RESEARCH"; NON_DISPLAY_COMPUTE="NON_DISPLAY_COMPUTE"
    CONTROLLED_DISPLAY="CONTROLLED_DISPLAY"; REPORT="REPORT"; PUSH="PUSH"
    AI_INFERENCE="AI_INFERENCE"; AI_TRAINING="AI_TRAINING"; CACHE="CACHE"; EXPORT="EXPORT"
    API_REDISTRIBUTION="API_REDISTRIBUTION"; WHITE_LABEL="WHITE_LABEL"

class Denied(PermissionError): pass
class InvalidData(ValueError): pass
class NoAuthorizedProvider(LookupError): pass

def utc(t:datetime):
    if t.tzinfo is None or t.utcoffset() is None:
        raise InvalidData("TIMEZONE_REQUIRED")
    return t.astimezone(timezone.utc)

def number(d:Any):
    try:
        n=Decimal(str(d))
    except Exception as e:
        raise InvalidData("INVALID_DECIMAL") from e
    if not n.is_finite():
        raise InvalidData("INVALID_DECIMAL")
    return n

@dataclass(frozen=True)
class Query:
    dataset:Dataset
    instrument_id:str
    as_of:datetime
    feed:Feed
    purpose:Purpose
    tenant_id:str
    user_id:str
    request_id:str
    max_lag_seconds:int|None=None
    start:datetime|None=None
    end:datetime|None=None
    interval:str|None=None
    adjustment:str|None=None
    session:str|None=None

    def validate(self):
        utc(self.as_of)
        if not all((self.instrument_id,self.tenant_id,self.user_id,self.request_id)):
            raise InvalidData("MISSING_ID")
        if self.max_lag_seconds is not None and self.max_lag_seconds<0:
            raise InvalidData("INVALID_MAX_AGE")
        if self.dataset is Dataset.BARS:
            if self.start is None or self.end is None or not self.interval or not self.adjustment:
                raise InvalidData("BAR_BOUNDS_REQUIRED")
            if utc(self.start)>=utc(self.end) or utc(self.end)>utc(self.as_of):
                raise InvalidData("INVALID_BAR_RANGE")

@dataclass(frozen=True)
class License:
    contract_id:str
    version:str
    provider:str
    datasets:frozenset[Dataset]
    feeds:frozenset[Feed]
    purposes:frozenset[Purpose]
    tenant_id:str
    starts_at:datetime
    expires_at:datetime
    approved:bool=False
    revoked:bool=False

    def permits(self,q:Query,at:datetime)->bool:
        return (self.approved and not self.revoked and
            utc(self.starts_at)<=utc(at)<utc(self.expires_at) and
            q.dataset in self.datasets and q.feed in self.feeds and
            q.purpose in self.purposes and q.tenant_id==self.tenant_id)

@dataclass(frozen=True)
class Evidence:
    evidence_id:str
    dataset:Dataset
    instrument_id:str
    provider:str
    source_id:str
    feed:Feed
    event_at:datetime
    available_at:datetime
    ingested_at:datetime
    revision:str
    currency:str
    payload:Mapping[str,Any]
    license_id:str
    license_version:str
    tenant_id:str
    quality:str="OK"
    is_synthetic:bool=True
    raw_sha256:str|None=None

    def validate(self,q:Query,now:datetime):
        event,avail,ingest=map(utc,(self.event_at,self.available_at,self.ingested_at))
        if not self.evidence_id or not self.source_id or not self.revision:
            raise InvalidData("LINEAGE_REQUIRED")
        if (self.dataset,self.instrument_id,self.feed,self.tenant_id)!=(q.dataset,q.instrument_id,q.feed,q.tenant_id):
            raise InvalidData("EVIDENCE_SCOPE_MISMATCH")
        if event>avail or avail>ingest or avail>utc(q.as_of) or ingest>utc(now):
            raise InvalidData("PIT_VIOLATION")
        if q.max_lag_seconds is not None and (utc(q.as_of)-event).total_seconds()>q.max_lag_seconds:
            raise InvalidData("STALE_DATA")
        if self.quality!="OK":
            raise InvalidData("QUALITY_NOT_OK")
        if self.dataset is Dataset.QUOTE:
            if self.payload.get("price_kind")!="mock" or number(self.payload.get("price"))<=0:
                raise InvalidData("INVALID_QUOTE")
        if self.dataset is Dataset.BARS:
            o,h,l,c=(number(self.payload.get(k)) for k in ("open","high","low","close"))
            v=number(self.payload.get("volume"))
            if l<=0 or not (l<=min(o,c)<=max(o,c)<=h) or v<0 or v!=v.to_integral_value():
                raise InvalidData("INVALID_BAR")

class Provider(Protocol):
    name:str
    def capabilities(self)->frozenset[tuple[Dataset,Feed]]: ...
    async def fetch(self,q:Query)->Evidence: ...

class MockProvider:
    name="mock"
    def __init__(self, fixture:Evidence):
        self.fixture=fixture
        self.calls=0
    def capabilities(self):
        return frozenset({(self.fixture.dataset,self.fixture.feed)})
    async def fetch(self,q):
        self.calls+=1
        return self.fixture

class OfflineGateway:
    """Reference deny-before-fetch + output recheck; only internal mock scope."""
    def __init__(self,providers:tuple[Provider,...],licenses:tuple[License,...],now:datetime):
        self.providers=providers
        self.licenses=licenses
        self.now=utc(now)

    def authorize(self,q:Query,provider:str)->License:
        q.validate()
        if provider!="mock" or q.feed is not Feed.MOCK or q.purpose is not Purpose.INTERNAL_RESEARCH:
            raise Denied("MOCK_INTERNAL_ONLY")
        if utc(q.as_of)>self.now:
            raise InvalidData("AS_OF_FUTURE")
        matching=[l for l in self.licenses if l.provider==provider and l.permits(q,self.now)]
        if len(matching)!=1:
            raise Denied("LICENSE_MISSING_EXPIRED_OR_AMBIGUOUS")
        return matching[0]

    async def fetch(self,q:Query)->Evidence:
        # Exact mock adapter type avoids accidental external adapters in offline reference.
        self.authorize(q,"mock")
        for provider in self.providers:
            if type(provider) is not MockProvider:
                continue
            if (q.dataset,q.feed) not in provider.capabilities():
                continue
            grant=self.authorize(q,provider.name)
            evidence=await provider.fetch(q)
            evidence.validate(q,self.now)
            if (evidence.provider,evidence.license_id,evidence.license_version)!=(provider.name,grant.contract_id,grant.version) or not evidence.is_synthetic:
                raise InvalidData("SOURCE_OR_LICENSE_MISMATCH")
            self.authorize(q,provider.name)
            return evidence
        raise NoAuthorizedProvider("NO_MATCHING_MOCK_FIXTURE")

    def render(self,q:Query,evidence:Evidence)->Evidence:
        grant=self.authorize(q,evidence.provider)
        evidence.validate(q,self.now)
        if evidence.license_id!=grant.contract_id or evidence.license_version!=grant.version or not evidence.is_synthetic:
            raise Denied("LICENSE_OR_SYNTHETIC_MISMATCH")
        return evidence
