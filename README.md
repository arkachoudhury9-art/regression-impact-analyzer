# Impact Change Regression

## The problem

A commit tells you what changed. It rarely tells you which existing workflows could break or what the team should retest. Working that out by hand takes time, and missed side effects can reach users.

**Impact Change Regression** helps teams turn code changes into a focused test plan. It tracks changes from GitHub and lets you request an AI-assisted review from a local dashboard. The review explains what changed, which behaviors may be affected, and what developers and testers should check.

## Business benefits

- **Prioritize testing sooner.** The dashboard labels detected changes by type and initial criticality, helping teams decide which ones to review first.
- **Give developers and testers a clear handoff.** Each finding explains what a developer should inspect and what a tester should verify in the product.
- **Match review effort to risk.** Small changes get a quick review. Changes with a wider impact get more investigation. The most involved review requires your approval, giving you control over the extra time and cost.
- **Check against agreed requirements.** A deep review can consult an uploaded specification to compare the code with the intended behavior.

## How it works

- **[Website](frontend/README.md) (`frontend`):** Browse detected changes, select what to review, and read the results.
- **[Backend service](backend/README.md) (`backend`):** Connects to GitHub, stores detected changes and their labels, and prepares a code snapshot when you request a review.
- **[Review agents](regression_agents/README.md) (`regression_agents`):** The backend calls this Python library directly to label changes and produce reviews. The website communicates with the backend, so there is no separate agent service to start.

### What a review contains

A review includes a short summary and any potential regression risks the agents identify. Each finding has a severity (low, medium, or high), a **Developer** note about where or why the issue might occur, and a **Tester** note about the behavior to verify. For example, a changed limit might be applied in one workflow while another still uses the old value.

Finding severity is separate from the initial criticality shown on the dashboard. Treat findings as testing leads; you still need to verify whether a regression exists.

If the agents recommend a deep review, the app pauses for your decision. Choose **Yes** to run the deep review, or **No** to continue with a wider review that still checks the surrounding code.

## Before you start

- **Python 3.14 and [uv](https://docs.astral.sh/uv/)** for the backend and the review agents.
- **[Node.js](https://nodejs.org/) and npm** for the website. Use Node.js 22.12 or later on the 22.x line, or a newer LTS release.
- **An API key and base URL** for an OpenAI-compatible provider that supports the models the agents use. See the [agents guide](regression_agents/README.md) for model settings.
- **Access to the GitHub repository.** Public repositories can be read without a token, subject to GitHub's lower request limits. Private repositories require a GitHub personal access token.

The standard setup runs without Docker or APM.

## First-time setup

Start in the repository root (`impact-change-regression`).

### 1. Add your provider settings

Set `API_KEY` and `BASE_URL` in both `backend/.env` and `regression_agents/.env`. The backend uses its settings for reviews; the agents also read their own settings when storing specifications. See the [backend guide](backend/README.md) for GitHub credentials and other optional settings.

Searchable specifications use `amazon.titan-embed-text-v2:0` by default. If your provider uses a different embedding model, set `EMBEDDING_MODEL` to the same provider-specific name in both files. If you change the model later, re-upload any specifications you want to keep searchable.

Keep both `.env` files private and out of Git.

### 2. Install the backend and agents

```bash
cd backend
uv sync
```

This creates a local Python environment and installs the backend and the review library together.

### 3. Install the website

```bash
cd ../frontend
npm install
```

## Start the app

From the `frontend` folder:

```bash
npm run dev:all
```

Open [http://localhost:3000](http://localhost:3000). Use this exact address for the website so the browser can connect to the backend. Press Ctrl+C in the terminal to stop both processes.

1. Use **Repository setup** to connect a GitHub repository and optionally upload specifications.
2. Open the **Dashboard** to browse detected changes. The table refreshes every two minutes.
3. Select the changes you want to review and start analysis.

The [backend guide](backend/README.md) and [website guide](frontend/README.md) also show how to start each process separately.

### Which repository is checked automatically?

The backend checks the repository and branch in [`backend/config/github.py`](backend/config/github.py) every two minutes. To change what it checks automatically, update both values as needed and restart the backend. Connecting a repository in the website does not change this polling configuration.

## Optional: use the agents from Cursor, Copilot, or Claude

The Microsoft Agent Package Manager (APM) package lives at the repository root: [`apm.yml`](apm.yml) is the manifest, and [`.apm/`](.apm/) contains the shared instructions. The package helps Cursor, GitHub Copilot, and Claude use the same review library as the website.

After [installing APM](https://microsoft.github.io/apm/getting-started/installation/), run this from the repository root:

```bash
apm install --target cursor,copilot,claude
```

The install makes these instructions available in the selected tools, using the format each tool supports:

- **`regression-impact-analysis`** — a skill for reviewing changes, classifying commits, resuming deep reviews, and storing specifications.
- **`regression-impact-reviewer`** — a reviewer that calls the Python library and reports its findings.
- **`analyze-regression-impact`** — a reusable prompt that takes a local code snapshot, commit SHA, repository ID, and changed files.

APM installs the instructions only. To run a review, the coding assistant needs a Python environment with `regression-agents` installed and valid provider settings. Use the environment created by the backend setup, or follow the [standalone library install guide](.apm/skills/regression-impact-analysis/references/install.md).

Other projects can install the instructions from the hosted GitHub repository with `apm install <owner>/<repository>`, provided they have access. To undo a local install, remove only the files generated for this package and keep any pre-existing tool configuration.

## Troubleshooting

- **The dashboard cannot load changes:** Open [the backend health check](http://127.0.0.1:8000/health). If it is unavailable, check that the backend is running on port 8000 and look at the terminal output.
- **A review fails:** Check the backend output, then confirm `API_KEY` and `BASE_URL` in `backend/.env` match your provider. Restart the backend after editing the file.
- **A private repository cannot be read:** Check that your GitHub token has access to the repository. See the [backend guide](backend/README.md) for token settings.
