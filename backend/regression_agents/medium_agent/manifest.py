import os
from pathlib import Path

from agents.sandbox import Manifest
from agents.sandbox.entries import LocalDir


def build_medium_agent_manifest(repository_path: Path) -> Manifest:
    repository_path = repository_path.resolve()

    if not repository_path.exists():
        raise ValueError(f"Repository path {repository_path} does not exist")
    
    if not repository_path.is_dir():
        raise ValueError(f"Repository path {repository_path} is not a directory")
    
    if not os.access(repository_path, os.R_OK):
        raise ValueError(f"Repository path {repository_path} is not readable")
    
    if not os.access(repository_path, os.W_OK):
        raise ValueError(f"Repository path {repository_path} is not writable")

    return Manifest(
       entries={
        "repo":LocalDir(src=str(repository_path))
       }
    )