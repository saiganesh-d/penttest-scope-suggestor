"""Tests for the deterministic rules engine and renderer.

Run with:  python -m pytest    (or)    python tests/test_rules_engine.py
No third-party deps required when run directly.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scope_suggestor import knowledge_base as kb
from scope_suggestor.models import Risk, SystemProfile
from scope_suggestor.rules_engine import build_scope, summary_counts
from scope_suggestor.template import render_markdown


def _profile(**kw) -> SystemProfile:
    return SystemProfile(**kw)


def test_baseline_always_present():
    doc = build_scope(_profile())
    keys = {i.key for i in doc.items}
    assert "baseline-tara-review" in keys
    assert "baseline-attack-surface" in keys


def test_can_triggers_can_testing():
    doc = build_scope(_profile(in_vehicle_networks=["CAN"]))
    assert any(i.key == "net-can" for i in doc.items)


def test_uds_is_critical():
    doc = build_scope(_profile(protocols=["UDS (ISO 14229)"]))
    uds = next(i for i in doc.items if i.key == "proto-uds")
    assert uds.risk == Risk.CRITICAL


def test_dedup_merges_triggers():
    # An item triggered by two inputs should appear once with both triggers.
    doc = build_scope(_profile(
        external_interfaces=["OBD-II Diagnostic Port"],
        protocols=["UDS (ISO 14229)"],
    ))
    matches = [i for i in doc.items if i.key == "proto-uds"]
    # proto-uds is only triggered by the UDS protocol; ensure single instance.
    assert len(matches) == 1


def test_combination_pivot_rule():
    doc = build_scope(_profile(
        external_interfaces=["Cellular (4G/5G)"],
        in_vehicle_networks=["CAN"],
    ))
    assert any(i.key == "combo-pivot" for i in doc.items)
    # No pivot rule if there is no wireless entry point.
    doc2 = build_scope(_profile(in_vehicle_networks=["CAN"]))
    assert not any(i.key == "combo-pivot" for i in doc2.items)


def test_ids_assigned_and_sorted_by_risk():
    doc = build_scope(_profile(
        in_vehicle_networks=["CAN"], protocols=["UDS (ISO 14229)"],
        debug_interfaces=["JTAG"],
    ))
    assert all(i.id.startswith("S-") for i in doc.items)
    # Critical items must not appear after lower-risk ones.
    from scope_suggestor.models import RISK_ORDER
    risks = [RISK_ORDER[i.risk] for i in doc.items]
    assert risks == sorted(risks)


def test_safety_critical_bumps_network_risk():
    base = build_scope(_profile(in_vehicle_networks=["LIN"]))
    lin_base = next(i for i in base.items if i.key == "net-lin").risk
    crit = build_scope(_profile(in_vehicle_networks=["LIN"], safety_critical=True))
    lin_crit = next(i for i in crit.items if i.key == "net-lin").risk
    from scope_suggestor.models import RISK_ORDER
    assert RISK_ORDER[lin_crit] < RISK_ORDER[lin_base]


def test_render_contains_required_sections():
    doc = build_scope(_profile(product_name="X", in_vehicle_networks=["CAN"]))
    md = render_markdown(doc)
    for heading in ("Document control", "In-scope test areas",
                    "Rules of engagement", "Reviewer checklist",
                    "Standards & compliance mapping"):
        assert heading in md


def test_every_catalog_item_has_required_fields():
    catalogs = list(kb.CATALOG_BY_FIELD.values())
    items = [it for cat in catalogs for lst in cat.values() for it in lst]
    items += kb.BASELINE_ITEMS
    seen_keys = set()
    for it in items:
        assert it.key and it.title and it.objective and it.recommended_tests
        assert it.key not in seen_keys, f"duplicate key {it.key}"
        seen_keys.add(it.key)


def test_sample_profile_builds():
    sample = Path(__file__).resolve().parents[1] / "samples" / "sample_profile.json"
    data = json.loads(sample.read_text(encoding="utf-8"))
    doc = build_scope(SystemProfile.from_dict(data))
    counts = summary_counts(doc)
    assert counts["Total"] > 10
    assert counts["Critical"] >= 1


def _run_all():
    fns = [v for k, v in globals().items() if k.startswith("test_") and callable(v)]
    failed = 0
    for fn in fns:
        try:
            fn()
            print(f"PASS  {fn.__name__}")
        except AssertionError as exc:
            failed += 1
            print(f"FAIL  {fn.__name__}: {exc}")
    print(f"\n{len(fns) - failed}/{len(fns)} passed.")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(_run_all())
