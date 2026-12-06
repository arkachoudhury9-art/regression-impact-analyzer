from regression_agents.agents.graph import graph
from regression_agents.agents.graph.state import ChangedFileState, RegressionState
from regression_agents.model_provider import activate_config, reset_config
from regression_agents.schemas import AnalysisRequest, AnalysisResult, AnalyzerConfig


class RegressionAnalyzer:
    def __init__(self, config: AnalyzerConfig) -> None:
        self.config: AnalyzerConfig = AnalyzerConfig.model_validate(config)

    async def analyze(self, request: AnalysisRequest) -> AnalysisResult:
        request = AnalysisRequest.model_validate(request)
        changed_files: list[ChangedFileState] = [
            {
                "file_path": item.file_path,
                "file_content": item.file_content,
                "diff_content": item.diff_content,
                "criticality": item.criticality,
            }
            for item in request.changed_files
        ]
        state: RegressionState = {
            "changed_files": changed_files,
            "change_summary": "",
            "regression_risks": [],
            "security_risks": [],
            "analysis_level": "low",
            "repository_path": request.repository_path,
            "repository_id": request.repository_id,
            "latest_commit_sha": request.latest_commit_sha,
        }
        token = activate_config(self.config)
        try:
            result = await graph.ainvoke(state)
            return AnalysisResult.model_validate(
                {
                    "changed_files": request.changed_files,
                    "change_summary": result["change_summary"],
                    "regression_risks": result["regression_risks"],
                    "security_risks": result["security_risks"],
                    "analysis_level": result["analysis_level"],
                }
            )
        finally:
            reset_config(token)
