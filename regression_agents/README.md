# The agents

The agents are the reviewers in this project. They read a code change and write the regression risks you see on the website.

They are not a separate app. There is no address to open and no start button for this folder alone. The [backend](../backend/README.md) loads them when it starts and calls them when it has work for them. Think of the backend as the office, and the agents as the people in that office who do the reading.

This page explains that relationship in plain terms, then the small amount of setup this folder needs.

## How the website, the backend, and the agents connect

Nothing on the website talks to the agents directly. The path is always:

**You → website → backend → agents → backend → website → you**

Here is that path in the two moments the agents are used.

### When a new commit appears

GitHub has a new commit. The backend notices, downloads what changed, and asks a classifier agent for two labels:

- **What kind of change it is.** Template means structure or generated files. Business logic means the product's rules, data, or calculations. UI means what a person sees, such as layout or wording.
- **How serious it looks.** Low, medium, or high. A wording tweak is usually low. A change that can lose data or stop a core flow is high.

The backend stores those labels with the commit. The dashboard shows them so you can decide what to review. This step does not write the full list of risks yet.

### When you click to analyze

You select one or more changes and ask for a review.

1. The website sends the selection to the backend.
2. The backend downloads a copy of the project as it was at that commit, and packages the before-and-after of each selected file.
3. The backend hands that package to the review agents.
4. The agents decide how deeply to look.
5. They send the relevant code to the chat service you configured, then turn the model's answer into a list of risks.
6. They give the list back to the backend.
7. The backend gives it to the website, and you read it.

If you close the website in the middle of a review, the agents do not keep a session with your browser. The backend is the only thing they talk to.

### How deep the review goes

The agents pick a depth from the change itself.

**A light review** reads the summary and the before-and-after only. This is for a local change, such as a message or a single setting. The agents do not wander through the rest of the project.

**A wider review** also opens the copy of the project and follows the code that the change depends on. This is for a change that may affect more than one place.

**A deep review** is offered only when the change looks serious. The agents stop and the website asks you whether to continue. The question is there because a deep review reads more of the project, may look at one specification document you uploaded, and uses a larger model, so it takes longer and costs more.

- **Yes** tells the backend to let the agents do the deep review.
- **No** tells the backend to let them do the wider review instead.

Your click goes to the website, the website tells the backend, and the backend tells the agents. The agents then finish and the review appears on the page.

### What they hand back

They always try to return a real finding for each independent change. A finding is not a promise that a bug exists. It is the behavior a test should confirm: the new result might be wrong, or the old result might still appear.

Each finding has:

- A short title for the risk.
- A developer sentence and a tester sentence.
- The file or behavior that is affected.
- A seriousness of low, medium, or high.

The agents check the shape of that answer before they return it. If the model replies in a messy way, they recover the findings they can. If the exploration step comes back empty, they ask the model once more, using the change itself, so the page is not left with a blank review.

### Where documents fit

On the repository setup page you can upload a PDF or a Word specification. The backend passes those files to the agents, who store them beside this folder so a deep review can look one of them up. The document is treated as a description of intended behavior. The code copy remains the description of what the project actually does. If the two disagree, the review can say so.

## What you need to set up

The agents need permission to call the AI model. Create a file named `.env` in this folder (`regression_agents/.env`) with these lines:

```bash
API_KEY=your-api-key
BASE_URL=https://your-provider.example/v1
EMBEDDING_MODEL=openai/text-embedding-3-small
```

Replace `your-api-key` with the key from the chat service you use. Replace the address with that service's address. The service needs to accept the same style of chat request as OpenAI. The address is the base the agents call. It usually ends in `/v1`.

`EMBEDDING_MODEL` is the model that turns an uploaded specification into searchable text, so a deep review can look one passage up. Use the embeddings name your provider lists. The example above is the OpenAI name, which OpenRouter accepts. If you leave this line out, the agents use `amazon.titan-embed-text-v2:0`. Put the same three lines in `backend/.env`. The backend reads its own file when it calls the agents. This folder's file is the agents' own copy, used when a specification is stored.

If you change `EMBEDDING_MODEL` after a specification has already been stored, upload that specification again. Text stored with one embeddings model cannot be searched with another.

Day to day, light and wider reviews use one chat model. Deep reviews use a larger chat model. You do not choose those two in the website. They are already set.

## How this folder gets installed

You do not install it with a separate start command. When you set up the backend, this folder is installed with it:

```bash
cd backend
uv sync
```

After that, the backend can import the agents. If you later change the instructions the agents follow, the backend uses those changes because this folder is linked, not copied into a fixed snapshot.

Python 3.14 is the version the backend expects.

## What you can ignore at first

A few options exist for people changing how reviews are run. You can leave them alone:

- The wider review normally searches the project copy on disk. There is an alternate mode that does the same job inside Docker. The normal mode does not need Docker.
- There is a second way to label commits. It is switched off. The label you see on the dashboard comes from the classifier described above.

Saved specification text, and the bookmark the agents use while a deep review is waiting for your Yes or No, are kept in a `chroma_db` folder here. You do not need to open that folder.
