# Public API

Import from `regression_agents`:

- `AnalyzerConfig`, `AnalysisRequest`, `AnalysisResult`, `ChangedFile`, `RegressionRisk`
- `RegressionAnalyzer`
- `ChangeCategoryAnalyzer`
- `DocumentIngestionService`, `DocumentRetrievalService`

`RegressionAnalyzer.analyze` returns `AnalysisResult` or `AnalysisPendingApproval`. A pending result contains `thread_id` and `approval_request`. `resume_analysis(thread_id, approved)` continues that same review. `True` runs the deep review. `False` runs the wider review.

`ChangeCategoryAnalyzer.classify(file_content=..., change=...)` returns `category` and `criticality`.

`DocumentIngestionService` stores a PDF or Word specification for one repository id. `DocumentRetrievalService` searches that store during a deep review.

Settings read by `AnalyzerConfig.from_env()` come from `regression_agents/.env`:

- `API_KEY` and `BASE_URL` are required there.
- `EMBEDDING_MODEL` is optional. When it is absent, the model is `amazon.titan-embed-text-v2:0`.

The chat models are `openai/gpt-6-luna` for ordinary reviews and `openai/gpt-6.2-sol` for the deep review, unless the caller passes `model` and `high_model` on `AnalyzerConfig`.
