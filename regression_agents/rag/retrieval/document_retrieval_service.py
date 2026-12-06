from langchain_chroma import Chroma
from langchain_core.documents import Document

from ...model_provider import chroma_directory, get_embeddings
from ..ingestion.document_ingestion_service import CHROMA_COLLECTION_NAME


class DocumentRetrievalService:
    def __init__(self) -> None:
        self.embeddings = get_embeddings()
        self.vector_store = Chroma(
            collection_name=CHROMA_COLLECTION_NAME,
            embedding_function=self.embeddings,
            persist_directory=str(chroma_directory()),
        )

    def search(
        self, query: str, repository_id: int, top_k: int | None = None
    ) -> list[Document]:
        if top_k is None:
            top_k = 5
        results = self.vector_store.similarity_search(
            query=query,
            k=top_k,
            filter={"repository_id": str(repository_id)},
        )
        return results
    
    def search_by_score(
        self, query: str, repository_id: int, min_score: float = 0.5, top_k: int | None = None
    ) -> list[tuple[Document, float]]:
        if top_k is None:
            top_k = 5
        results = self.vector_store.similarity_search_with_score(
            query=query,
            k=top_k,
            filter={"repository_id": str(repository_id)},
        )
        return results
