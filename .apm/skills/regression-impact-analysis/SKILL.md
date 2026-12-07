---
name: regression-impact-analysis
description: Use when asked to review a code change for regression risk, classify a commit, resume a paused deep review, or store a specification for the Regression Impact Analyzer.
---

# Regression impact analysis

Use the installed `regression-agents` Python package. Do not reimplement the review graph, the prompts, or the retrieval store.

The package source is `regression_agents/` in the impact-change-regression repository. This APM package does not contain that source. If `import regression_agents` fails, stop and follow the install steps in [install.md](references/install.md).

## Call the review

1. Build an `AnalyzerConfig` with the caller's API key and base URL. Pass `embedding_model` only when the caller set one.
2. Create `RegressionAnalyzer`, call `initialize()`, then `analyze()` with an `AnalysisRequest`.
3. When the result is waiting for approval, ask the person, then call `resume_analysis(thread_id, approved)`.
4. Always call `close()`.

The request needs the changed files, a criticality of `low`, `medium`, or `high` for each file, the absolute path of a project snapshot, a repository id, and the commit SHA. The library does not download GitHub itself.

Read [public-api.md](references/public-api.md) for the types and the approval branch.

## What the library already does

The graph summarizes the change, chooses a depth, and returns one finding per independent change. Light review reads the diff. Wider review searches the snapshot. A serious change pauses for a yes or no before the deep review. Deep review may read one stored specification. Findings are checked for the required fields.

Return the library's summary and findings. Do not replace them with a separate review.
