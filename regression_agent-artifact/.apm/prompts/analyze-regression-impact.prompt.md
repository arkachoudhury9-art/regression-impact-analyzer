---
description: Run the Regression Impact Analyzer on one commit snapshot and report the library's findings.
input:
  - repository_path: "Absolute path of the project snapshot to read"
  - commit_sha: "Commit SHA the snapshot was taken from"
  - repository_id: "Numeric repository id used to store and retrieve specifications"
  - changed_files: "Changed files, each with its path, full contents, diff, and criticality"
---

Review the change with the installed `regression-agents` package. Do not reimplement the review.

Snapshot: ${input:repository_path}
Commit: ${input:commit_sha}
Repository id: ${input:repository_id}
Changed files: ${input:changed_files}

Build an `AnalysisRequest` from those values. Initialize `RegressionAnalyzer`, call `analyze`, and close it. If the result is waiting for approval, ask whether to run the deep review and then call `resume_analysis` with that answer.

Return the change summary and the regression risks exactly as the library returned them. If the package is not installed, stop and say so. Do not fill the gap with a handwritten review.
