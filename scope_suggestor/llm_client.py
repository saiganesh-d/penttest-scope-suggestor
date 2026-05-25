"""Provider-agnostic LLM client (standard library only — no SDK required).

Why this exists
---------------
The refinement layer must work against whatever endpoint is available: the public
Anthropic API, the public OpenAI API, or — most likely in a corporate setting —
an internal gateway (e.g. an org's "Nexus" proxy) or GitHub Models. Those gateways
almost always speak one of two wire formats:

  * "anthropic"  -> POST {base}/v1/messages         (Anthropic Messages API)
  * "openai"     -> POST {base}/chat/completions     (OpenAI Chat Completions API)

...just at a different base URL with a different auth header. So instead of binding
to one SDK, this module speaks both wire formats over plain HTTPS and is driven
entirely by environment variables.

Configuration (environment variables)
-------------------------------------
  SCOPE_LLM_PROVIDER   "anthropic" | "openai"  -> selects the WIRE FORMAT
                       (not the model brand: an OpenAI-format gateway can still
                       serve Claude models — set provider=openai, model=claude-...)
  SCOPE_LLM_MODEL      model / deployment name (required to actually call)
  SCOPE_LLM_BASE_URL   gateway base URL (optional; defaults to the public API)
  SCOPE_LLM_API_KEY    credential (falls back to ANTHROPIC_API_KEY / OPENAI_API_KEY
                       / GITHUB_TOKEN depending on provider)
  SCOPE_LLM_AUTH_STYLE "bearer" | "x-api-key" | "api-key" | "header:<NAME>"
                       (defaults: anthropic->x-api-key, openai->bearer)
  SCOPE_LLM_PATH       override the request path (rarely needed)
  SCOPE_LLM_EXTRA_HEADERS  JSON object of extra headers the gateway needs
  SCOPE_LLM_ANTHROPIC_VERSION  anthropic-version header (default 2023-06-01)
  SCOPE_LLM_INSECURE   "1" to skip TLS verification (corp self-signed CA only)

Backward compatibility: if none of SCOPE_LLM_* are set but ANTHROPIC_API_KEY or
OPENAI_API_KEY is present, the provider is auto-detected so existing setups keep
working with zero extra configuration.

Quick examples
--------------
  # Public Anthropic
  SCOPE_LLM_PROVIDER=anthropic  SCOPE_LLM_MODEL=claude-sonnet-4-6
  SCOPE_LLM_API_KEY=sk-ant-...

  # Internal "Nexus" gateway, OpenAI wire format, bearer token
  SCOPE_LLM_PROVIDER=openai
  SCOPE_LLM_BASE_URL=https://nexus.yourcorp.com/openai/v1
  SCOPE_LLM_MODEL=nexus-gpt-4o   SCOPE_LLM_API_KEY=...

  # Internal "Nexus Claude", Anthropic wire format
  SCOPE_LLM_PROVIDER=anthropic
  SCOPE_LLM_BASE_URL=https://nexus.yourcorp.com/anthropic
  SCOPE_LLM_MODEL=nexus-claude-3.7   SCOPE_LLM_API_KEY=...

  # GitHub Models (OpenAI-compatible)
  SCOPE_LLM_PROVIDER=openai
  SCOPE_LLM_BASE_URL=https://models.github.ai/inference
  SCOPE_LLM_MODEL=openai/gpt-4o   SCOPE_LLM_API_KEY=<github-token>
"""

from __future__ import annotations

import json
import os
import ssl
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from typing import Dict, Optional

_DEFAULT_BASE = {
    "anthropic": "https://api.anthropic.com",
    "openai": "https://api.openai.com/v1",
}
_DEFAULT_PATH = {
    "anthropic": "/v1/messages",
    "openai": "/chat/completions",
}
_DEFAULT_AUTH = {
    "anthropic": "x-api-key",
    "openai": "bearer",
}
_KEY_FALLBACKS = {
    "anthropic": ["ANTHROPIC_API_KEY"],
    "openai": ["OPENAI_API_KEY", "GITHUB_TOKEN"],
}


class LLMError(RuntimeError):
    """Raised on any failure to obtain a completion."""


