# CLAUDE.md

This file guides Claude Code when working in this repository. User-facing setup docs live in `README.md`, `backend/README.md`, `frontend/README.md` and `regression_agents/README.md`.

## What this is

Impact Change Regression watches a GitHub repo, labels each new commit (category and criticality), and on request runs an LLM review that returns regression risks for developers and testers.

Three parts, one process chain: **frontend (Next.js) → backend (FastAPI) → regression_agents (Python library, imported in-process)**. The agents are not a separate service, and they never call GitHub. Only the backend does.

## Commands

```bash
# Install (from backend/): creates backend/.venv and installs regression_agents as an editable dependency
cd backend && uv sync
cd frontend && npm install

# Run both (from frontend/): uvicorn on :8000 plus next dev on :3000
npm run dev:all

# Run separately
cd backend && uv run uvicorn main:app --reload --port 8000
cd frontend && npm run dev:web        # sets NEXT_PUBLIC_API_URL; plain `npm run dev` falls back to http://127.0.0.1:8000

# Checks
cd frontend && npx tsc --noEmit && npm run build
pyright                                # from repo root; pyrightconfig.json points at backend/.venv, Python 3.14
```

There is no test suite, and no Python linter or formatter is configured. Health check: `GET http://127.0.0.1:8000/health`. OpenAPI docs: `/docs`.

## Layout and key flows

### backend/ (FastAPI, async SQLAlchemy + SQLite `backend/app.db`)
- Imports are top-level (`from config import github`, `from services...`), so run the backend with `backend/` as the working directory. `app.db` and the webhook's debug JSON dumps are also written relative to the working directory.
- `main.py`: the lifespan creates tables, initializes the checkpoint for the repo in `config/github.py`, and starts APScheduler polling every 120s (`services/poll_scheduler.py`). MongoDB (`db/mongodb.py`) is wired in but commented out.
- `config/github.py` sets `REPOSITORY_NAME`/`REPOSITORY_BRANCH`, the **only** repo that is polled automatically. Setting up a repo in the UI does not change it.
- `models/change.py`: `Repository` (with `checkpoint_sha`), `Change` (one row per file per commit, carrying category and criticality), `ChangeSource` (diff, full source, tree JSON), `Document` (uploaded spec bytes), `RepositoryAccess` (Fernet-encrypted PAT).
- `services/repository_monitor_service.py` compares `checkpoint_sha..latest`, then for each commit fetches the diff and contents of added or modified files and calls `ChangeCategoryService`, which classifies the **whole commit once** and writes a `Change` per file.
- `routes/`:
  - `change` (`GET /change/`) returns changes grouped by commit; the commit's criticality is its highest file criticality.
  - `analysis` (`POST /analysis/`, `POST /analysis/resume`) runs reviews.
  - `repository` (`POST /repository/setup`, multipart) sets up a repo; document ingestion runs as a BackgroundTask.
  - `github` (`POST /github/branches`) lists a repo's branches.
  - `webhook` (`POST /webhook/trigger`) handles a GitHub push payload.
- `services/analysis_service.py` downloads a zipball snapshot into `$TMPDIR/repo-snapshot/<owner>/<repo>` (wiped each run), builds an `AnalysisRequest`, and creates, initializes and closes a fresh `RegressionAnalyzer` per call.
- Feature flags are constants in code: `USE_JEV = False` in `services/change_category_service.py` (the TypeSafe/Jev classifier).
- CORS allows only `http://localhost:3000`, with GET and POST.

### regression_agents/ (installable package `regression-agents`)
- `pyproject.toml` maps `package-dir "regression_agents" = "."` and lists packages **explicitly**. When you add a new subpackage, add it to `[tool.setuptools].packages`, or it will not be importable. Optional extras: `rag` (Chroma, pypdf, docx) and `sandbox` (openai-agents with Docker).
- Public API is re-exported from `__init__.py` (`RegressionAnalyzer`, `AnalysisRequest`, `AnalyzerConfig`, `ChangeCategoryAnalyzer`, `DocumentIngestionService`, ...). The APM skill in `.apm/skills/regression-impact-analysis/references/public-api.md` documents it, so keep the two in sync.
- LangGraph flow (`agents/graph/builder.py`):
  1. `analyze_changed_files` (LLM call) sets `change_summary` and `analysis_level`.
  2. The graph routes on `analysis_level`: `low` goes to `low_analysis` (prompt only, no repo access); `medium` goes to `medium_analysis` (a LangChain agent with `read_file` and glob/grep over the snapshot); `high` goes to `human_review_decision`.
  3. `human_review_decision` calls LangGraph `interrupt()`. Resuming with `approved=True` runs `high_analysis` (`high_model`, file tools and one RAG `document_retrieval`); `approved=False` runs `medium_analysis`.
