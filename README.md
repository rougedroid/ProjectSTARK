# ProjectSTARK

Neuro-symbolic legal contract analysis workspace combining a **Neo4j proposition graph & symbolic reasoning engine** (`legal_graph_ingest` + `neo_reasoning`) with **Gemini PDF reading** (`stark_app`).

When you ask a question in the web app:
1. `stark_app` resolves the uploaded PDF to its ingested Neo4j `Document` (by `document_map.json`, file SHA-256, or filename).
2. Gemini generates a structured `Pattern(subject, predicate, object)` goal from your question and the Neo4j candidate propositions.
3. The `neo_reasoning` engine runs its operators (`HypothesisTesting`, `CounterexampleRetrieval`, `BackwardChaining`, `ForwardInference`, `RelationComposition`, `PlanFeasibility`, plus structured/normative operators) directly against Neo4j.
4. Both the **live Neo4j reasoning engine output** and the **original PDF** are sent to Gemini to produce the final answer and the incremental operator dependency graph in the UI.

---

> [!WARNING]
> **Do NOT change the Neo4j username (`neo4j`) or database name (`parser-test-3`) unless you update every hardcoded file listed below.**
> Configuration across this repository is currently patchy — database names, usernames, and passwords appear both in `.env` and hardcoded inside standalone scripts and package defaults. Changing `NEO4J_USERNAME` or `NEO4J_DATABASE` in only one place will silently split ingestion and reasoning across different databases or break connections.

---

## Where Passwords, Usernames & Database Names Are Set

Keep these aligned if you ever change credentials:

| File | What is configured there | Current / Default Value |
| :--- | :--- | :--- |
| `.env` (repo root) | Runtime config loaded by `stark_app` from the working directory | `NEO4J_USERNAME=neo4j`, `NEO4J_DATABASE=parser-test-3`, `NEO4J_PASSWORD=...`, `GEMINI_API_KEY=...` |
| `stark_app/.env.example` | App template env file | `NEO4J_USERNAME=neo4j`, `NEO4J_DATABASE=neo4j`, `NEO4J_PASSWORD=YOUR_PASSWORD` |
| `stark_app/src/stark_app/config.py` | Fallback defaults if `.env` omits keys | `NEO4J_USERNAME='neo4j'`, `NEO4J_DATABASE='neo4j'`, `NEO4J_PASSWORD=''` |
| `graph_ingestor.py` | Standalone ingestion script (**hardcoded**) | `neo4j_username="neo4j"`, `neo4j_password="starkindustries"`, `neo4j_database="parser-test-3"` |
| `test_lib.py` | Standalone test ingestion script (**hardcoded**) | `neo4j_username="neo4j"`, `neo4j_password="starkindustries"`, `neo4j_database="parser-test"` |
| `reasoning_test.py` | Standalone reasoner test (uses `KnowledgeGraph.from_env()`, requires env vars exported; **hardcoded** `DOCUMENT_ID`) | `DOCUMENT_ID="doc_0ea2719887319365"` |
| `neo_reasoning/src/neo_reasoning/graph.py` | `KnowledgeGraph.from_env()` fallback defaults | `NEO4J_USERNAME="neo4j"`, `NEO4J_DATABASE="neo4j"` |
| `neo_reasoning/example_existing_db.py` | Example script (**hardcoded** `CONFIG` dict) | `'username': 'neo4j'`, `'password': 'CHANGE_ME'`, `'database': 'neo4j'` |
| `neo_reasoning/example_structured_db.py` | Example structured script (**hardcoded** `CONFIG` dict) | `'username': 'neo4j'`, `'password': 'CHANGE_ME'`, `'database': 'neo4j'` |
| `legal_graph_ingest/src/legal_graph_ingest/config.py` | Ingestion library fallback defaults | `neo4j_username="neo4j"`, `neo4j_database="neo4j"` |
| `legal_graph_ingest/.env.example` & `legal_graph_ingest/examples/*` | Library example configs | `NEO4J_USERNAME=neo4j`, `NEO4J_DATABASE=neo4j`, `neo4j_password="change-me"` |

