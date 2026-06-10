# 66degrees Innovation Team — Full Interview Prep (45 min)

Tailored to the JD + the interviewer feedback sheet you saw. Everything below is mapped to YOUR experience (VMS, TARA chatbot, RAG platform) so you answer from real projects, not theory.

---

## 0. Predicted Interview Structure (45 min)

| Time | Segment | What they're scoring |
|------|---------|----------------------|
| 0–5 min | Intro + "walk me through your background" | Conciseness (keep it to 90 seconds) |
| 5–30 min | One open-ended design/data-modeling problem | Requirement gathering, data modeling, simplicity, collaboration |
| 30–40 min | Rapid-fire technical (Python, React, GCP, GenAI) | Depth + breadth |
| 40–45 min | Your questions | Curiosity, product thinking |

**Your 90-second intro (memorize the shape):**
"I'm a Senior Software Engineer at Mercedes-Benz R&D with ~4 years of experience across Python full-stack and AI platforms. Two things define my work: I built a production vulnerability management system end-to-end — data pipelines ingesting NVD/CVE feeds, data modeling for 3,500+ CVEs, FastAPI backend, React frontend — and I built an on-prem RAG/LLM platform using LLaMA 3 and FAISS for secure enterprise document Q&A. I like ambiguous, zero-to-one problems, which is why this Innovation team role caught my attention."

---

## 1. THE MAIN PROBLEM — Most Likely Scenarios (25 min block)

The previous candidate failed on data modeling + problem structuring. Given this JD (data engineering + dashboards + GenAI MVPs), expect ONE of these four. Practice all four out loud.

### Universal answering framework (USE THIS EVERY TIME)

1. **Clarify (3–4 min):** Ask 4–6 questions BEFORE proposing anything.
2. **Restate:** "So to summarize, we need X for Y users with Z constraints. Correct?"
3. **Entities first:** Name the core data entities and relationships BEFORE any technology.
4. **Simple architecture:** Propose the boring, simple version first.
5. **Then scale:** "If volume grows to X, here's what I'd change."
6. **Invite challenge:** "Where would you like me to go deeper?"

---

### Scenario A: "Design an analytics platform/dashboard for a client" (MOST LIKELY)

**Example prompt they might give:**
"A retail client has sales data coming from store POS systems (daily CSV dumps), an e-commerce API, and clickstream events. They want a dashboard for executives showing sales trends. Design it end-to-end."

