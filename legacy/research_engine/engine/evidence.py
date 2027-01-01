"""Canonical evidence DAG. Hashes detect alterations, not truth or privileged rewriting."""
from __future__ import annotations
import hashlib
import json
import math
from typing import Any

def canonical(x: Any) -> str:
    return json.dumps(x, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)

def digest(x: Any) -> str:
    return hashlib.sha256(canonical(x).encode("utf-8")).hexdigest()

def file_digest(path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()

class Evidence:
    def __init__(self, as_of: str):
        self.as_of = as_of
        self.items: dict[str, dict] = {}

    def add(self, key: str, value, unit: str, period: str, available_at: str,
            *, kind: str, source: str, inputs=(), operator=None) -> str:
        if key in self.items:
            raise ValueError("duplicate evidence id")
        if available_at > self.as_of:
            raise ValueError("future evidence")
        if not unit or not period or any(i not in self.items for i in inputs):
            raise ValueError("invalid evidence dependency or dimension")
        if isinstance(value, float) and not math.isfinite(value):
            raise ValueError("nonfinite")
        row = dict(id=key, value=value, unit=unit, period=period, available_at=available_at,
                   kind=kind, source=source, source_license="synthetic; prototype use only",
                   inputs=list(inputs), operator=operator)
        row["hash"] = digest(row)
        self.items[key] = row
        return key

    def value(self, key: str):
        return self.items[key]["value"]

    def derived(self, key, value, unit, period, inputs, operator):
        return self.add(key, value, unit, period, max(self.items[x]["available_at"] for x in inputs),
                        kind="computed", source="local:engine/" + operator, inputs=inputs,
                        operator=operator + "@1.0.0")

    def assumption(self, key, value, unit, description):
        return self.add(key, value, unit, description, self.as_of,
                        kind="assumption", source="local:mock_assumptions/v1")

def validate_graph(items: list[dict], as_of: str) -> None:
    seen = set()
    by_id = {}
    for item in items:
        row = {k:v for k,v in item.items() if k != "hash"}
        if item["hash"] != digest(row) or item["id"] in seen:
            raise ValueError("evidence hash or duplicate")
        if item["available_at"] > as_of or not item["unit"] or not item["period"]:
            raise ValueError("future or invalid dimension")
        if any(x not in seen for x in item["inputs"]):
            raise ValueError("unknown/cyclic dependency")
        if item["kind"] == "computed":
            if not item["inputs"] or not item["operator"]:
                raise ValueError("untraceable computation")
            if item["available_at"] != max(by_id[x]["available_at"] for x in item["inputs"]):
                raise ValueError("derived timestamp mismatch")
        seen.add(item["id"])
        by_id[item["id"]] = item
