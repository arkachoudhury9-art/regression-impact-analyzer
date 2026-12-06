from typing import Literal

MediumRunner = Literal["langchain", "sandbox"]

# "langchain" searches the snapshot on disk. "sandbox" runs the Docker agent.
MEDIUM_ANALYSIS_RUNNER: MediumRunner = "langchain"