**Safe rule of thumb:**
- Keep `NEO4J_USERNAME=neo4j` and `NEO4J_DATABASE=parser-test-3` everywhere (make sure the `parser-test-3` database exists in Neo4j).
- Set **your Neo4j password** in `.env` (`NEO4J_PASSWORD`) — and if you run `graph_ingestor.py` or `test_lib.py`, update `neo4j_password` (and `neo4j_database` in `test_lib.py`) there to match.

---

## Sample `.env.example`

Copy `.env.example` at the repository root to `.env` and fill in your secrets:

```dotenv
NEO4J_URI=bolt://127.0.0.1:7687
# Keep NEO4J_USERNAME and NEO4J_DATABASE as-is unless you update every hardcoded script too.
NEO4J_USERNAME=neo4j
NEO4J_PASSWORD=YOUR_NEO4J_PASSWORD
NEO4J_DATABASE=parser-test-3

OLLAMA_BASE_URL=http://127.0.0.1:11434
OLLAMA_MODEL=gemma3n:e4b

GEMINI_API_KEY=YOUR_GEMINI_API_KEY
GEMINI_MODEL=gemini-2.5-flash

STARK_LLM_PROVIDER=gemini
STARK_ANSWER_MODE=hybrid
STARK_DATA_DIR=./stark_data
STARK_MAX_CONTEXT_CHARS=22000
```

---

## Setup & Running Locally

### 1. Prerequisites
- **Python 3.10+**
- **Neo4j** running locally on `bolt://127.0.0.1:7687` with database `parser-test-3` created (Neo4j Desktop or Neo4j Enterprise; Neo4j Community Edition only supports the single default `neo4j` database).
- **Gemini API key** (`GEMINI_API_KEY`).
- **Ollama** (optional, only needed if ingesting new PDFs into Neo4j via `legal_graph_ingest` / `/api/ingest`), with `gemma3n:e4b` pulled (`ollama pull gemma3n:e4b`).

### 2. Create `.env`
From the repository root (`ProjectSTARK/`):

```bash
cp .env.example .env
```

Edit `.env` and set:
- `NEO4J_PASSWORD` to your Neo4j password
- `GEMINI_API_KEY` to your Google Gemini API key
- `GEMINI_MODEL` to a PDF-capable Gemini model available on your key (e.g. `gemini-2.5-flash`)

*(Do not change `NEO4J_USERNAME` or `NEO4J_DATABASE` unless you also update all the hardcoded locations listed above.)*

### 3. Install Packages
From the repository root (`ProjectSTARK/`):

```bash
python -m venv .venv
source .venv/bin/activate

pip install -e ./legal_graph_ingest
pip install -e ./neo_reasoning
pip install -e ./stark_app
```

### 4. (Optional) Ingest a Contract PDF into Neo4j
If your Neo4j database does not yet have propositions for your PDF, make sure Ollama is running and either:
- Run the ingestion script (check `neo4j_password` inside `graph_ingestor.py` first):
  ```bash
  python graph_ingestor.py
  ```
- Or upload a PDF in the web UI and call `POST /api/ingest` with its `upload_id`.

### 5. Start the Web App
**Always launch from the `ProjectSTARK/` root directory** so `stark_app` loads `./.env` and `./stark_data`:

```bash
source .venv/bin/activate
python -m uvicorn stark_app.main:app --host 127.0.0.1 --port 8000
```

Open `http://127.0.0.1:8000` in your browser, upload or select a PDF, and ask a question.

### 6. (Optional) Run Standalone Reasoner Check
`reasoning_test.py` uses `KnowledgeGraph.from_env()`, which reads shell environment variables rather than `.env` directly:

```bash
set -a; source .env; set +a
python reasoning_test.py
```