**Clarifying questions to ask:**
- Who are the users and how fresh must data be? (Daily batch vs near-real-time changes everything)
- Data volume? (GBs/day vs TBs/day)
- What decisions will execs make from it? (Determines metrics: revenue by region/product/time?)
- Historical depth needed? (Affects partitioning, cost)
- Any existing cloud platform? (They'll say GCP)

**Data model (say this BEFORE tools):**
- **Fact table:** `fact_sales` — grain = one line item per transaction. Columns: date_key, store_key, product_key, customer_key, quantity, unit_price, total_amount.
- **Dimension tables:** `dim_date`, `dim_store`, `dim_product`, `dim_customer`.
- This is a **star schema** — denormalized dimensions, optimized for analytical reads.
- Mention grain explicitly: "The first decision in any fact table is the grain — I'd pick transaction line item."

**Pipeline (simple version first):**
```
POS CSVs → GCS bucket (landing zone)
E-comm API → Cloud Run job (scheduled pull)
Clickstream → Pub/Sub → BigQuery streaming (only if real-time needed; else batch)

GCS → BigQuery raw tables (ELT: load raw, transform inside BigQuery with SQL)
Raw → staging → star schema marts (scheduled queries or dbt)
Orchestration: Cloud Composer (Airflow) or simple Cloud Scheduler for MVP
```

**Serving layer:**
- FastAPI service on Cloud Run exposing aggregate endpoints (pre-aggregated where possible)
- React dashboard: charts (Recharts), date-range filters, drill-downs
- Cache hot aggregates (Redis/Memorystore) if exec dashboard hammers same queries

**Scaling/quality talking points:**
- Partition `fact_sales` by date, cluster by store_id → cuts BigQuery scan costs
- Idempotent loads: each CSV load keyed by file name + date; re-runs don't duplicate
- Data quality checks at staging: row counts, null checks, schema validation
- Late-arriving data: process by event date, not load date

**Tie to your experience:** "This mirrors my VMS pipeline — I ingest NVD CVE feeds, transform them through staging, and serve a React dashboard over 3,500+ CVEs. I optimized that sync from 16 hours to 4 by batching and restructuring the data model."

---

### Scenario B: "Design a GenAI document Q&A MVP for an enterprise client" (YOUR HOME TURF)

**Example prompt:**
"A legal/finance client wants employees to ask questions over thousands of internal PDFs. Data can't leave their environment. Design an MVP in 4 weeks."

**Clarifying questions:**
- Data sensitivity — can we use hosted APIs (Vertex AI/Gemini) or must it be self-hosted? 
- Document types/volume? Update frequency?
- Accuracy bar — is a wrong answer dangerous? (Determines citation requirements + eval rigor)
- Who are the users, expected concurrency?
- Success metric for the MVP? (Answer quality? Adoption? Time saved?)

**Architecture (you've literally built this):**
```
Ingestion: PDF/docx parsing → chunking (500–1000 tokens, ~10–15% overlap,
           respect section boundaries) → metadata (source, page, dept)
Embedding: embedding model → vector store (FAISS for MVP / Vertex Vector Search on GCP)
Retrieval: top-k similarity + metadata filtering; hybrid (BM25 + vector) if exact
           terms matter (legal/finance — it does)
Generation: LLM with retrieved context + citations; strict prompt: "answer only
            from context, say 'I don't know' otherwise"
UI: React chat with source citations (page-level links build trust)
```

**Differentiators to mention (most candidates can't):**
- Chunking strategy matters more than model choice for RAG quality
- Evaluation: build a golden Q&A set (50–100 pairs), measure retrieval hit rate and answer faithfulness before/after changes
- Hallucination control: citations mandatory, retrieval confidence threshold, "I don't know" path
- On-prem vs API tradeoff: "I run LLaMA 3 + FAISS fully on-prem at Mercedes-Benz because automotive data can't leave; on GCP I'd use Vertex AI Gemini + Vector Search to ship faster"
- Cost/latency: smaller model + good retrieval beats bigger model + bad retrieval

---

### Scenario C: Pure data modeling exercise

**Example prompt:** "Model the database for a food delivery app / ride sharing / e-commerce orders."

**Approach:**
1. List entities: User, Restaurant, MenuItem, Order, OrderItem, DeliveryPartner, Payment
2. Relationships: Order→OrderItem is 1:N; MenuItem↔Order is M:N resolved through OrderItem
3. Key decisions to verbalize:
   - **Price snapshot:** store `unit_price` on OrderItem, not just FK to MenuItem (prices change; orders are history)
   - **Status as enum + audit table** (`order_status_history`) — they love this; it shows you think about state over time (you built exactly this: CVE journey/history tracking)
   - Indexes on FK columns and common query paths
4. OLTP vs OLAP: "This normalized model is for the transactional system. For analytics I'd build a separate star schema — fact_orders with dims."

**The M:N pattern is your friend:** "In my VMS I modeled CPE-to-CVE as many-to-many through a relationship table, which let me do CVE inheritance across releases efficiently."

### Scenario D: "How would you prototype X in 2 weeks?" (Innovation team special)

They may test MVP thinking: "Client wants an AI tool that does X — what do you build in 2 weeks?"
- Week 1: thinnest end-to-end slice (one data source, one happy path, ugly UI)
- Week 2: the ONE differentiating feature + demo polish
- Explicitly cut: auth, multi-tenancy, edge cases — "I'd note these as productionization items"
- "For an accelerator, time-to-demo is the metric. I'd rather show a working slice than a complete design doc."

---

## 2. Data Engineering Rapid-Fire (their #1 screening area)

**Q: ETL vs ELT — difference and when?**
ETL transforms before loading (legacy, when warehouse compute was expensive or data must be cleaned/masked pre-load). ELT loads raw data into the warehouse and transforms there with SQL — the modern default with BigQuery/Snowflake because warehouse compute is cheap and elastic, and you keep raw data for reprocessing. "My CVE pipeline is effectively ELT: I land raw NVD JSON, then transform into my relational model."

**Q: Star schema vs snowflake schema? Fact vs dimension?**
Star: central fact table (events/measurements, numeric measures, FKs) surrounded by denormalized dimension tables (descriptive context). Snowflake normalizes dimensions into sub-tables — saves storage, costs joins; star is preferred for analytics simplicity. Fact = "what happened" (sale, click), dimension = "who/what/where/when."

**Q: What is the grain of a fact table?**
The level of detail one row represents (e.g., one order line item, one page view). First and most important design decision — everything else follows.

**Q: BigQuery — why is it fast? Partitioning vs clustering?**
Columnar storage (reads only needed columns), massively parallel execution, separation of storage and compute. **Partitioning** physically divides a table (usually by date) so queries scan only relevant partitions — directly cuts cost since BigQuery bills by bytes scanned. **Clustering** sorts data within partitions by chosen columns (e.g., customer_id) to speed filtered queries. Pattern: partition by date, cluster by the most-filtered column.

**Q: How do you make a pipeline idempotent?**
Re-running produces the same result: use natural keys/file IDs for dedup, MERGE/upsert instead of blind INSERT, overwrite the target partition for that date rather than appending, track processed files in a manifest. "My NVD sync is idempotent — re-syncing a date range upserts by CVE ID."

**Q: Incremental load vs full load? How do you do CDC?**
Full load = reload everything (simple, fine for small dims). Incremental = only new/changed rows using a watermark (updated_at timestamp or sequence ID). CDC = capturing row-level changes from source DB logs (e.g., Datastream on GCP). Mention late-arriving data: process on event time, allow a lookback window.

**Q: Slowly Changing Dimensions?**
SCD Type 1 = overwrite (no history). Type 2 = add a new row with effective_from/effective_to + is_current flag (preserves history — needed when, e.g., a customer changes region and you must report historical sales under the old region).

**Q: Batch vs streaming — when?**
Default to batch (simpler, cheaper, easier to debug). Stream only when the business decision needs sub-minute data (fraud, ops monitoring). On GCP: Pub/Sub → Dataflow → BigQuery, or Pub/Sub → BigQuery direct subscription for simple cases. *This "default to simple" answer directly addresses the feedback-sheet rubric.*

**Q: How do you ensure data quality?**
Checks at each stage: schema validation at ingestion, row-count reconciliation source vs target, null/range checks on key columns, freshness checks (alert if no data by 6am), quarantine bad rows instead of failing the whole load. Tools: dbt tests / Great Expectations, or plain SQL checks for MVP.

**Q: Orchestration?**
Cloud Composer (managed Airflow) for DAGs with dependencies, retries, backfills. For a simple MVP: Cloud Scheduler + Cloud Run jobs. Know Airflow words: DAG, task, sensor, backfill.

**Q: A query/pipeline is slow — how do you debug?**
Sequence: check what's scanned (partition pruning working?), look at the query plan, reduce data early (filter/aggregate before join), check join skew, pre-aggregate into a mart for repeated dashboard queries. Your story: "16–18 hour sync → 4 hours: profiled it, found N+1 API and row-by-row inserts, moved to batched fetches and bulk upserts, restructured the M2M model."

---

## 3. Python Rapid-Fire

**Q: How do you process a 10 GB file that doesn't fit in memory?**
Stream it: iterate line-by-line or in chunks (`pandas.read_csv(chunksize=...)`), use generators so only one chunk lives in memory, aggregate incrementally. For real scale, push to the warehouse and use SQL instead.

**Q: Generators vs lists?**
Generators are lazy — yield items one at a time, O(1) memory; lists materialize everything. Use generators in pipelines: `(transform(row) for row in reader)`.

**Q: GIL — threading vs multiprocessing vs asyncio?**
GIL = one thread executes Python bytecode at a time. **asyncio/threading** → I/O-bound work (API calls, DB) since the GIL releases on I/O. **multiprocessing** → CPU-bound work (parsing, computation) via separate processes. "My NVD sync uses async batched HTTP calls — it's I/O-bound."

**Q: FastAPI — why, and key features?**
Async-native (high concurrency for I/O), Pydantic models for validation/serialization (catches bad data at the boundary), dependency injection (clean DB sessions/auth), auto OpenAPI docs. Be ready to compare with Django: "Django for batteries-included CRUD apps, FastAPI for high-performance APIs and async workloads."

**Q: Decorators / context managers — explain with a use case.**
Decorator: wraps a function — "I use them for timing, retry-with-backoff on flaky NVD API calls, and auth checks." Context manager: guaranteed setup/teardown — DB sessions, file handles.

**Possible live-coding (10 min) candidates — practice these:**
1. Parse a CSV/log file, aggregate by key, return top-N (use `collections.Counter`, `defaultdict`)
2. Dedupe records keeping the latest by timestamp (dict keyed by ID)
3. Flatten nested JSON into rows (recursion)
4. Find duplicate transactions within a time window (sort + sliding window)
5. SQL: revenue by month per region from an orders table (GROUP BY, JOIN, maybe a window function — know `ROW_NUMBER() OVER (PARTITION BY ... ORDER BY ...)` for "latest record per group" and `LAG` for month-over-month change)

---

## 4. React Rapid-Fire

**Q: Dashboard must render 10,000 rows — what do you do?**
Don't render them all: virtualization (react-window) renders only visible rows, or server-side pagination/infinite scroll. "I built exactly this in my VMS — infinite scroll over 3,500+ CVEs with server-side pagination, plus inline editing." Memoize row components with `React.memo`.

**Q: useMemo vs useCallback vs React.memo?**
`useMemo` caches a computed value; `useCallback` caches a function reference (so memoized children don't re-render from new function identity); `React.memo` skips re-render when props are shallow-equal. Caveat to add: "I apply these after seeing a real performance problem, not by default."

**Q: Why does a component re-render, and how do you find waste?**
Parent re-render, state change, context change. Use React DevTools Profiler; fix by lifting state down, memoizing, splitting contexts.

**Q: State management approach?**
"Local state first, lift when shared, context for cross-cutting (auth/theme), React Query for server state — it handles caching/refetching and removed most of my global-state needs. Redux only for genuinely complex client state." This 'simplest tool that works' framing matches their rubric.

**Q: Search box hitting the API on every keystroke — fix?**
Debounce (300ms), cancel stale requests (AbortController), or React Query with keepPreviousData.

---

## 5. GCP Rapid-Fire (your gap — memorize this mapping)

| Need | GCP service | Your bridge |
|------|------------|-------------|
| Run containers, scale-to-zero | **Cloud Run** | "My Dockerized FastAPI+React stack deploys to Cloud Run with zero code changes" |
| Small event-driven functions | **Cloud Functions** | File-landed-in-bucket triggers |
| Data warehouse | **BigQuery** | Serverless, columnar, SQL, pay-per-scan |
| Object storage / data lake landing | **GCS** | Like S3 |
| Messaging/streaming | **Pub/Sub** | Like Kafka-lite (managed) |
| Managed Airflow | **Cloud Composer** | Pipeline orchestration |
| Managed Postgres/MySQL | **Cloud SQL** | Your Postgres knowledge transfers |
| Stream/batch processing | **Dataflow** | Managed Apache Beam |
| ML platform + LLM APIs | **Vertex AI** (Gemini, Vector Search) | Hosted alternative to your Ollama/FAISS stack |
| CDC replication | **Datastream** | DB → BigQuery sync |

**Q: Cloud Run vs Cloud Functions vs GKE?**
Cloud Functions: single-purpose, event-driven snippets. Cloud Run: full containers, any language/framework, scales to zero — the default for APIs and jobs. GKE: full Kubernetes when you need fine-grained orchestration control — overkill for MVPs.

**Honest gap answer if pressed:** "My production experience is on-prem Docker — driven by automotive data-residency rules, everything had to stay inside Mercedes-Benz. The architecture is identical: my containers, CI/CD, and service patterns map one-to-one onto Cloud Run; the concepts I'd need to pick up are GCP-specific IAM and billing optimization, which is configuration, not engineering."

---

## 6. GenAI Rapid-Fire (lead with strength)

**Q: Explain RAG and why use it over fine-tuning?**
RAG retrieves relevant chunks at query time and grounds the LLM's answer in them. vs fine-tuning: RAG handles frequently-changing knowledge, gives citations, cheaper, no retraining; fine-tuning is for changing model *behavior/style/format*, not injecting facts. Order of operations: prompt engineering → RAG → fine-tuning, escalate only when the previous fails.

**Q: How do you reduce hallucinations?**
Grounding via RAG + "answer only from context" instruction, mandatory citations, retrieval-confidence threshold with an "I don't know" path, lower temperature for factual tasks, eval set to measure faithfulness.

**Q: How do you evaluate a RAG system?**
Two layers: **retrieval** (does top-k contain the right chunk? — hit rate/recall on a golden set) and **generation** (faithfulness to context, answer relevance — LLM-as-judge or human review on 50–100 golden Q&A pairs). "I check retrieval first; 80% of RAG failures are retrieval failures."

**Q: Chunking strategy?**
500–1,000 tokens with 10–15% overlap as baseline; respect document structure (don't split mid-table/mid-section); store metadata for filtering; tune chunk size against the eval set — small chunks = precise retrieval but lost context, large = noisy context.

**Q: Embeddings? Vector DB choice?**
Embeddings map text to vectors where semantic similarity ≈ cosine similarity. FAISS = library, in-process, great for single-node/on-prem MVPs (what I use); managed (Vertex Vector Search/pgvector) when you need persistence, filtering, scale, multi-service access. pgvector is underrated for MVPs — vectors next to your relational data.

**Q: What about agents?**
LLM in a loop with tools: reason → pick tool → observe → repeat (ReAct pattern). Function calling = model outputs structured tool invocations. Use agents when the task needs dynamic multi-step tool use; use a fixed pipeline when steps are known — cheaper and more reliable. (If your agentic side project has progressed, mention it here.)

**Q: Cost/latency optimization for LLM apps?**
Smaller model + better retrieval/prompt first; cache frequent queries (semantic cache); stream responses for perceived latency; batch embedding jobs; for GCP — Gemini Flash for cheap/fast paths, Pro for hard reasoning.

---

## 7. APIs, Microservices, CI/CD, TDD

**Q: Microservices vs monolith for a new MVP?**
"For an MVP I'd start with a modular monolith — one deployable, clean internal module boundaries — and split services only when scaling or team boundaries demand it. Premature microservices add network failure modes, deployment complexity, and distributed debugging for no MVP benefit." *(This is the 'simplicity' answer the feedback sheet rewards.)*

**Q: Good REST API design?**
Nouns for resources, proper verbs/status codes, pagination on list endpoints (cursor-based for large/changing datasets — "I implemented this for my CVE list"), versioning (/v1), idempotency keys for unsafe retries, consistent error envelope.

**Q: Auth between services / for APIs?**
JWT bearer tokens for stateless auth; OAuth2 flows for user-facing; service accounts + IAM on GCP for service-to-service. "I've implemented OAuth2/SSO integration and role-based access control (SA vs Reader roles) in my VMS."

**Q: Describe your CI/CD pipeline.**
"On push: lint (ruff) → unit tests (pytest) → build Docker image → push to registry (I've worked with JFrog/Harbor) → deploy to staging → smoke tests → promote. On GCP this is Cloud Build → Artifact Registry → Cloud Run."

**Q: TDD — do you practice it?**
Honest framing: "Strict red-green-refactor — selectively. Where I'm rigorous: test-first for parsing/data-transformation logic where edge cases are the product (my SBOM/CycloneDX parsers — malformed input, missing fields, version-range edge cases). For exploratory prototype code, tests follow once the shape stabilizes. I use pytest with fixtures and mock external APIs."

---

## 8. Behavioral — Each Maps to the Feedback Sheet

They will probe the exact failure modes from that sheet. Prepare these STAR stories:

**1. "Tell me about working with ambiguous requirements."** *(JD says this verbatim)*
VMS: "I was asked to 'build vulnerability management' with no spec. I interviewed the security team about their actual workflow, found the real need was tracking CVE status across releases, modeled the domain first (Projects→Branches→Components→Releases), shipped a thin slice, iterated on feedback."

**2. "Tell me about receiving critical feedback."** *(Their last candidate got defensive — they WILL test this)*
Have a real story where you were wrong, changed course, and the result improved. Structure: feedback → initial reaction honest ("my first instinct was to defend it") → what you did ("I asked them to walk me through their concern") → outcome → what you do differently now.

**3. "A time you disagreed with a teammate/architect."**
Show disagreement WITHOUT being argumentative: "I laid out the tradeoff, proposed a quick spike to get data, and committed fully to the outcome even though my option lost / won."

**4. "Tell me about learning something completely new quickly."**
RAG/LLM stack: "No one at my org had deployed local LLMs. I went from zero to a production on-prem RAG platform — evaluated models, learned embedding/retrieval tradeoffs, solved GPU/Docker deployment — in X weeks."

**5. "Your proudest technical achievement?"**
The 16hr→4hr sync optimization — it has a metric, a method, and business impact. Keep it under 2 minutes.

**6. "Why 66degrees / why Innovation team?"**
"Two reasons: I'm at my best in zero-to-one ambiguity — my strongest work (VMS, the RAG platform) started as blank pages. And I want my AI work on a modern cloud stack with client variety, rather than one on-prem environment. The accelerator/MVP model is exactly the pace I enjoy — I prototype constantly even outside work."

---

## 9. In-Interview Behavior Rules (from the feedback sheet)

1. **Never name a technology before naming the entities/requirements.**
2. **Answer in 2–3 sentences, then offer depth:** "...want me to go deeper on the schema?"
3. **When challenged, your first sentence is curious, not defensive:** "Good point — what scale/constraint are you thinking of?" Then either adapt ("you're right, at that volume I'd switch to X") or respectfully hold with reasoning ("I'd still start simple because A, but I'd design the seam so we can swap later").
4. **Propose simple first, label the scaling path.** "MVP version: X. If we hit Y scale: Z."
5. **Think out loud but in headlines**, not paragraphs.
6. **If you don't know something:** "I haven't used X in production, but it's analogous to Y which I have — my understanding is..." Never bluff; this interviewer notices.
7. **Check in:** "Does that answer your question or did I drift?"

---

## 10. Questions to Ask Them (pick 2–3)

- "What does a typical accelerator look like — timeline from idea to client demo? What happened to the last one you shipped?"
- "How does the Innovation team decide what to prototype — client-driven or internally hypothesized?"
- "What's the current split between GenAI prototypes and data platform work?"
- "What does success look like for this role in the first 6 months?"
- "When a prototype succeeds, does the same team productionize it or hand it off?"

---

## 11. Pre-Interview Checklist (priority order)

1. **Practice Scenario A out loud once** — full 20-min walkthrough, including asking clarifying questions to an imaginary interviewer.
2. **Memorize the GCP mapping table** (Section 5) — your biggest gap, 30 minutes of effort.
3. **Drill the data-engineering rapid-fire** (Section 2) — partitioning vs clustering, ETL vs ELT, star schema, idempotency, SCD2 minimum.
4. **Write your defensive-feedback story** (Behavioral #2) — this is the one behavioral they're guaranteed to probe given the sheet.
5. **Rehearse the 90-second intro.**
6. SQL window functions: ROW_NUMBER, LAG — one practice query each.
7. Skim BigQuery's docs landing page for 15 min so the console/terminology feels familiar.
