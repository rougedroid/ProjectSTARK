# STARK PDF-first app (v0.2)

Install from this directory (from your existing ProjectSTARK virtual environment):

```bash
pip install -e .
# Also install your existing neo_reasoning and legal_graph_ingest packages if you want optional graph diagnostics/ingestion.
cp .env.example .env
# Fill in GEMINI_API_KEY and a model returned by the Google models API.
python -m uvicorn stark_app.main:app --host 127.0.0.1 --port 8000
```

Open http://127.0.0.1:8000, upload a PDF, choose **PDF only (fast)** and ask questions. Ingestion and Neo4j are NOT required for PDF chat. In **PDF + symbolic diagnostics** mode, the graph/reasoner are invoked separately and failures cannot override the Gemini answer.

The primary Gemini request includes the original PDF as `inline_data` with MIME type `application/pdf`, plus question and last 16 messages. PDFs are resent each turn, which consumes API tokens. Google API inline request size limits apply; the UI currently accepts files up to 30MB, but some PDFs will exceed Gemini inline limits and need the Files API (not implemented). For Ollama, the app sends extracted text capped by `STARK_MAX_CONTEXT_CHARS`, not native PDF.

`GET /api/documents` lists local uploads, `POST /api/upload` returns `upload_id`, `POST /api/chat` accepts `document_id`, `question`, `provider`, `mode`, `history`. `mode=symbolic` is the legacy value for PDF-only answers; `mode=hybrid` adds optional symbolic diagnostics. PDF chat does not require graph ingestion.

This build is not live-tested against Gemini or your Neo4j instance. Do not put secrets in browser code or commit `.env`.
