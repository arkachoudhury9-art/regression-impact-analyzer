# The website

This folder is the website you use in the browser. It shows the changes the [backend](../backend/README.md) has saved, lets you choose which ones to review, and displays the risks written by the [agents](../regression_agents/README.md).

The pages do not read GitHub and they do not call the AI model. Every button that needs data asks the backend, and the backend is what talks to the agents. If the backend is not running, the pages load and then show an error instead of a list or a review.

Open the site at [http://localhost:3000](http://localhost:3000). The word `localhost` matters. The backend refuses requests from other website addresses.

## The pages, as you meet them

**Home** ([http://localhost:3000](http://localhost:3000)) introduces the product and links you onward.

**Repository setup** ([http://localhost:3000/repo-form](http://localhost:3000/repo-form)) is where you connect a GitHub repository, pick a branch, and optionally upload specification documents. A PDF or a Word file uploaded here can be consulted later, during a deep review. The form sends that information to the backend. The backend stores it and, for the documents, passes them to the agents.

**Dashboard** ([http://localhost:3000/dashboard](http://localhost:3000/dashboard)) is the table of detected changes. Each row is a commit. You can search, filter, and sort. The table is sorted by the date the change was detected, newest first, until you pick another column.

The dashboard asks the backend for a fresh list every 2 minutes, which matches how often the backend checks GitHub. The page does not flash a loading state for that quiet refresh. The Refresh button still reloads immediately.

Select one or more rows, then start analysis. The website remembers that selection and opens the review page.

**Review** ([http://localhost:3000/analysis](http://localhost:3000/analysis)) asks the backend to run the agents on the selection. While that happens you see a progress line. When the agents finish, the page shows:

- How many changes were included.
- The overall seriousness.
- The files that changed.
- A plain-language summary.
- The regression risks. Each one has a title, a seriousness, the area it affects, a **Developer** line, and a **Tester** line. Those two words are shown in bold on their own lines.

Sometimes the review pauses before the risks appear. The agents have decided the change deserves a deep look, and the page asks you to choose. **Yes** continues with the deep review. **No** continues with the wider review. The website sends that choice to the backend, the backend tells the agents, and the risks appear when they finish. Stay on the page until then. A deep review can take a minute or more.

## What to install

Install Node.js 20 or newer from [nodejs.org](https://nodejs.org/). That install includes npm.

The backend must already be set up, because this site has nothing to show without it. Follow the [backend guide](../backend/README.md) first if you have not.

From the project folder:

```bash
cd frontend
npm install
```

This downloads the website's packages into a `node_modules` folder. You do this once, and again only if those packages change.

## Start it

If the backend is already running in another terminal:

```bash
cd frontend
npm run dev
```

Leave the terminal open and go to [http://localhost:3000](http://localhost:3000).

If you want one command to start the backend and the website together, and you have already run `uv sync` and created `backend/.env`:

```bash
cd frontend
npm run dev:all
```

That starts the service on port 8000 and this site on port 3000. Ctrl+C stops both.

The site looks for the service at [http://127.0.0.1:8000](http://127.0.0.1:8000). You only need to change that if the service is running somewhere else. In that case, start the site with the address in front of the command:

```bash
NEXT_PUBLIC_API_URL=http://127.0.0.1:8000 npm run dev
```

## When the page looks wrong

- The dashboard says it cannot load changes. The backend is stopped, or it is not on port 8000. Start it and open [http://127.0.0.1:8000/health](http://127.0.0.1:8000/health).
- Analysis spins and then fails. Look at the backend terminal. A missing API key, a wrong service address, or a GitHub download problem is reported there.
- You clicked Yes or No and the review failed. The backend was restarted after the question appeared, so the paused review was lost. Select the changes and start analysis again.