- An interrupt returns `AnalysisPendingApproval{thread_id}`, and the backend maps it to `status: "awaiting_approval"`. State is checkpointed with `AsyncSqliteSaver` at `<chroma_directory>/checkpoint.db` (default `regression_agents/chroma_db/`).
- `medium_runner` (`config.py`, default `"langchain"`) can be `"sandbox"`, which runs the Docker SandboxAgent in `service/sandbox_service.py` with `network_mode="none"`.
- Model defaults are in `schemas.py` `AnalyzerConfig` (`model`, `high_model`, `embedding_model`). Clients come from `model_provider.py` and point at any OpenAI-compatible `BASE_URL`.
- Config travels through a `ContextVar` (`activate_config`/`reset_config`). When none is active, `current_config()` falls back to `AnalyzerConfig.from_env()`, which reads **`regression_agents/.env`** via `dotenv_values`, not `os.environ`. That is why both `.env` files need `API_KEY`, `BASE_URL` and `EMBEDDING_MODEL`. The classifier and document ingestion run without an active config, so they use the agents' `.env`. Analysis gets its config from `backend/.env`.
- Prompts live in `prompts/*.py` and are filled with `str.replace("{placeholder}", ...)`, not `.format()`, so literal JSON braces in prompts are safe. Keep it that way.
- `guardrail/analysis_output.py` (`AnalysisOutput`) parses and repairs model output into `RegressionRisk` lists (`risk`, `reason`, `affected_area`, `severity`). If a run returns no findings, the node retries once with a reminder or calls `complete_findings`. An empty findings list is treated as invalid throughout.
- `RegressionRisk.reason` holds `Developer: ...\nTester: ...`. The frontend's `reasonParts` in `components/AnalysisView.tsx` splits on those labels, so prompt changes must keep that format.
- RAG: Chroma collection `repository_documents` under `chroma_directory`, filtered by `repository_id`. Changing the embedding model means you must re-ingest documents.

### frontend/ (Next.js 16 App Router, React 19, MUI v9, TypeScript strict)
- **Read `frontend/AGENTS.md` first.** This Next.js version has breaking changes; check `node_modules/next/dist/docs/` before writing Next-specific code. `next dev` regenerates that file, so don't remove its block.
- Pages: `app/dashboard`, `app/analysis`, `app/repo-form`, and `app/page.tsx` (landing page with walkthrough and demo video via `app/api/demo-video`).
- All API calls live in `lib/*.ts`, using `API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://127.0.0.1:8000"`. The TS types there mirror `backend/schemas/*.py`, so update both sides together.
- Selected change IDs pass from the dashboard to analysis via `sessionStorage` (`analysis.changeIds`). The dashboard refreshes every 2 minutes to match the poller.

### Other
- `.apm/` and `apm.yml` hold the Microsoft APM package (skill, agent and prompt) that points Cursor, Copilot or Claude at the `regression-agents` library. They are instructions only, with no code.
- `docs/` holds the business document, screenshots and a pptx.
- Committed sample payloads (`backend/*.json`, `backend/front-end_*`) are debug artifacts, not fixtures used by code.

## Conventions and cautions
- Python 3.14 (`backend/.python-version`), managed with `uv`. Add deps with `uv add` in the right project; backend deps go in `backend/pyproject.toml` (its project name is `health-api`).
- Keep the backend as the only GitHub client and the only caller of the agents. The agents take a local snapshot path and never fetch.
- Never commit `.env` files, `*.db` or `chroma_db/` (all gitignored). GitHub PATs entered in the UI are stored encrypted with `GITHUB_TOKEN_ENCRYPTION_KEY` (Fernet).
- Severity values are always `low | medium | high` (`AnalysisLevel`), both for commit criticality and for finding severity. These are separate concepts that share the same enum.
- The user often edits this repo in Cursor at the same time. Re-read a file from disk right before editing it, make the change with the Edit tool (not a scripted rewrite), and treat on-disk changes as deliberate rather than reverting them.
