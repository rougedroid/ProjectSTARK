# Learning Reflection — ProjectSTARK

## 1. What I Built

I built **ProjectSTARK**, a neuro-symbolic legal contract analysis system split into three Python packages: `legal_graph_ingest` (extracts contract clauses into a source-grounded Neo4j graph using local Ollama models and PyMuPDF), `neo_reasoning` (a symbolic reasoning engine running operators like hypothesis testing, forward/backward chaining, counterexample retrieval, and normative analysis), and `stark_app` (a FastAPI + HTML/JS web workspace). For every query, `stark_app` maps the uploaded PDF to its Neo4j document, formulates a symbolic goal triple, executes the `neo_reasoning` operators against the graph, and feeds both the operator outputs and the original PDF to Gemini to produce a cited answer alongside an interactive dependency graph.

## 2. What I Learned

* **Symbolic Reasoning Architecture:** I learned how to represent unstructured legal statements as formal graph objects—triples, patterns, modalities, and rules—so that deterministic logical operators can traverse and evaluate them, and how to write those operators from scratch to execute over that structure.
* **Modular Package Design & Typed Boundaries:** Splitting ingestion, reasoning, and the web layer into separate installable packages (`pyproject.toml`, `src/` layouts, Pydantic models in `contracts.py`, and frozen dataclasses in `neo_reasoning/models.py`) showed me how strict interfaces keep changes in one layer from breaking the rest of the pipeline.
* **Debugging Schema & State Mismatches:** Early on, `legal_graph_ingest` and `neo_reasoning` disagreed on structured `logic_json` fields and review status filters, causing rules to silently drop (`unprojected_rules`). Inspecting live Neo4j node properties with standalone scripts (`reasoning_test.py`, `test_lib.py`) taught me to verify intermediate data directly rather than assuming upstream pipelines emit what downstream code expects.

## 3. Connection to Explorer Track Learning Objectives

* **Applying Python Beyond the Basics:** Used Pydantic validation, frozen dataclasses, type hints, context managers, deterministic SHA-256 IDs (`stable_id`), `asyncio.to_thread` for wrapping blocking Bolt driver calls, and custom package entry points.
* **Designing a Modular Application Structure:** Separated responsibilities cleanly across `legal_graph_ingest`, `neo_reasoning`, and `stark_app` (`adapters/`, `orchestrator.py`, `prompts.py`, `static/`).
* **Integrating External Tools & Services:** Connected Neo4j (`neo4j` Bolt driver), Ollama (`gemma3n:e4b`), Google Gemini API (multimodal PDF + JSON mode), FastAPI/Uvicorn, and PyMuPDF into a single pipeline.
* **Testing & Systematic Debugging:** Built unit tests using `TestClient` and mocked adapters (`stark_app/tests/`), package-level tests, and end-to-end runs on `contract.pdf`. Where I fell short was environment and config hygiene—helper scripts like `graph_ingestor.py` and `test_lib.py` still had hardcoded database names/passwords, `pytest` wasn't kept synced inside `.venv`, and missing API keys or dropped Neo4j connections fail hard instead of degrading gracefully.

## 4. What Was Hardest & What I Would Do Differently

Designing a genuinely expressive symbolic reasoning engine was the hardest part. Even now, I am not fully satisfied with the current representation—storing logical claims largely as text-backed nodes limits what formal deduction can do, and I plan to revisit this project with a richer, first-class logical object representation in the graph. On the engineering side, I would centralize all configuration and `.env` handling across every package and helper script from day one so anyone cloning the repo can run the full stack cleanly without hunting down hardcoded values.

## 5. Use of AI Tools

I used AI coding assistants (Copilot and coding agents) heavily for boilerplate, refactoring, frontend/Markdown plumbing, and wiring `neo_reasoning` into `stark_app`. However, I wrote the core logical operators in `neo_reasoning` and the main reasoning logic myself so I understood how every traversal and rule evaluation worked. To verify any AI-generated integration code, I kept modules small enough to read end-to-end, ran standalone test scripts (`test_lib.py`, `reasoning_test.py`, `graph_ingestor.py`) directly against Neo4j, and inspected raw Cypher outputs and JSON payloads at each stage.

