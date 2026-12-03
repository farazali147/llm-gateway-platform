# Enterprise AI Platform

A production-grade knowledge assistant built on two services: a **Java Spring Boot control plane** and a **Python FastAPI AI service**. Users ask questions grounded in a private enterprise corpus. For simple questions the system returns a RAG answer with citations. For complex, multi-document questions it runs a full research pipeline (Investigator → Analyst) that gathers evidence across multiple search iterations before synthesising a structured response.

---

## Architecture

```
Client (Browser / API)
  │
  ▼
Java Spring Boot  :8080         ← auth, rate-limiting, routing
  ├── POST /api/auth/signup|login
  ├── POST /api/chat             → proxy → Python /internal/chat
  ├── POST /api/agents/research  → proxy → Python Investigator → Analyst
  └── GET  /api/admin/*          (ADMIN role only)
  │
  ▼  (x-internal-service-key header)
Python FastAPI  :8000            ← RAG pipeline, agents, evals
  ├── POST /internal/chat
  ├── POST /internal/agents/investigator
  ├── POST /internal/agents/analyst
  └── GET  /internal/evals
  │
  ├── BM25Index + FAISS  (hybrid retrieval, RRF fusion)
  ├── CrossEncoder reranker
  └── Gemini LLM client

Storage
  ├── Redis     — token bucket state  (ratelimit:{userId})
  ├── Postgres  — users, plans, usage records
  ├── FAISS     — dense vectors
  └── BM25      — lexical index
```

---

## Java API reference

All public endpoints require a JWT `Authorization: Bearer <token>` header except `/api/auth/*`.

### Auth

| Method | Path | Body | Returns |
|--------|------|------|---------|
| `POST` | `/api/auth/signup` | `{"email","password"}` | `{"token","email"}` |
| `POST` | `/api/auth/login`  | `{"email","password"}` | `{"token","email"}` |

### Chat

| Method | Path | Body | Returns |
|--------|------|------|---------|
| `POST` | `/api/chat` | `{"message"}` | `{"messageId","answer","sources":[{title,snippet,docId,score}]}` |

Credit cost: **1** per request.

### Research

| Method | Path | Body | Returns |
|--------|------|------|---------|
| `POST` | `/api/agents/research` | `{"question"}` | `{"answer","citations",[{docId,chunkId,title,sourceType}],"investigatorRunId","keyPoints",[]}` |

Credit cost: **5** per request (configurable).

### Admin  _(role: `ADMIN` only)_

| Method | Path | Description |
|--------|------|-------------|
| `GET` | `/api/admin/usage/summary` | Platform-wide credit totals |
| `GET` | `/api/admin/usage/by-user-endpoint` | Per-user, per-endpoint breakdown |
| `GET` | `/api/admin/usage/users/{email}?limit=50` | Recent usage records for one user |
| `PUT` | `/api/admin/users/{email}/plan` | Upgrade or downgrade a user's plan |

---

## Roles and plans

**Roles** are stored on the `User` entity and enforced by Spring Security.

| Role | Capabilities |
|------|-------------|
| `USER` | `/api/chat`, `/api/agents/research` |
| `ADMIN` | All of the above + `/api/admin/*` |

**Plans** control the token-bucket capacity. `PlanResolver` reads the user's `planName` from Postgres on each rate-limited request and maps it to a bucket capacity.

| Plan | Bucket capacity | Typical use |
|------|----------------|-------------|
| `FREE` | Smallest (default) | Trial / unauthenticated fallback |
| `PRO` | Larger | Paying users |
| `ENTERPRISE` | Largest | High-volume or internal teams |

Capacity values are configured in `application.yml` under `rate-limit.plan-capacities`. An unknown or null plan is treated as `FREE`.

---

## Rate limiting — token bucket

Every rated endpoint has a configured credit cost (`rate-limit.endpoint-costs`). On each request the filter:

1. Resolves the user's plan → bucket capacity.
2. Runs an **atomic Redis Lua script** (`ratelimit:{userId}`).
3. Saves a `UsageRecord` to Postgres regardless of outcome.
4. Returns `429` with `remainingCredits` if the bucket is empty.

```
Request arrives
      │
      ▼
RateLimitFilter
      │  no cost configured for path?
      ├──────────────────────────────► pass through
      │
      │  resolve Plan (Postgres read)
      │  → capacity = planCapacities[plan]
      │
      ▼
Redis Lua (atomic)
  ┌─────────────────────────────────────────────┐
  │ 1. Read tokens + last_refill_ts              │
  │ 2. elapsed = now_ts − last_refill_ts         │
  │ 3. tokens += elapsed × refill_per_second     │
  │ 4. tokens = min(tokens, capacity)            │
  │ 5. if tokens >= cost → tokens -= cost        │
  │                       → allowed = 1          │
  │    else               → allowed = 0          │
  │ 6. Write tokens + now_ts                     │
  └─────────────────────────────────────────────┘
      │
      ▼
Save UsageRecord (Postgres)
      │
      ├── allowed? ──► forward to Python AI service
      └── denied?  ──► 429 { code, message, remainingCredits }
```

