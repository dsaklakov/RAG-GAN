# Awareness RAG

**Awareness RAG** is a source-bound personal knowledge workspace where raw AI output cannot render unless it compiles into an awareness-bound artifact.

This MVP replaces a generic chatbot/RAG loop with a pinned artifact pipeline:

- **Ordinary RAG:** retrieval → context → LLM answer
- **Awareness RAG:** request → rt → gated retrieval → evidence atoms → verified claims → confidence ledger → pinned artifact

Core invariant: **Raw model output is non-renderable. Only `PinnedOutputArtifact` objects can be displayed as final output.** Candidate model output is stored in the audit trail as candidate material and must pass source, scope, relevance, and confidence-ledger checks before any claim can enter the artifact body.

## Product flow

```text
User Request
-> Source Gate
-> Relevance Criterion Engine
-> Awareness State rt
-> Evidence Atom Extraction
-> Candidate Claims (non-renderable)
-> Claim Verifier
-> Confidence and Risk Ledger
-> Artifact Compiler
-> Pinned Output Artifact
```

## MVP stack

- Backend: FastAPI + Pydantic + SQLite
- Retrieval: local deterministic hybrid lexical/hash-embedding search (no hosted vector dependency required for local MVP)
- LLM provider interface: `generate_json(prompt, schema)` and `embed(text)` with a deterministic local provider by default
- Frontend: Next.js + TypeScript + Tailwind
- Environment variables supported:
  - `OPENAI_API_KEY`
  - `ANTHROPIC_API_KEY`
  - `LLM_PROVIDER` (`deterministic` by default)
  - `DATABASE_URL` (`sqlite:///./backend/data/awareness.db` by default)
  - `VECTOR_STORE_PATH` (reserved for plugging in Chroma/FAISS/LanceDB later)

## Repository layout

```text
/backend/app/models/schemas.py              # Core entities and enums
/backend/app/services/ingestion.py          # Upload extraction, chunking, SourceAtoms
/backend/app/services/rt_builder.py         # AwarenessState rt builder
/backend/app/services/source_gate.py        # Allowed source/access filtering
/backend/app/services/retrieval.py          # Local hybrid retrieval
/backend/app/services/candidate_generator.py# Non-renderable CandidateClaims
/backend/app/services/claim_verifier.py     # Source/scope verification
/backend/app/services/confidence_ledger.py  # Source integrity ledger
/backend/app/services/artifact_compiler.py  # Only compiler can create final body
/backend/app/routes                         # FastAPI endpoints
/backend/tests/test_invariants.py           # Core invariant tests
/frontend/app                               # Next.js pages
/frontend/components                        # Awareness/debug panels
```

## Run locally


### One-command demo deployment

If you just want to try the MVP without the separate Next.js dev server, run the self-contained local demo UI from the repository root.

**Windows CMD:**

```bat
cd path\to\RAG-GAN
scripts\deploy_local.bat
```

**Windows PowerShell:**

```powershell
cd path\to\RAG-GAN
.\scripts\deploy_local.ps1
```

**macOS/Linux/Git Bash/WSL:**

```bash
cd path/to/RAG-GAN
./scripts/deploy_local.sh
```

Then open <http://localhost:8000>. The page lets you upload evidence, ask a question, inspect `rt`, view retrieved `SourceAtom`s, see verified/rejected claims, inspect the confidence ledger, and render only the compiled artifact.

> Note: Windows `cmd.exe` cannot run `.sh` files. If you see `'.' is not recognized as an internal or external command`, use `scripts\deploy_local.bat` from CMD or run the `.sh` script from Git Bash/WSL.

### 1. Backend

```bash
python -m pip install -r requirements.txt
python -m backend.seed_examples
python -m uvicorn backend.app.main:app --reload --port 8000
```

API endpoints:

- `POST /api/documents/upload`
- `GET /api/documents`
- `POST /api/ask`
- `GET /api/artifacts/{id}`
- `GET /api/audit/{request_id}`
- `GET /api/health`

Example ask request:

```bash
curl -X POST http://localhost:8000/api/ask \
  -H 'Content-Type: application/json' \
  -d '{"query":"What do my documents say about the POA in Bergen case 13014?","mode":"legal","selected_document_ids":[]}'
```

### 2. Frontend

```bash
cd frontend
npm install
NEXT_PUBLIC_API_BASE=http://localhost:8000 npm run dev
```

Open <http://localhost:3000>.

## Implemented modes

1. **Personal Memory QA** — source gate restricts answers to uploaded/user-owned documents and compiles `PinnedAnswer` only from verified claims.
2. **Legal Document QA** — restricts retrieval to legal source classes and refuses invented legal/procedural claims.
3. **Research Synthesis** — uses uploaded papers/notes/web sources and compiles `PinnedResearchSummary` from supported atoms.
4. **Current Fact Stub** — answers time queries only via deterministic `clock_api` `TimeSourcePin`; the model cannot answer from memory.

## UI panels

The Ask workspace shows:

- User question, mode selector, upload navigation
- Awareness State `rt`
- Compiled Artifact (or structured `NoArtifact`)
- Retrieved Source Atoms
- Verified Claims
- Rejected Claims with reasons
- Confidence Ledger
- Audit Trace

## Testing

Run invariant tests:

```bash
pytest backend/tests
```

The tests prove that:

1. Raw LLM output is never returned as final answer.
2. If no `SourceAtom` is retrieved, artifact type is `NoArtifact`.
3. A `CandidateClaim` without a source atom cannot become a `VerifiedClaimAtom`.
4. Claims from source classes outside `rt.allowed_source_classes` are rejected.
5. `render_allowed=false` yields structured `NoArtifact` output.
6. Current-time queries use `TimeSourcePin`/`clock_api` and cannot be answered from memory.
7. Legal draft artifacts cannot include unsupported claims.
8. Rejected claims appear in debug/audit material with reasons.
9. Artifact hash changes when body changes.
10. `rt_hash` is attached to every `VerifiedClaimAtom` and `PinnedOutputArtifact`.

## Important implementation rule

Do not connect a provider's final answer directly to the UI. Provider output belongs only in `CandidateClaim`/audit material. The final body is always compiled by `artifact_compiler.py` from verified source-bound claim atoms and the confidence ledger.
