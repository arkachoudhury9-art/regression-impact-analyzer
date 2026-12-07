# Impact Change Regression

This tool helps a team see what a code change might break before that change reaches users.

Someone pushes new code to GitHub. This project notices the change, keeps a record of it, and can write a short review: what changed, what might now behave the wrong way, and what a developer and a tester should check. You read that review in a website on your own computer.

You do not need to know how the code is organized to use it. You do need to start two programs: the website, and the service that does the work behind it.

## The three parts, in everyday terms

The project is split into three folders. They work together as one product.

**The website** (`frontend`) is what you see. It has a home page, a form for connecting a GitHub repository, a table of recent changes, and a page that shows the review. It does not read the code itself. It asks the service for the list of changes, and later asks the service for the review.

**The service** (`backend`) is the office behind the website. It talks to GitHub, saves each change, and keeps those records on your computer. When you ask for a review, the service gathers the change and a copy of the project, then hands that packet to the agents.

**The agents** (`regression_agents`) are the reviewers. They are not a third website and you do not open them in a browser. They sit inside the service. The service calls them, they read the change with the help of an AI model, and they hand a written review back. The service then gives that review to the website, which shows it to you.

A simple way to picture the handoff:

1. You select changes on the website and ask for a review.
2. The website sends that request to the service.
3. The service collects the before-and-after of the code and passes it to the agents.
4. The agents write the risks.
5. The service returns that write-up, and the website displays it.

The same agents are also used earlier, when a change first arrives. At that moment they only give the change a label, so the table can show what kind of change it is and how serious it looks. The full review waits until you ask for it.

More detail on that handoff is in the [agents guide](regression_agents/README.md).

## The agent package

`regression_agent-artifact` is optional. The website and the service do not read it, and you do not need it to run the app.

It is a Microsoft Agent Package Manager package. Its job is to give Cursor, GitHub Copilot, and Claude the same instructions for calling the agents that already live in `regression_agents`. It does not contain a second copy of those agents, and installing it does not start a review.

Install the APM command from the [APM site](https://microsoft.github.io/apm/getting-started/installation/). Open a terminal in the `regression_agent-artifact` folder, then run:

```bash
apm install --target cursor,copilot,claude
```

Run it in that folder. From the project root, APM does not see this package.

The command copies three things into each tool you named:

- A skill that loads when someone asks for a regression review, a commit label, or a stored specification.
- A reviewer named `regression-impact-reviewer`. It reports the findings the agents return.
- A task named `analyze-regression-impact`. It asks for the snapshot path, the commit, the repository id, and the changed files.

Those copies are instructions. A review still needs the agents installed by the setup below, and it still needs the API key. The copied files, the lockfile, and the generated `.gitignore` can be deleted afterward. The source stays in `apm.yml` and `.apm/`.

The [APM package guide](regression_agent-artifact/README.md) has the full install steps, the settings, and how another project in this repository can depend on the folder.

## What a review contains

After analysis finishes, the page shows:

- A short summary of the change.
- One or more regression risks. A risk is something a test should confirm. It might be a wrong message, a value that stayed at the old setting, or a step in a workflow that no longer matches.
- For each risk, a developer line and a tester line. The developer line says how the code can still produce the old or wrong result. The tester line says what you should see on screen or in the product to confirm the new behavior.
- A seriousness of low, medium, or high for each risk. That is separate from the label the change received when it was first saved.

If the change looks serious, the page pauses and asks you a question: spend the extra time on a deep review, or use the lighter review. Yes means deep. No means lighter. The website sends your answer to the service, and the service tells the agents to continue.

## What to install first

Install these on your computer before the first run:

- **Python 3.14.** The service is written in Python. The version for this project is 3.14.
- **uv.** This is the tool that downloads the Python pieces. Install it from [the uv site](https://docs.astral.sh/uv/).
- **Node.js 20 or newer**, which includes npm. The website needs this. Install it from [the Node.js site](https://nodejs.org/).
- **An API key for a chat service.** The agents send the change to an AI model and read the written answer. Any service that accepts the same style of request as OpenAI will work. You choose the service. You will put its key and its address in the settings files. Without a key, reviews cannot be written. Keep the key private.
- **Access to the GitHub repository you want to watch.** A public repository can be read with no extra key, but GitHub allows fewer checks per hour that way. A private repository needs a GitHub personal access token.

You do not need Docker for a normal run.

## First-time setup

Open a terminal in this project folder. The folder name is `impact-change-regression`.

**Step 1. Give the service its settings.**

Create a file named `.env` inside the `backend` folder. The [backend guide](backend/README.md) lists every line that file needs and what each line is for. The important ones for reviews are the key and the address of the chat service you chose.

Create a second file named `.env` inside the `regression_agents` folder. Put the same key, the same address, and the same embeddings model there. The [agents guide](regression_agents/README.md) shows those lines. The embeddings model turns an uploaded specification into searchable text. If you leave it out, the agents use `amazon.titan-embed-text-v2:0`.

These files stay on your computer. Do not commit them or paste the keys into chat.

**Step 2. Download the service and the agents.**

```bash
cd backend
uv sync
```

This creates a private Python environment in `backend` and installs both the service and the agents. You only do this again when the project's dependencies change.

**Step 3. Download the website.**

```bash
cd ../frontend
npm install
```

You only do this again when the website's dependencies change.

## Start the app

From the `frontend` folder:

```bash
npm run dev:all
```

That one command starts both the service and the website. Leave the terminal open while you use the app. Press Ctrl+C in that terminal when you want to stop both.

Then open [http://localhost:3000](http://localhost:3000) in your browser. Use `localhost` in the address. The service only accepts the website from that address.

What you can do next:

- Read the home page.
- Open **Repository setup** if you are connecting a repository and want to attach specification documents, such as a PDF or a Word file. Those documents can be consulted during a deep review.
- Open the **dashboard** to see changes. The table refreshes itself every 2 minutes. New commits are also checked on GitHub every 2 minutes.
- Select one or more rows and start analysis. When it finishes, the review page lists the summary and the risks.

The service and the website can also be started in two terminals. Those commands are in the [backend guide](backend/README.md) and the [frontend guide](frontend/README.md).

## Which GitHub repository is watched

The automatic check looks at one repository and one branch. Those two names are written in `backend/config/github.py`. To watch a different project, change the repository name and the branch in that file, save it, and start the service again.

## If something does not start

- The website opens but the dashboard stays empty or shows an error: the service is not running, or it is not on port 8000. Start it with the command in the backend guide and open [http://127.0.0.1:8000/health](http://127.0.0.1:8000/health). You should see a short success message.
- Analysis fails immediately: the API key is missing from `backend/.env`, the address of the chat service is wrong, or the key is not valid for that service.
- A private repository cannot be read: add a GitHub token, as described in the backend guide.
