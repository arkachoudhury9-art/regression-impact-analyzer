from contextlib import AbstractAsyncContextManager
from uuid import uuid4

from langchain_core.runnables import RunnableConfig
from langgraph.checkpoint.sqlite.aio import AsyncSqliteSaver
from langgraph.graph.state import CompiledStateGraph
from langgraph.types import Command

from regression_agents.agents.graph.builder import build_graph
from regression_agents.agents.graph.state import ChangedFileState, RegressionState
from regression_agents.model_provider import activate_config, chroma_directory, reset_config
from regression_agents.schemas import (
    AnalysisPendingApproval,
    AnalysisRequest,
    AnalysisResult,
    AnalyzerConfig,
    ApprovalRequest,
)


class RegressionAnalyzer:
    def __init__(self, config: AnalyzerConfig) -> None:
        self.config: AnalyzerConfig = AnalyzerConfig.model_validate(config)
        self.checkpoint_path = chroma_directory(self.config) / "checkpoint.db"
        self.graph: (
            CompiledStateGraph[RegressionState, None, RegressionState, RegressionState] | None
        ) = None
        self._checkpointer_context: AbstractAsyncContextManager[AsyncSqliteSaver] | None = None
        self.checkpointer: AsyncSqliteSaver | None = None

    async def initialize(self) -> None:
        if self.graph is not None:
            return
        self.checkpoint_path.parent.mkdir(parents=True, exist_ok=True)
        self._checkpointer_context = AsyncSqliteSaver.from_conn_string(str(self.checkpoint_path))
        self.checkpointer = await self._checkpointer_context.__aenter__()
        self.graph = build_graph(self.checkpointer)

    async def close(self) -> None:
        """Close the checkpoint database connection."""
        if self._checkpointer_context is None:
            return
        await self._checkpointer_context.__aexit__(None, None, None)
        self._checkpointer_context = None
        self.checkpointer = None
        self.graph = None

    async def analyze(
        self,
        request: AnalysisRequest,
    ) -> AnalysisResult | AnalysisPendingApproval:
        graph = self.graph
        if graph is None:
            raise RuntimeError("RegressionAnalyzer is not initialized. Call initialize() first.")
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
            "human_analysis_decision": None,
        }
        token = activate_config(self.config)
        thread_id = str(uuid4())
        config: RunnableConfig = {"configurable": {"thread_id": thread_id}}
        try:
            result = await graph.ainvoke(state, config=config)
            interrupts = result.get("__interrupt__", [])
            if interrupts:
                payload = interrupts[0].value
                return AnalysisPendingApproval(
                    thread_id=thread_id,
                    approval_request=ApprovalRequest(
                        message=payload["message"],
                        change_summary=payload["change_summary"],
                        changed_files=[
                            file["file_path"] for file in payload["changed_files"]
                        ],
                    ),
                )
            return self._build_analysis_result(result, request)
        finally:
            reset_config(token)

    async def resume_analysis(self, thread_id: str, approved: bool) -> AnalysisResult:
        graph = self.graph
        if graph is None:
            raise RuntimeError("RegressionAnalyzer is not initialized. Call initialize() first.")
        config: RunnableConfig = {"configurable": {"thread_id": thread_id}}
        token = activate_config(self.config)
        try:
            result = await graph.ainvoke(
                Command(resume={"approved": approved}),
                config=config,
            )
            interrupts = result.get("__interrupt__", [])
            if interrupts:
                raise RuntimeError("The graph is still waiting for human approval.")
            return self._build_analysis_result(result)
        finally:
            reset_config(token)

    @staticmethod
    def _build_analysis_result(
        result: dict,
        request: AnalysisRequest | None = None,
    ) -> AnalysisResult:
        return AnalysisResult.model_validate(
            {
                "changed_files": (
                    request.changed_files if request is not None else result["changed_files"]
                ),
                "change_summary": result["change_summary"],
                "regression_risks": result["regression_risks"],
                "security_risks": result["security_risks"],
                "analysis_level": result["analysis_level"],
            }
        )
