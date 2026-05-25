"""Deterministic rules engine: SystemProfile -> baseline ScopeDocument.

This is the auditable half of the hybrid approach. Given a profile, it collects
every ScopeItem whose triggering input is present, de-duplicates them (merging
the list of triggers), applies a few context-based risk adjustments, then sorts
and numbers them. It also derives standard assumptions, exclusions,
prerequisites, and rules-of-engagement notes for the document.
"""

from __future__ import annotations

import copy
from typing import Dict, List

from . import knowledge_base as kb
from .models import RISK_ORDER, Risk, ScopeDocument, ScopeItem, SystemProfile


# Category display order in the rendered document.
CATEGORY_ORDER = [
    "Governance & Documentation",
    "Attack Chains",
    "In-Vehicle Networks",
    "Diagnostics & Access Control",
    "Wireless Interfaces",
    "Wired / Media Interfaces",
    "EV Charging",
    "Hardware & Debug",
    "Firmware & Platform",
    "Cryptography & Boot",
    "Backend & Cloud",
    "Sensors & Perception",
]


def _collect(profile: SystemProfile) -> Dict[str, ScopeItem]:
    """Gather all triggered items keyed by their stable `key`, merging triggers."""
    collected: Dict[str, ScopeItem] = {}

    def add(item: ScopeItem, trigger: str) -> None:
        if item.key in collected:
            if trigger not in collected[item.key].triggered_by:
                collected[item.key].triggered_by.append(trigger)
            return
        clone = copy.deepcopy(item)
        clone.triggered_by = [trigger]
        collected[item.key] = clone

    # Baseline items are always present.
    for item in kb.BASELINE_ITEMS:
        add(item, "Baseline (always assessed)")

    # Field-driven catalogs.
    for field_name, catalog in kb.CATALOG_BY_FIELD.items():
        for value in getattr(profile, field_name):
            for item in catalog.get(value, []):
                add(item, value)

    # Combination/chain items.
    for item in kb.combination_items(profile):
        add(item, "Input combination")

    return collected


def _adjust_risk(item: ScopeItem, profile: SystemProfile) -> None:
    """Apply context-based risk nudges (safety-critical, access level)."""
    order = list(RISK_ORDER.keys())  # CRITICAL..LOW

    def bump(steps: int) -> None:
        idx = max(0, min(len(order) - 1, order.index(item.risk) - steps))
        item.risk = order[idx]

    # Safety-critical targets raise the floor on in-vehicle / chain risks.
    if profile.safety_critical and item.category in {
        "In-Vehicle Networks", "Attack Chains", "Diagnostics & Access Control",
    }:
        bump(1)

    # Pure black-box engagements slightly lower confidence on deep
    # firmware/hardware items that realistically need provided assets.
    if profile.test_access_level == "Black box" and item.category in {
        "Firmware & Platform",
    } and not profile.assets_provided:
        bump(-1)


def _sort_key(item: ScopeItem):
    cat_idx = CATEGORY_ORDER.index(item.category) if item.category in CATEGORY_ORDER else 999
    return (RISK_ORDER[item.risk], cat_idx, item.title)


def _derive_prerequisites(profile: SystemProfile) -> List[str]:
    reqs = [
        "Confirm written authorization and a defined test window before any testing.",
        f"Provide {profile.sample_units or 'an agreed number of'} representative "
        "sample unit(s) in a known-good, field-representative configuration.",
    ]
    needed = {
        "Source code": "Source code (or confirmation of black-box constraint).",
        "Firmware images": "Firmware images for the units under test.",
        "Schematics / board files": "Board schematics / layout for hardware access.",
        "Diagnostic specifications (ODX/CDD)": "Diagnostic database (ODX/CDD/A2L).",
        "TARA / threat model": "TARA / threat model for risk-aligned testing.",
        "Test credentials / keys": "Test credentials / keys for authenticated paths.",
        "API documentation": "API documentation for backend testing.",
    }
    for asset, text in needed.items():
        if asset in profile.assets_provided:
            reqs.append(text)
    if profile.backend_components:
        reqs.append("A dedicated test/staging backend environment and test accounts.")
    if any(e in profile.test_environment for e in ("Full vehicle", "HIL (Hardware-in-the-Loop) rig")):
        reqs.append("Safe test environment (HIL rig or vehicle on a controlled site).")
    return reqs


def _derive_assumptions(profile: SystemProfile) -> List[str]:
    return [
        f"Testing is performed as a {profile.test_access_level.lower()} engagement.",
        "Provided samples are representative of production hardware and software.",
        "Findings on a sample are assumed to generalize to the production fleet "
        "unit unless stated otherwise.",
        "Testing follows the agreed rules of engagement and does not target "
        "third-party services without their authorization.",
    ]


def _derive_exclusions(profile: SystemProfile) -> List[str]:
    excl = [
        "Denial-of-service against production/live backend systems.",
        "Testing against real customer data or production accounts.",
        "Physical attacks that destroy the only available sample, unless extra "
        "units are provided for destructive testing.",
    ]
    if "Camera / Sensor inputs" in profile.external_interfaces and not profile.safety_critical:
        excl.append("On-road sensor-spoofing tests requiring a moving vehicle "
                    "(handle under a separate, track-based engagement).")
    if not profile.backend_components:
        excl.append("Backend/cloud testing (no backend declared in scope).")
    return excl


def _derive_roe(profile: SystemProfile) -> List[str]:
    roe = [
        "Define and agree a single point of contact and escalation path before testing.",
        "Stop-test conditions: halt and report immediately on any safety-relevant "
        "or destructive effect.",
        "All testing on isolated benches/rigs or controlled sites — never on public roads.",
    ]
    if profile.backend_components:
        roe.append("Backend testing only against the designated test environment, "
                   "within agreed rate limits.")
    if any(i in profile.external_interfaces for i in (
        "Cellular (4G/5G)", "RKE/PKE RF (315/433/868 MHz)", "Wi-Fi",
        "Bluetooth / BLE", "V2X (C-V2X / DSRC)")):
        roe.append("RF transmission only inside shielded enclosures or licensed "
                   "facilities to avoid interfering with public spectrum.")
    return roe


def build_scope(profile: SystemProfile) -> ScopeDocument:
    """Build the deterministic baseline scope document from a profile."""
    collected = _collect(profile)
    items: List[ScopeItem] = list(collected.values())

    for item in items:
        _adjust_risk(item, profile)

    items.sort(key=_sort_key)
    for i, item in enumerate(items, start=1):
        item.id = f"S-{i:02d}"

    return ScopeDocument(
        profile=profile,
        items=items,
        assumptions=_derive_assumptions(profile),
        exclusions=_derive_exclusions(profile),
        prerequisites=_derive_prerequisites(profile),
        roe_notes=_derive_roe(profile),
    )


def summary_counts(doc: ScopeDocument) -> Dict[str, int]:
    """Risk-level tallies for a quick at-a-glance summary."""
    counts = {r.value: 0 for r in Risk}
    for item in doc.items:
        counts[item.risk.value] += 1
    counts["Total"] = len(doc.items)
    return counts
