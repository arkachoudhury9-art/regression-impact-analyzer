from pathlib import Path

from langchain_core.tools import tool

_MAX_READ_BYTES = 10 * 1024 * 1024


def read_file_tool(root: Path):
    @tool
    def read_file(path: str) -> str:
        """Read a text file inside the repository.

        Args:
            path: Repository path, or a path returned by glob_search or grep_search.
        """
        relative = path.lstrip("/")
        candidate = (root / relative).resolve()
        if not candidate.is_relative_to(root):
            return "Path is outside the repository"
        if not candidate.is_file():
            return "File not found"
        if candidate.stat().st_size > _MAX_READ_BYTES:
            return "File is too large to read"
        try:
            return candidate.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            return "File is not text"

    return read_file
