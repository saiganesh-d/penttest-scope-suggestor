"""Core data models for the scope suggestor.

`SystemProfile`  -> the inputs (attack surface description) provided by the user.
`ScopeItem`      -> one recommended test area produced by the rules engine.
`ScopeDocument`  -> the assembled, renderable scope document.
"""

from __future__ import annotations

from dataclasses import dataclass, field, asdict
from enum import Enum
from typing import List


class Risk(str, Enum):
    CRITICAL = "Critical"
    HIGH = "High"
    MEDIUM = "Medium"
    LOW = "Low"


# Lower number == higher priority (used for sorting).
RISK_ORDER = {Risk.CRITICAL: 0, Risk.HIGH: 1, Risk.MEDIUM: 2, Risk.LOW: 3}


@dataclass
class SystemProfile:
    """Structured description of the system-under-test (the tool's inputs)."""

    product_name: str = ""
    supplier: str = ""
    component_type: str = ""
    description: str = ""

    external_interfaces: List[str] = field(default_factory=list)
    in_vehicle_networks: List[str] = field(default_factory=list)
    protocols: List[str] = field(default_factory=list)
    debug_interfaces: List[str] = field(default_factory=list)
    software_platforms: List[str] = field(default_factory=list)
    security_mechanisms: List[str] = field(default_factory=list)  # claimed by supplier
    backend_components: List[str] = field(default_factory=list)

    test_access_level: str = "Grey box"
    test_environment: List[str] = field(default_factory=list)
    physical_access: bool = True
    assets_provided: List[str] = field(default_factory=list)
    compliance_targets: List[str] = field(default_factory=list)
    safety_critical: bool = False
    sample_units: int = 1

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> "SystemProfile":
        known = {f for f in cls.__dataclass_fields__}  # noqa: F841 (clarity)
        return cls(**{k: v for k, v in data.items() if k in cls.__dataclass_fields__})


@dataclass
class ScopeItem:
    """A single recommended test area."""

    # `key` is a stable identifier used to de-duplicate across triggers; it is
    # not shown in the rendered document (the human-facing id is assigned later).
    key: str = ""
    id: str = ""
    category: str = ""
    title: str = ""
    objective: str = ""
    triggered_by: List[str] = field(default_factory=list)
    recommended_tests: List[str] = field(default_factory=list)
    rationale: str = ""
    standard_refs: List[str] = field(default_factory=list)
    suggested_tools: List[str] = field(default_factory=list)
    risk: Risk = Risk.MEDIUM
    notes: str = ""

    def to_dict(self) -> dict:
        d = asdict(self)
        d["risk"] = self.risk.value
        return d


@dataclass
class ScopeDocument:
    """The assembled scope document, ready to render or export."""

    profile: SystemProfile
    items: List[ScopeItem] = field(default_factory=list)
    assumptions: List[str] = field(default_factory=list)
    exclusions: List[str] = field(default_factory=list)
    prerequisites: List[str] = field(default_factory=list)
    roe_notes: List[str] = field(default_factory=list)
    ai_summary: str = ""
    ai_notes: List[str] = field(default_factory=list)
    ai_enabled: bool = False

    def categories(self) -> List[str]:
        seen: List[str] = []
        for item in self.items:
            if item.category not in seen:
                seen.append(item.category)
        return seen