---

## RAG pipeline

A four-stage funnel runs on every `/api/chat` request.

```
User question
      │
      ├──► BM25Index.search(query, top_k=30)   ← lexical match
      ├──► DenseRetriever.search(query, top_k=30)  ← FAISS cosine
      │
      ▼
Reciprocal Rank Fusion (k=60)
→ up to 60 unique candidates
→ truncate to top-40
      │
      ▼
CrossEncoder reranker (ms-marco-MiniLM-L-6-v2)
→ top-8 chunks
      │
      ▼
build_rag_prompt(question + evidence[1..8])
      │
      ▼
Gemini (gemini-2.5-flash-lite)
→ RAGResponse { answer, sources[8] }
```

### Best retrieval results (500 benchmark questions, hybrid mode)

| Metric | Score |
|--------|-------|
| Recall@5 | **0.8517** |
| Recall@10 | **0.9145** |
| Recall@20 | **0.9442** |
| MRR | **0.7565** |

### Answer-quality mini-eval (20 questions)

| Metric | Score |
|--------|-------|
| Mean fact coverage | 0.528 |
| Mean citation precision | **0.781** |
| Mean citation recall | 0.719 |
| Abstention on unanswerable questions | 0.75 |

> Fact coverage is a string-match proxy; citation metrics measure whether returned source IDs align with ground-truth.

---

## Research agents

For multi-document, investigative questions the platform runs two agents in sequence.

### Investigator (LangGraph state machine)

Collects evidence in up to **2 iterations**, bounded to **8 MCP tool calls**.

```
START
  │
  ▼
plan_search   ← Gemini: generate ≤3 search queries
  │
  ▼
execute_searches  ← MCP search_chunks tool (BM25 + FAISS)
  │
  ▼
assess_evidence  ← Gemini: sufficient? gaps?
  │
  ├── sufficient or budget exhausted ──► build_report ──► END
  └── gaps remain, iterations left   ──► plan_search  (loop)
```

Outputs `InvestigatorReport` with status, evidence items, findings, iteration counts, and a full trace.

**Status values:** `COMPLETED` · `INSUFFICIENT_EVIDENCE` · `BUDGET_EXHAUSTED` · `FAILED`

### Analyst

Receives the Investigator's report and synthesises a structured answer **grounded only on supplied evidence** — no additional retrieval.

- Validates all evidence IDs before returning citations (hallucinated IDs rejected).
- Each `KeyPoint` is tagged `directly_supported` or `inference`.
- Up to 2 model calls; first failure prompts the model to correct its output.
- 30-second timeout, 24 KB input cap.

Outputs `AnalystResponse` with `answer`, `key_points[]`, `citations[]`, `evidence_gaps[]`.

---

## Business rules

| Rule | Implementation |
|------|---------------|
| All `/api/chat` and `/api/agents/*` requests consume credits | `RateLimitFilter` checks cost before forwarding |
| Credits are consumed even if the AI service fails | `UsageRecord` is saved before `filterChain.doFilter()` |
| Unknown/null plan → `FREE` limits | `PlanResolver.parsePlan()` falls back to `Plan.FREE` |
| Admin endpoints require `ADMIN` role | `@PreAuthorize("hasRole('ADMIN')")` on `AdminController` |
| Internal Python endpoints require a service key header | `x-internal-service-key` validated by FastAPI middleware |
| Investigator evidence is capped at 20 items | `MAX_EVIDENCE = 20` in `graph.py` |
| Analyst rejects evidence IDs not in the Investigator report | `_validate_draft()` raises `AnalystOutputError` on unknown IDs |
| Research questions must be 1–2000 characters | Validated by both Investigator and Analyst |

---

## Local setup

**Prerequisites:** Python 3.12, Java 21, Redis on `localhost:6379`, Gemini API key.

```bash
# Python AI service
cd ai-service-python
cp .env.example .env        # set RAG_GEMINI_API_KEY and RAG_INTERNAL_SERVICE_KEY
python -m uvicorn app.main:app --port 8000 --reload

# Java control plane
cd backend-java
# edit application.yml: set ai-service.internal-key to match .env
.\mvnw.cmd spring-boot:run
```

First start downloads ~180 MB of model weights (embedding model + cross-encoder).

---

## Tests

```bash
# Python — 60 passed
cd ai-service-python && python -m pytest -q

# Java — 43 passed
cd backend-java && .\mvnw.cmd test
```

---

## Known limitations

1. **No tenant isolation in retrieval** — all users query the same shared FAISS/BM25 index.
2. **No credit refund on AI-service failure** — credits are deducted before the downstream call.
3. **No LLM token/cost accounting** — Gemini token usage fields are discarded.
4. **No persistent agent-run storage** — research run results are in-memory only.
5. **LLM citation markers are unverified** — `[1]`/`[2]` in the answer are written by the model, not checked against the source list.