@dataclass
class LLMConfig:
    provider: str            # "anthropic" | "openai" (wire format)
    model: str
    api_key: str
    base_url: str
    path: str
    auth_style: str
    extra_headers: Dict[str, str] = field(default_factory=dict)
    anthropic_version: str = "2023-06-01"
    insecure: bool = False

    @property
    def url(self) -> str:
        return self.base_url.rstrip("/") + self.path

    @classmethod
    def from_env(cls) -> Optional["LLMConfig"]:
        provider = (os.environ.get("SCOPE_LLM_PROVIDER") or "").strip().lower()

        # Auto-detect provider for zero-config backward compatibility.
        if not provider:
            if os.environ.get("ANTHROPIC_API_KEY"):
                provider = "anthropic"
            elif os.environ.get("OPENAI_API_KEY"):
                provider = "openai"
            else:
                return None
        if provider not in _DEFAULT_BASE:
            return None

        api_key = os.environ.get("SCOPE_LLM_API_KEY", "")
        if not api_key:
            for name in _KEY_FALLBACKS[provider]:
                if os.environ.get(name):
                    api_key = os.environ[name]
                    break
        if not api_key:
            return None

        model = os.environ.get("SCOPE_LLM_MODEL") or os.environ.get(
            "ANTHROPIC_MODEL",
            "claude-sonnet-4-6" if provider == "anthropic" else "gpt-4o",
        )

        extra: Dict[str, str] = {}
        raw_extra = os.environ.get("SCOPE_LLM_EXTRA_HEADERS")
        if raw_extra:
            try:
                parsed = json.loads(raw_extra)
                if isinstance(parsed, dict):
                    extra = {str(k): str(v) for k, v in parsed.items()}
            except ValueError:
                pass  # ignore malformed extra headers rather than fail hard

        return cls(
            provider=provider,
            model=model,
            api_key=api_key,
            base_url=os.environ.get("SCOPE_LLM_BASE_URL", _DEFAULT_BASE[provider]),
            path=os.environ.get("SCOPE_LLM_PATH", _DEFAULT_PATH[provider]),
            auth_style=(os.environ.get("SCOPE_LLM_AUTH_STYLE") or _DEFAULT_AUTH[provider]).lower(),
            extra_headers=extra,
            anthropic_version=os.environ.get("SCOPE_LLM_ANTHROPIC_VERSION", "2023-06-01"),
            insecure=os.environ.get("SCOPE_LLM_INSECURE") in ("1", "true", "True"),
        )

    def describe(self) -> str:
        return f"{self.provider} wire @ {self.url} (model={self.model})"


def is_configured() -> bool:
    return LLMConfig.from_env() is not None


def _auth_headers(cfg: LLMConfig) -> Dict[str, str]:
    style = cfg.auth_style
    if style == "bearer":
        return {"Authorization": f"Bearer {cfg.api_key}"}
    if style == "x-api-key":
        return {"x-api-key": cfg.api_key}
    if style == "api-key":
        return {"api-key": cfg.api_key}
    if style.startswith("header:"):
        return {style.split(":", 1)[1]: cfg.api_key}
    # Unknown style: fall back to bearer.
    return {"Authorization": f"Bearer {cfg.api_key}"}


def _build_payload(cfg: LLMConfig, system: str, user: str, max_tokens: int) -> dict:
    if cfg.provider == "anthropic":
        return {
            "model": cfg.model,
            "max_tokens": max_tokens,
            "system": [{
                "type": "text",
                "text": system,
                "cache_control": {"type": "ephemeral"},  # cache static instructions
            }],
            "messages": [{"role": "user", "content": user}],
        }
    # openai-compatible
    return {
        "model": cfg.model,
        "max_tokens": max_tokens,
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
    }


def _extract_text(cfg: LLMConfig, data: dict) -> str:
    if cfg.provider == "anthropic":
        blocks = data.get("content", []) or []
        return "".join(b.get("text", "") for b in blocks if b.get("type") == "text")
    choices = data.get("choices", []) or []
    if choices:
        return (choices[0].get("message", {}) or {}).get("content", "") or ""
    return ""


def complete(system: str, user: str, max_tokens: int = 1500,
             timeout: float = 60.0) -> str:
    """Return the model's text completion, or raise LLMError."""
    cfg = LLMConfig.from_env()
    if cfg is None:
        raise LLMError("No LLM provider configured (set SCOPE_LLM_* or an API key).")

    headers = {"content-type": "application/json", "accept": "application/json"}
    headers.update(_auth_headers(cfg))
    if cfg.provider == "anthropic":
        headers["anthropic-version"] = cfg.anthropic_version
    headers.update(cfg.extra_headers)

    body = json.dumps(_build_payload(cfg, system, user, max_tokens)).encode("utf-8")
    req = urllib.request.Request(cfg.url, data=body, headers=headers, method="POST")

    ctx = ssl.create_default_context()
    if cfg.insecure:
        ctx.check_hostname = False
        ctx.verify_mode = ssl.CERT_NONE

    try:
        with urllib.request.urlopen(req, timeout=timeout, context=ctx) as resp:
            data = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", "replace")[:300] if exc.fp else ""
        raise LLMError(f"HTTP {exc.code} from {cfg.url}: {detail}") from exc
    except urllib.error.URLError as exc:
        raise LLMError(f"Network error reaching {cfg.url}: {exc.reason}") from exc
    except (ValueError, TimeoutError) as exc:
        raise LLMError(f"Bad/late response from {cfg.url}: {exc}") from exc

    text = _extract_text(cfg, data)
    if not text:
        raise LLMError(f"Empty completion from {cfg.url} (unexpected response shape).")
    return text
