# Automotive Pentest Scope Suggestor

A **local-first** tool that turns a structured description of an automotive
system-under-test (interfaces, networks, protocols, debug ports, claimed
defenses, backend) into a **standardized, reviewable penetration-test scope
document**.

It exists to cut the time spent reviewing third-party supplier pentest scope
documents: generate a recommended baseline scope, then use the built-in
**reviewer checklist** to compare a supplier's submitted scope against it and
spot the gaps.

## How it works (hybrid)

1. **Rules engine (always on, offline, auditable).** A curated automotive
   knowledge base maps each declared input to concrete test areas, each with an
   objective, recommended tests, rationale, suggested tooling, a default risk
   rating, and standards traceability (ISO/SAE 21434, UNECE R155/R156, ISO 14229,
   ISO 13400, ISO 15118).
2. **AI refinement (optional, provider-agnostic).** If an LLM provider is
   configured, the model reviews the baseline and *adds* an executive summary plus
   profile-specific gap notes and possible over-scope. It never deletes baseline
   items, so the deterministic core stays intact. Without a provider, the tool is
   fully functional offline. The LLM client uses **stdlib HTTP — no SDK** — and
   works against the public Anthropic/OpenAI APIs, an **internal gateway** (e.g. a
   corporate "Nexus" proxy), or **GitHub Models**.

## Quick start

### Web UI (recommended)
```powershell
.\run.ps1                 # installs streamlit on first run, opens the local UI
```
Then load `samples/sample_profile.json` from the sidebar to see a worked example,
or fill in the form and click **Generate scope**. Download the result as Markdown
(scope) or JSON (reusable profile).

### Command line (no extra install needed)
```powershell
.\run.ps1 -Cli                                            # sample -> stdout
python -m scope_suggestor.cli samples\sample_profile.json -o scope.md
python -m scope_suggestor.cli my_profile.json -o scope.md --ai   # with Claude
```

### Tests
```powershell
.\run.ps1 -Test
```

## Enabling AI refinement (no SDK needed)

The refinement layer is configured entirely through `SCOPE_LLM_*` environment
variables. `SCOPE_LLM_PROVIDER` selects the **wire format** (`anthropic` or
`openai`), *not* the model brand — an OpenAI-format gateway can still serve Claude
models. You need three things from your provider: base URL, wire format, and auth
header style.

```powershell
# Public Anthropic API
$env:SCOPE_LLM_PROVIDER = "anthropic"
$env:SCOPE_LLM_MODEL    = "claude-sonnet-4-6"
$env:SCOPE_LLM_API_KEY  = "sk-ant-..."

# Internal gateway, OpenAI wire format (typical for an org "nexus_gpt")
$env:SCOPE_LLM_PROVIDER = "openai"
$env:SCOPE_LLM_BASE_URL = "https://nexus.yourcorp.com/openai/v1"
$env:SCOPE_LLM_MODEL    = "nexus-gpt-4o"
$env:SCOPE_LLM_API_KEY  = "<token>"
# $env:SCOPE_LLM_AUTH_STYLE = "api-key"   # if the gateway expects an 'api-key' header
# $env:SCOPE_LLM_EXTRA_HEADERS = '{"X-Org":"abc"}'   # any extra headers it requires

# Internal "nexus claude" (Anthropic wire format)
$env:SCOPE_LLM_PROVIDER = "anthropic"
$env:SCOPE_LLM_BASE_URL = "https://nexus.yourcorp.com/anthropic"
$env:SCOPE_LLM_MODEL    = "nexus-claude-3.7"
$env:SCOPE_LLM_API_KEY  = "<token>"

# GitHub Models (OpenAI-compatible)
$env:SCOPE_LLM_PROVIDER = "openai"
$env:SCOPE_LLM_BASE_URL = "https://models.github.ai/inference"
$env:SCOPE_LLM_MODEL    = "openai/gpt-4o"
$env:SCOPE_LLM_API_KEY  = "<github-token>"
```

| Variable | Purpose |
|---|---|
| `SCOPE_LLM_PROVIDER` | Wire format: `anthropic` or `openai` |
| `SCOPE_LLM_MODEL` | Model / deployment name |
| `SCOPE_LLM_BASE_URL` | Gateway base URL (defaults to the public API) |
| `SCOPE_LLM_API_KEY` | Credential (falls back to `ANTHROPIC_API_KEY`/`OPENAI_API_KEY`/`GITHUB_TOKEN`) |
| `SCOPE_LLM_AUTH_STYLE` | `bearer` / `x-api-key` / `api-key` / `header:<NAME>` |
| `SCOPE_LLM_EXTRA_HEADERS` | JSON object of extra headers |
| `SCOPE_LLM_INSECURE` | `1` to skip TLS verify (corporate self-signed CA only) |

> **GitHub Copilot note:** the Copilot IDE assistant is not a general-purpose
> backend API for your own apps. For programmatic access, **GitHub Models**
> (OpenAI-compatible, shown above) is the supported path.

If you don't yet know your gateway's base URL / wire format / auth, leave AI off —
the rules engine produces the full scope on its own — and switch it on later by
setting these variables.

## Project layout
```
app.py                      Streamlit local UI (intake form -> document)
run.ps1                     Windows launcher (UI / -Cli / -Test)
requirements.txt            Optional deps (streamlit, anthropic)
scope_suggestor/
  models.py                 SystemProfile, ScopeItem, ScopeDocument
  knowledge_base.py         Vocabularies + automotive rule catalogs (edit here)
  rules_engine.py           Profile -> baseline ScopeDocument
  llm_client.py             Provider-agnostic LLM client (stdlib HTTP, any gateway)
  ai_refiner.py             Optional LLM refinement (graceful no-op w/o provider)
  template.py               Standardized Markdown template + reviewer checklist
  cli.py                    Command-line interface
samples/
  sample_profile.json       Example TCU profile
  sample_scope.md           Example generated scope
tests/
  test_rules_engine.py      Engine + renderer tests
```

## Extending the knowledge base
All domain knowledge lives in `scope_suggestor/knowledge_base.py` as plain Python
data, so it is easy to review and diff. To add coverage:

- Add a value to the relevant vocabulary list (e.g. `EXTERNAL_INTERFACES`) so it
  appears in the form, then
- Add matching `ScopeItem`(s) to the corresponding catalog dict (e.g.
  `INTERFACE_RULES`) keyed by that exact value.
- For rules that depend on a *combination* of inputs, extend
  `combination_items()`.

Each `ScopeItem` needs a unique stable `key` (tests enforce uniqueness).

## Scope & limitations
This produces a **data-driven recommendation**, not an approved scope. A
qualified reviewer must validate it against the actual system, the TARA, and the
engagement constraints before sign-off. The tool assumes authorized testing only.
