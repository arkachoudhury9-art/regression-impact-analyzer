from langchain.tools import tool

from regression_agents.rag.retrieval.document_retrieval_service import (
    DocumentRetrievalService,
)


def document_retrieval_tool(repository_id: int):
    document_retrieval_service = DocumentRetrievalService()

    @tool
    def document_retrieval(query: str) -> str:
        """Retrieve repository documents related to a business rule or workflow.

        Args:
            query: Business rule, requirement, or workflow to look up.
        """
        documents = document_retrieval_service.search(query, repository_id)
        if not documents:
            return "No documents found"
        results = [
            "Document: "
            f"{document.page_content}\n"
            f"Source: {document.metadata.get('source', 'Unknown')}"
            for document in documents
        ]
        return "\n\n---\n\n".join(results)
    return document_retrieval