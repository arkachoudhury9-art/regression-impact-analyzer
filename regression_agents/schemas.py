from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, SecretStr

from regression_agents.config import MEDIUM_ANALYSIS_RUNNER, MediumRunner

AnalysisLevel = Literal["low", "medium", "high"]


class ChangedFile(BaseModel):
    file_path: str = Field(min_length=1)
    file_content: str
    diff_content: str
    criticality: AnalysisLevel


class RegressionRisk(BaseModel):
    risk: str = Field(min_length=1)
    reason: str = Field(min_length=1)
    affected_area: str = Field(min_length=1)
    severity: AnalysisLevel


class AnalyzerConfig(BaseModel):
    api_key: SecretStr = Field(min_length=1)
    base_url: str = Field(min_length=1)
    model: str = "openai/gpt-6-luna"
    high_model: str = "openai/gpt-6.2-sol"
    embedding_model: str = "amazon.titan-embed-text-v2:0"
    medium_runner: MediumRunner = MEDIUM_ANALYSIS_RUNNER
    chroma_directory: Path | None = None

    model_config = ConfigDict(arbitrary_types_allowed=True)

    @classmethod
    def from_env(cls) -> "AnalyzerConfig":
        import os

        from regression_agents.settings import env, env_optional

        embedding_model = env_optional("EMBEDDING_MODEL") or (os.getenv("EMBEDDING_MODEL") or "").strip()
        config = cls(
            api_key=SecretStr(env("API_KEY")),
            base_url=env("BASE_URL"),
        )
        if embedding_model:
            config = config.model_copy(update={"embedding_model": embedding_model})
        return config


class AnalysisRequest(BaseModel):
    changed_files: list[ChangedFile] = Field(min_length=1)
    repository_path: str = Field(min_length=1)
    repository_id: int = Field(ge=1)
    latest_commit_sha: str = Field(min_length=1)


class AnalysisResult(BaseModel):
    changed_files: list[ChangedFile]
    change_summary: str
    regression_risks: list[RegressionRisk]
    security_risks: list[str]
    analysis_level: AnalysisLevel


class ApprovalRequest(BaseModel):
    type: Literal["high_analysis_approval"] = "high_analysis_approval"
    message: str
    change_summary: str
    changed_files: list[str]


class AnalysisPendingApproval(BaseModel):
    status: Literal["awaiting_approval"] = "awaiting_approval"
    thread_id: str
    approval_request: ApprovalRequest

