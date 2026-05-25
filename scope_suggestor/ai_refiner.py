"""Optional LLM refinement layer (the "hybrid" half).

The rules engine produces an auditable baseline. This module optionally sends
that baseline to an LLM to (a) write a concise executive summary and (b) surface
profile-specific gaps or over-scope the deterministic rules may have missed.

Design choices:
  * Provider-agnostic. Works against the public Anthropic/OpenAI APIs or an
    internal gateway (e.g. a corporate "Nexus" proxy) / GitHub Models — see
    `llm_client.py`. No SDK is required (stdlib HTTP only).
  * Fully optional. With no provider configured, this is a no-op and the baseline
    document is returned unchanged. The tool stays usable fully offline.
  * Non-destructive. The LLM never deletes baseline items; it only *adds* notes
    and a summary, so the auditable core is preserved.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from typing import List, Optional

from . import llm_client
from .models import ScopeDocument
from .template import render_markdown

_SYSTEM = """You are a senior automotive cybersecurity consultant reviewing a \
penetration-test scope for a third-party supplier component. You work to ISO/SAE \
21434 and UNECE R155/R156.

You are given a baseline scope that was generated deterministically from the \
declared attack surface. Your job is to add expert judgment on top of it, never \
to replace it.

Return ONLY a JSON object with exactly these keys:
  "summary": a 2-4 sentence executive summary of the testing focus and the \
highest-risk areas for this specific component.
  "additional_considerations": an array of short strings — concrete test areas, \
attack chains, or edge cases that are specific to THIS profile and are missing or \
under-emphasized in the baseline. Prefer depth over restating the baseline.
  "possible_over_scope": an array of short strings — baseline items that may be \
unnecessary or low-value given the declared profile and constraints, each with a \
one-clause reason.

Be specific to the declared interfaces, protocols, and platform. Do not invent \
interfaces that were not declared. If you have nothing useful for an array, \
return an empty array."""


@dataclass
class RefineResult:
    ok: bool
    reason: str = ""


def is_available() -> bool:
    """True if any LLM provider is configured (env-driven)."""
    return llm_client.is_configured()


def provider_summary() -> str:
    """Human-readable description of the active provider, or a hint if none."""
    cfg = llm_client.LLMConfig.from_env()
    return cfg.describe() if cfg else "no LLM provider configured"


def refine(doc: ScopeDocument, timeout: float = 60.0) -> RefineResult:
    """Refine `doc` in place. Returns a RefineResult describing what happened."""
    if not llm_client.is_configured():
        return RefineResult(False, "No LLM provider configured — using rules-only output.")

    user_content = (
        "Here is the deterministically generated baseline scope to review.\n\n"
        f"{render_markdown(doc)}"
    )

    try:
        text = llm_client.complete(_SYSTEM, user_content, max_tokens=1500, timeout=timeout)
    except llm_client.LLMError as exc:
        return RefineResult(False, f"{exc} — using rules-only output.")

    parsed = _parse(text)
    if parsed is None:
        # Couldn't parse JSON; still surface the raw text rather than lose it.
        doc.ai_summary = text.strip()[:800]
        doc.ai_enabled = True
        return RefineResult(True, "LLM responded (unstructured).")

    doc.ai_summary = parsed.get("summary", "").strip()
    notes: List[str] = []
    for consid in parsed.get("additional_considerations", []) or []:
        notes.append(f"Consider: {consid}")
    for over in parsed.get("possible_over_scope", []) or []:
        notes.append(f"Possible over-scope: {over}")
    doc.ai_notes = notes
    doc.ai_enabled = True
    return RefineResult(True, f"Refined via {provider_summary()}.")


def _parse(text: str) -> Optional[dict]:
    """Extract a JSON object from the model response, tolerating code fences."""
    text = text.strip()
    if text.startswith("```"):
        text = text.split("```", 2)[1]
        if text.startswith("json"):
            text = text[4:]
        text = text.strip().rstrip("`").strip()
    try:
        return json.loads(text)
    except (ValueError, TypeError):
        start, end = text.find("{"), text.rfind("}")
        if 0 <= start < end:
            try:
                return json.loads(text[start:end + 1])
            except ValueError:
                return None
        return None
