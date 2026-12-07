# The backend

The backend is the service behind the website. It runs on your computer, remembers the code changes, talks to GitHub, and asks the [agents](../regression_agents/README.md) to write reviews.

You rarely look at it directly. You use the website, and the website calls this service. It listens at [http://127.0.0.1:8000](http://127.0.0.1:8000).

## Where it sits between the website and the agents

The website never calls the agents itself, and the agents never call GitHub. This service is the middle.

**Keeping the list of changes.** Every 2 minutes it asks GitHub whether the watched repository has a new commit. When it finds one, it downloads the files that changed and asks the agents for a short label: the kind of change, and whether it looks low, medium, or high seriousness. It saves the commit, the label, and the before-and-after text in a small database file on your computer (`app.db` in this folder). The website's dashboard reads that list.

**Writing a review.** When you select changes and start analysis, the website asks this service to review them. The service downloads a full copy of the project at that commit, bundles the selected changes, and hands the bundle to the agents. The agents write the risks and give them back. The service sends that write-up to the website.

**Asking you about a deep review.** If the agents decide the change is serious enough for a deep look, they pause. This service tells the website to show the Yes / No question. Your answer comes back here, and this service tells the agents which review to finish. Yes is the deep review. No is the wider review that still looks through the project, without the extra specification lookup.

That pause only works while this service is still running. Restarting it in the middle of the question drops the paused review, and you would start the analysis again from the website.

## What to install

- [uv](https://docs.astral.sh/uv/), the installer used for this Python project
- Python 3.14
- An API key for a chat service that accepts the same style of request as OpenAI
- A GitHub personal access token if the repository is private

From the project folder, download the service and the agents together:

```bash
cd backend
uv sync
```

Wait until it finishes. It creates a `.venv` folder here. That folder is the private set of Python packages for this project. You do not activate it by hand. The run command below uses it for you.

## The settings file

Create a file named `.env` in this `backend` folder. It is a list of names and values. The service reads it when it starts.

Copy this and fill in the real values:

```bash
API_KEY=your-api-key
BASE_URL=https://your-provider.example/v1
EMBEDDING_MODEL=openai/text-embedding-3-small

GITHUB_TOKEN=
GITHUB_TOKEN_ENCRYPTION_KEY=

TYPESAFE_API_KEY=
MONGODB_URL=mongodb://localhost:27017
MONGO_DB_NAME=impact_change
```

What each one means:

- **API_KEY** is the key from your chat service. Reviews and the labels on new commits are written with it. Use the same key in `regression_agents/.env`.
- **BASE_URL** is that service's address. Use the address your provider gives you for chat requests. It usually ends in `/v1`. Put the same address in `regression_agents/.env`.
- **EMBEDDING_MODEL** is the model that turns an uploaded specification into searchable text. Use the embeddings name your provider lists. `openai/text-embedding-3-small` is the OpenAI name, which OpenRouter accepts. If you leave this line out, the agents use `amazon.titan-embed-text-v2:0`. Put the same line in `regression_agents/.env`. If you change it after a specification has already been stored, upload that specification again.
- **GITHUB_TOKEN** is optional for a public repository. Add it if GitHub starts refusing requests, or if the repository is private. Create a personal access token in GitHub's settings and paste it here.
- **GITHUB_TOKEN_ENCRYPTION_KEY** is only needed when someone types a GitHub token into the repository setup page. The service stores that token scrambled, and this value is the key used to scramble it. After `uv sync` has finished, you can create one with:

```bash
cd backend
uv run python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```

Paste the printed line into `.env` as the value. It looks like a long random string.

- **TYPESAFE_API_KEY** is optional. Leave it blank. The labels on new commits are written with **API_KEY**. This key is only read if JEV classification is switched on in the service.
- **MONGODB_URL** and **MONGO_DB_NAME** are optional. The current review path does not use MongoDB, and the service starts without them. Add both only if you turn the MongoDB connection back on.

Also create `regression_agents/.env` with `API_KEY`, `BASE_URL`, and `EMBEDDING_MODEL`, as described in the [agents guide](../regression_agents/README.md).

## Start it

```bash
cd backend
uv run uvicorn main:app --reload --port 8000
```

Leave this terminal open. The service is running while the terminal is busy. Press Ctrl+C to stop it.

To check that it started, open [http://127.0.0.1:8000/health](http://127.0.0.1:8000/health). You should see a short message that includes `"ok": true`.

The `--reload` part restarts the service when you save a file in this `backend` folder. That is useful while developing. It is not required just to use the website.

If you would rather start the website and this service with one command, use `npm run dev:all` from the `frontend` folder, after this folder has been set up with `uv sync` and `.env`.

## The repository it watches

The automatic GitHub check follows one repository and one branch. Open `config/github.py` in this folder and set the repository name (like `owner/project-name`) and the branch (often `main`). Save the file and start the service again.

Every 2 minutes the service asks GitHub for the latest commit on that branch. The dashboard on the website reloads its table on the same schedule, so a new commit can show up without you clicking Refresh. You can still click Refresh if you do not want to wait.

Checking every 2 minutes is deliberate. GitHub allows a limited number of checks per hour when no token is set. This pace stays comfortably inside that limit.

## What you will see it do

While a review runs, this terminal prints lines about downloading the project and contacting your chat service. A light review is usually a short pause. A wider or deep review takes longer because the agents open more files.

The website is only allowed to call this service from [http://localhost:3000](http://localhost:3000). If you open the site from another address, the browser will block the requests.

A page that lists the service's operations in a technical form is at [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs). You do not need it to use the product. It is there if you want to see the requests the website makes.
