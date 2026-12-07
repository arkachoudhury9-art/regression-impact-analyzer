# Regression Impact Analyzer APM package

This directory is a Microsoft Agent Package Manager package for the Regression Impact Analyzer. It gives a coding agent the instructions, the reviewer persona, and the named task for running a review.

It does not contain the reviewer. The reviewer is the existing `regression-agents` Python package in [`../regression_agents`](../regression_agents). `apm install` copies the instructions into an agent tool. It does not install that Python package, and it does not start a review.

## What the library does

`RegressionAnalyzer` runs one LangGraph review:

1. Summarize the change and choose a depth.
2. Light review reads the diff.
3. Wider review searches the project snapshot. The default runner reads files on disk. The sandbox runner uses Docker and is off unless `medium_runner` is set to `sandbox`.
4. A serious change pauses. Yes continues with the deep review. No uses the wider review.
5. The deep review can look up one stored specification and uses the larger chat model.
6. The answer is checked for the required risk fields before it is returned.

The same package can label a commit through `ChangeCategoryAnalyzer` and store a PDF or Word specification through `DocumentIngestionService`.

## What this package contains

| Path | Role |
| --- | --- |
| `apm.yml` | Package manifest. `name` and `version` are required. `targets` is left unset so a consumer can choose the agent tool. |
| `.apm/skills/regression-impact-analysis/` | Loaded when a request is about regression review, commit labels, a paused review, or a stored specification. |
| `.apm/agents/regression-impact-reviewer.agent.md` | Reviewer persona. The person calls it when they want this reviewer. |
| `.apm/prompts/analyze-regression-impact.prompt.md` | Named task with the snapshot path, commit, repository id, and changed files. |

There is no `scripts.start` command. The Python package has no command-line entry point. A review is a Python call, after the package is installed separately.

## Install the agent instructions

Install the [APM CLI](https://microsoft.github.io/apm/getting-started/installation/), then run this from this directory:

```bash
apm install --target cursor --root .
```

`--target` chooses the agent tool for this run. `cursor`, `copilot`, and `claude` are supported values. `--root .` keeps the generated files inside this directory. APM writes a lockfile and the files that tool reads. Those generated files are not the source of the package. The source is `apm.yml` and `.apm/`.

This repository has no `apm.yml` at its root, and one must not be added here. `apm install owner/repository` reads the root manifest, so that command will not select this subdirectory. Another project in this same repository can depend on the directory:

```yaml
dependencies:
  apm:
    - path: ./regression_agent-artifact
```

## Install the Python package

From the repository root:

```bash
uv venv
uv pip install -e "regression_agents[rag]"
```

The `rag` extra is required. Importing `regression_agents` loads the specification store. Add the `sandbox` extra only for the Docker medium runner:

```bash
uv pip install -e "regression_agents[rag,sandbox]"
```

Python 3.10 or newer is required. This repository's service uses Python 3.14.

This artifact does not publish the wheel. To use the library from another machine, build it from `regression_agents/` and publish the wheel to an internal Python index, then install `regression-agents[rag]` from that index. Do not copy the source into this directory.

## Run a review

```python
import asyncio
from pydantic import SecretStr
from regression_agents import AnalysisRequest, AnalyzerConfig, ChangedFile, RegressionAnalyzer

async def main() -> None:
    analyzer = RegressionAnalyzer(
        AnalyzerConfig(
            api_key=SecretStr("your-api-key"),
            base_url="https://your-provider.example/v1",
        )
    )
    await analyzer.initialize()
    try:
        result = await analyzer.analyze(
            AnalysisRequest(
                changed_files=[
                    ChangedFile(
                        file_path="src/example.py",
                        file_content="current file text",
                        diff_content="unified diff",
                        criticality="low",
                    )
                ],
                repository_path="/absolute/path/to/snapshot",
                repository_id=1,
                latest_commit_sha="commit-sha",
            )
        )
        print(result)
    finally:
        await analyzer.close()

asyncio.run(main())
```

`repository_path` must be a directory that already contains the project at that commit. The library does not clone it.

If `result` is waiting for approval, ask the person, then call `resume_analysis(result.thread_id, approved)`. `True` runs the deep review. `False` runs the wider review. Call `close()` after that too.

`AnalyzerConfig.from_env()` reads `regression_agents/.env` instead of taking the key and address in code.

## Settings

Do not commit an env file or a key.

| Name | Required | Purpose |
| --- | --- | --- |
| `API_KEY` | Yes, for `from_env()` | Key for the OpenAI-compatible chat and embeddings service. |
| `BASE_URL` | Yes, for `from_env()` | That service's address. It usually ends in `/v1`. |
| `EMBEDDING_MODEL` | No | Embeddings model name. The default is `amazon.titan-embed-text-v2:0`. |

Ordinary reviews use `openai/gpt-6-luna`. The deep review uses `openai/gpt-6.2-sol`. Pass `model` and `high_model` on `AnalyzerConfig` to change them. They are not separate env vars.

## Services the library needs

- An OpenAI-compatible chat endpoint, and an embeddings endpoint at the same base URL when a deep review searches a specification.
- A local SQLite file, `chroma_db/checkpoint.db`, for a review that pauses.
- A local Chroma directory, `chroma_db`, for uploaded specifications. A change of embeddings model means those specifications must be stored again.
- Docker, only when `medium_runner` is `sandbox`.

GitHub, the website, and the service process are not part of this package. The caller supplies the snapshot and the diffs.

## Limits

- Installing this APM package does not make the reviewer executable.
- The Python implementation is not copied here, and it is not published by this directory.
- A specification stored with one embeddings model cannot be searched with another.
- Security findings are a separate concern. This review returns regression risks.
