"""Local-first intake UI for the Automotive Pentest Scope Suggestor.

Run with:  streamlit run app.py
Everything executes on your machine. The AI refinement step is optional and only
runs if you tick the box and have ANTHROPIC_API_KEY set in your environment.
"""

from __future__ import annotations

import json

import streamlit as st

from scope_suggestor import knowledge_base as kb
from scope_suggestor.ai_refiner import (is_available as ai_available,
                                        provider_summary, refine)
from scope_suggestor.models import SystemProfile
from scope_suggestor.rules_engine import build_scope, summary_counts
from scope_suggestor.template import render_markdown

st.set_page_config(page_title="Automotive Pentest Scope Suggestor",
                   page_icon="🚗", layout="wide")

st.title("🚗 Automotive Pentest Scope Suggestor")
st.caption(
    "Describe the system under test → get a standardized, reviewable pentest "
    "scope. Rules-engine baseline + optional LLM refinement. Runs locally."
)

# --- optional: load an existing profile to pre-fill the form -----------------
with st.sidebar:
    st.header("Profile")
    uploaded = st.file_uploader("Load a profile (.json)", type="json")
    loaded: dict = {}
    if uploaded is not None:
        try:
            loaded = json.loads(uploaded.read().decode("utf-8"))
            st.success("Profile loaded — fields pre-filled below.")
        except ValueError:
            st.error("That file is not valid JSON.")

    st.divider()
    st.subheader("AI refinement")
    if ai_available():
        st.success(f"LLM ready: {provider_summary()}")
    else:
        st.info("Configure an LLM provider (SCOPE_LLM_* env vars, or an API key) "
                "to enable AI refinement. Works with the public APIs, an internal "
                "gateway, or GitHub Models. Without it, the rules engine still "
                "produces a full scope.")
    use_ai = st.checkbox("Refine with LLM", value=ai_available(),
                         disabled=not ai_available())


def _ms(label, options, key, default_all=False):
    default = loaded.get(key, options if default_all else [])
    default = [d for d in default if d in options]  # guard against stale values
    return st.multiselect(label, options, default=default)


# --- intake form -------------------------------------------------------------
with st.form("intake"):
    c1, c2, c3 = st.columns(3)
    with c1:
        product_name = st.text_input("Product / component name",
                                     loaded.get("product_name", ""))
        supplier = st.text_input("Supplier", loaded.get("supplier", ""))
    with c2:
        component_type = st.selectbox(
            "Component type", kb.COMPONENT_TYPES,
            index=kb.COMPONENT_TYPES.index(loaded["component_type"])
            if loaded.get("component_type") in kb.COMPONENT_TYPES else 0)
        access = st.selectbox(
            "Test access level", kb.ACCESS_LEVELS,
            index=kb.ACCESS_LEVELS.index(loaded["test_access_level"])
            if loaded.get("test_access_level") in kb.ACCESS_LEVELS else 1)
    with c3:
        sample_units = st.number_input("Sample units", min_value=0, max_value=99,
                                       value=int(loaded.get("sample_units", 1)))
        safety_critical = st.checkbox("Safety-critical target",
                                      value=bool(loaded.get("safety_critical", False)))

    description = st.text_area("Short description", loaded.get("description", ""),
                               height=80)

    st.subheader("Attack surface")
    a, b = st.columns(2)
    with a:
        external_interfaces = _ms("External interfaces", kb.EXTERNAL_INTERFACES,
                                  "external_interfaces")
        in_vehicle_networks = _ms("In-vehicle networks", kb.IN_VEHICLE_NETWORKS,
                                  "in_vehicle_networks")
        protocols = _ms("Protocols", kb.PROTOCOLS, "protocols")
        debug_interfaces = _ms("Debug interfaces", kb.DEBUG_INTERFACES,
                               "debug_interfaces")
    with b:
        software_platforms = _ms("Software platforms", kb.SOFTWARE_PLATFORMS,
                                 "software_platforms")
        security_mechanisms = _ms("Claimed security mechanisms",
                                  kb.SECURITY_MECHANISMS, "security_mechanisms")
        backend_components = _ms("Backend components", kb.BACKEND_COMPONENTS,
                                 "backend_components")

    st.subheader("Engagement")
    d, e = st.columns(2)
    with d:
        test_environment = _ms("Test environment", kb.TEST_ENVIRONMENTS,
                               "test_environment")
        compliance_targets = _ms("Compliance targets", kb.COMPLIANCE_TARGETS,
                                 "compliance_targets")
    with e:
        assets_provided = _ms("Assets provided", kb.ASSETS, "assets_provided")
        physical_access = st.checkbox("Physical access available",
                                      value=bool(loaded.get("physical_access", True)))

    submitted = st.form_submit_button("Generate scope", type="primary")


# --- generate ----------------------------------------------------------------
if submitted:
    profile = SystemProfile(
        product_name=product_name, supplier=supplier,
        component_type=component_type, description=description,
        external_interfaces=external_interfaces,
        in_vehicle_networks=in_vehicle_networks, protocols=protocols,
        debug_interfaces=debug_interfaces, software_platforms=software_platforms,
        security_mechanisms=security_mechanisms,
        backend_components=backend_components, test_access_level=access,
        test_environment=test_environment, physical_access=physical_access,
        assets_provided=assets_provided, compliance_targets=compliance_targets,
        safety_critical=safety_critical, sample_units=int(sample_units),
    )
    doc = build_scope(profile)

    if use_ai:
        with st.spinner("Refining with Claude…"):
            result = refine(doc)
        (st.success if result.ok else st.warning)(result.reason)

    counts = summary_counts(doc)
    m1, m2, m3, m4, m5 = st.columns(5)
    m1.metric("Total areas", counts["Total"])
    m2.metric("Critical", counts["Critical"])
    m3.metric("High", counts["High"])
    m4.metric("Medium", counts["Medium"])
    m5.metric("Low", counts["Low"])

    markdown = render_markdown(doc)
    name = (product_name or "scope").lower().replace(" ", "_")

    dl1, dl2 = st.columns(2)
    dl1.download_button("⬇ Download scope (Markdown)", markdown,
                        file_name=f"{name}_scope.md", mime="text/markdown")
    dl2.download_button("⬇ Download profile (JSON)",
                        json.dumps(profile.to_dict(), indent=2),
                        file_name=f"{name}_profile.json", mime="application/json")

    st.divider()
    st.markdown(markdown)
else:
    st.info("Fill in the attack surface and click **Generate scope**. "
            "Tip: load `samples/sample_profile.json` from the sidebar to see a "
            "fully worked example.")
