from regression_agents import DocumentIngestionService as AgentDocumentIngestionService


class DocumentIngestionService:
    def ingest_documents(
        self, documents: list[tuple[bytes, str, str, int, int]]
    ) -> None:
        ingestion = AgentDocumentIngestionService()
        for source, file_name, content_type, repository_id, document_id in documents:
            ingestion.ingest_document(
                source,
                file_name,
                content_type,
                repository_id,
                document_id,
            )
