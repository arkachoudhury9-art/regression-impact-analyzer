from typing import TypedDict

from regression_agents.schemas import AnalysisLevel


class ChangedFileState(TypedDict):
    file_path: str
    file_content: str
    diff_content: str
    criticality: AnalysisLevel

class RegressionRiskState(TypedDict):
    risk: str
    reason: str
    affected_area: str
    severity: AnalysisLevel

class RegressionState(TypedDict):
    changed_files: list[ChangedFileState]
    change_summary: str
    regression_risks: list[RegressionRiskState]
    security_risks: list[str]
    analysis_level: AnalysisLevel
    repository_path: str
    repository_id: int
    latest_commit_sha: str
    human_analysis_decision: bool | None
