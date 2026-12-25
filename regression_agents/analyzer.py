from contextlib import AbstractAsyncContextManager
from uuid import uuid4

from langchain_core.runnables import RunnableConfig
from langfuse import get_client, observe, propagate_attributes
from langfuse.langchain import CallbackHandler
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

    # capture_* are off: the default would record the whole request, including file contents.
    @observe(name="analyze-regression-impact", capture_input=False, capture_output=False)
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
        # The handler records graph nodes, agent model calls and tool calls. LangChain
        # passes it down to the agents that run inside the nodes.
        config: RunnableConfig = {
            "configurable": {"thread_id": thread_id},
            "callbacks": [CallbackHandler()],
        }
        langfuse = get_client()
        langfuse.update_current_span(
            input=[
                {"file_path": item.file_path, "criticality": item.criticality}
                for item in request.changed_files
            ]
        )
        try:
            # Everything the graph calls inside this block joins the trace and the session.
            # resume_analysis uses the same session_id, so a paused review stays together.
            with propagate_attributes(
                session_id=thread_id,
                metadata={
                    "repository_id": str(request.repository_id),
                    "commit_sha": request.latest_commit_sha,
                },
            ):
                result = await graph.ainvoke(state, config=config)
            interrupts = result.get("__interrupt__", [])
            if interrupts:
                payload = interrupts[0].value
                langfuse.update_current_span(output={"status": "awaiting_approval"})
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
            analysis = self._build_analysis_result(result, request)
            langfuse.update_current_span(
                output={
                    "status": "complete",
                    "analysis_level": analysis.analysis_level,
                    "risk_count": len(analysis.regression_risks),
                }
            )
            return analysis
        finally:
            reset_config(token)

    @observe(name="resume-regression-analysis", capture_input=False, capture_output=False)
    async def resume_analysis(self, thread_id: str, approved: bool) -> AnalysisResult:
        graph = self.graph
        if graph is None:
            raise RuntimeError("RegressionAnalyzer is not initialized. Call initialize() first.")
        config: RunnableConfig = {
            "configurable": {"thread_id": thread_id},
            "callbacks": [CallbackHandler()],
        }
        langfuse = get_client()
        langfuse.update_current_span(input={"approved": approved})
        token = activate_config(self.config)
        try:
            with propagate_attributes(session_id=thread_id):
                result = await graph.ainvoke(
                    Command(resume={"approved": approved}),
                    config=config,
                )
            interrupts = result.get("__interrupt__", [])
            if interrupts:
                raise RuntimeError("The graph is still waiting for human approval.")
            analysis = self._build_analysis_result(result)
            langfuse.update_current_span(
                output={
                    "status": "complete",
                    "analysis_level": analysis.analysis_level,
                    "risk_count": len(analysis.regression_risks),
                }
            )
            return analysis
        finally:
            reset_config(token)

    @staticmethod
    def _build_analysis_result(
        result: dict,
        request: AnalysisRequest | None = None,
    ) -> AnalysisResult:
        changed_files = request.changed_files if request is not None else result["changed_files"]
        return AnalysisResult.model_validate(
            {
                "changed_files": changed_files,
                "change_summary": result["change_summary"],
                "regression_risks": result["regression_risks"],
                "security_risks": result["security_risks"],
                "analysis_level": result["analysis_level"],
            }
        )


