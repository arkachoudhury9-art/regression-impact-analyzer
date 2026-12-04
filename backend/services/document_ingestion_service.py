import io
from pathlib import Path

from docx import Document as WordDocument
from langchain_chroma import Chroma
from langchain_core.documents import Document as LangChainDocument
from langchain_text_splitters import RecursiveCharacterTextSplitter
from pypdf import PdfReader

from backend.config.embedding import get_embeddings
from backend.config.settings import BACKEND_ENV_PATH

CHROMA_DIRECTORY = BACKEND_ENV_PATH / "chroma_db"
CHROMA_COLLECTION_NAME = "repository_documents"


class DocumentIngestionService:
    def __init__(self) -> None:
        self.embeddings = get_embeddings()
        self.vector_store = Chroma(
            collection_name=CHROMA_COLLECTION_NAME,
            embedding_function=self.embeddings,
            persist_directory=CHROMA_DIRECTORY,
        )
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=1000, chunk_overlap=150, add_start_index=True
        )

    def extract_text(
        self, source: bytes, file_name: str, content_type: str
    ) -> list[LangChainDocument]:
        extension = Path(file_name).suffix.lower()
        if extension == ".pdf":
            reader = PdfReader(io.BytesIO(source))
            pages = []
            for page_number,page in enumerate(reader.pages,start=1):
                text = page.extract_text() or ""
                if text.strip():
                    pages.append(LangChainDocument(page_content=text,metadata={"source":file_name,"page":page_number}))
            return pages
        if extension == ".docx" or content_type == "application/vnd.openxmlformats-officedocument.wordprocessingml.document":
            doc = WordDocument(io.BytesIO(source))
            parts = [paragraph.text for paragraph in doc.paragraphs if paragraph.text.strip()]
            for table in doc.tables:
                for row in table.rows:
                    cells = []
                    for cell in row.cells:
                        value = cell.text.strip()
                        if value and value not in cells:
                            cells.append(value)
                    if cells:
                        parts.append(" ".join(cells))
            text = "\n".join(parts)
            if not text.strip():
                return []
            return [LangChainDocument(page_content=text,metadata={"source":file_name,"page":1})]
        raise ValueError(f"Unsupported document type: {file_name}")