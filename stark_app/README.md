# ProjectSTARK UI + orchestration bridge

Standalone **FastAPI + vanilla JS** local web app. No Node required. Existing `legal_graph_ingest` and `neo_reasoning` remain separate and unchanged.

## Install (from your ProjectSTARK root)

```bash
python -m pip install -e ./legal_graph_ingest
python -m pip install -e ./neo_reasoning
python -m pip install -e ./stark_app
```

Copy `stark_app/.env.example` to a safe `.env` in your **ProjectSTARK root** and edit credentials. The app deliberately does **not** load `.env` automatically; export environment variables first, e.g. `set -a; source .env; set +a` on Linux/macOS. Never commit `.env`.

```bash
python -m uvicorn stark_app.main:app --host 127.0.0.1 --port 8000
```

Open http://127.0.0.1:8000 . Gemini needs `GEMINI_API_KEY` from Google AI Studio and an available `GEMINI_MODEL`. Ollama requires its local server running and a pulled `OLLAMA_MODEL`. Gemini quotas/model availability depend on account and region.

## Integration

- `adapters/ingest.py`: invokes your **actual** `GraphIngestor.ingest(path, resolve=False, max_clauses=..., revision=...)`.
- `adapters/graph.py`: invokes your **actual** read-only `KnowledgeGraph`.
- `adapters/reasoner.py`: invokes your **actual** structured forward, hypothesis, backward-provenance, and normative operators via `Controller`.
- `adapters/llm.py`: switches Gemini / Ollama through a single `generate` interface.
- `orchestrator.py`: question -> LLM goal -> symbolic operators -> synthesis; mode=`symbolic` restricts synthesis to trace, mode=`hybrid` also supplies PDF excerpts. Same `Answer` schema both modes.
- `contracts.py`: frontend response contract independent of provider.

## Limitations / safeguards

- This is a **local MVP**, not a production multi-user service. Bind to `127.0.0.1` only: no authentication or per-user document isolation is implemented.
- Graph document IDs and local upload IDs are **different**. The app stores a local mapping for documents ingested through its upload workflow, so Gemini can receive the original PDF text for those documents. Documents previously ingested outside this UI have no local PDF mapping; only their Neo4j propositions/source quotes are available until reattached.
- Ingest endpoint defaults to 3 clauses, not the entire document. Upload is not ingestion. Ingest calls Ollama synchronously in a worker thread; it may take minutes and has no live progress streaming yet.
- The UI's symbolic verification label is deliberately conservative; `hybrid` results are `llm_interpreted`, never a verified proof. A result marked `symbolically_verified` means an operator reported a supported/refuted/conflicted result; it is **not** a legal guarantee.
- `include_proposed` remains false in reasoner workspace. Proposed/rejected rules are not deliberately enabled.
- Citations are filtered to actual retrieved proposition IDs, but page/quote fields from LLM are not independently checked; verify them against provenance before relying on them.
- The PDF text and source quotes sent to Gemini leave your machine. Use Ollama for fully local analysis. Do not upload sensitive contracts to a third-party provider without authorization.
- LLM prompt injection from PDF text is mitigated with instruction separation but not eliminated.
- This app does not alter existing database records unless you explicitly press ingest. NeoReasoner queries are read-only.
- Provider request limits are bounded by input truncation, timeouts and output token settings. Large contracts should use retrieval rather than first-N propositions in a production system.

## API

`GET /api/status`, `GET /api/documents`, `POST /api/upload` (multipart PDF), `POST /api/ingest` (`{upload_id,max_clauses,revision}`), `POST /api/chat` (`{question,document_id,provider,mode}`). See `/docs` for interactive OpenAPI.

## Smoke test

1. Start Neo4j and Ollama, then `GET /api/status`.
2. Select a known graph document; ask a question using Ollama first.
3. Expand reasoning steps and confirm operators returned results; note any diagnostics.
4. Set Gemini key, switch provider, repeat the same question.
5. Upload a short test PDF; approve three-clause ingestion, then select its returned graph document ID.
6. Compare `hybrid` and `symbolic` outputs; confirm the former is labeled LLM-interpreted.
