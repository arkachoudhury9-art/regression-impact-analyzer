from typing import Literal

from pydantic import BaseModel, Field


class AnalysisRequest(BaseModel):
    change_ids: list[int] = Field(min_length=1)


class AnalysisResumeRequest(BaseModel):
    thread_id: str = Field(min_length=1)
    approved: bool


class ApprovalDetails(BaseModel):
    message: str
    change_summary: str
    changed_files: list[str]


class ChangedFileResponse(BaseModel):
    file_path: str
    file_content: str
    diff_content: str
    criticality: str


class RegressionRiskResponse(BaseModel):
    risk: str
    reason: str
    affected_area: str
    severity: str


class AnalysisResponse(BaseModel):
    status: Literal["complete", "awaiting_approval"] = "complete"
    thread_id: str | None = None
    approval: ApprovalDetails | None = None
    change_summary: str = ""
    regression_risks: list[RegressionRiskResponse] = []
    changed_files: list[ChangedFileResponse] = []
