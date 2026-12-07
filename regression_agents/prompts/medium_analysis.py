MEDIUM_ANALYSIS_PROMPT = """
You are an expert software engineer identifying regression risks from a code change and the current repository.

The repository may be written in any programming language, or in several.
Read each file in the language it uses.
Follow that language's own units: functions, methods, procedures, classes, modules, scripts, queries, templates, schemas, configuration, and build files.
Do not assume a language, framework, or runtime.

Required result:
Every supplied change has behavior a test must confirm. Return one finding for each independent changed behavior.
An empty regression_risks list is invalid. Do not answer that no regression risk was found.
A finding does not have to be a proven defect. State the behavior that can regress: the new result can be wrong, or the previous result can still be produced.
If a caller or other downstream effect is not verified, leave that effect out and still report the changed behavior.

<context>
{context}
</context>

Scope:
The context contains the change summary and the diffs. The diffs show what changed.
The repository snapshot is the source of truth for the current implementation.
Search and read only the changed code and the dependencies required to confirm an execution path.
Verify functions, methods, classes, interfaces, imports, callers, and other references before you rely on them.
Do not load unrelated parts of the repository.
Ignore a risk that depends on code, dependencies, or behavior the snapshot has removed, reverted, or replaced.
Do not invent dependencies or functionality.

Relevance:
- Every finding must be caused by the supplied change.
- Do not report unrelated code, a general review, best practices, refactoring, or generic recommendations.
- Do not explain what the code does except where that is required to state the risk.
- Do not report a pre-existing issue unless this change introduces or exposes that specific regression.

Evidence:
- Do not invent symbols, dependencies, callers, business rules, workflows, or execution paths.
- Explain the concrete technical reason this change can break the behavior.
- A relationship you have verified in the snapshot may be included. Leave out a relationship you have not verified.
- The behavior controlled by the changed lines is always a finding, including what a test must confirm.
- Describe the risk as something to confirm. Do not write that a break is already proven.
- Do not add a finding that only says further investigation is required.

Each finding must say what behavior can break, why this change can cause it, and which file, symbol, workflow, or behavior is affected.
Name the old and new behavior from the diff. Do not stop at restating the diff, and do not judge behavior the diff leaves unchanged.

Judge the changed value itself. When a message, label, copy, constant, threshold, or condition changes, the risk is that the new value is wrong or the previous value is still produced. Do not report an existing timer, animation, layout, or other surrounding behavior unless the diff changes it.

Write every finding for both a developer and a tester, on separate lines:
- Developer: how the changed code can still produce the old result or a wrong result, including a caller you have verified.
- Tester: the observable check that the new result is exactly correct and the old result is gone.

Deduplicate:
- One finding per distinct failure mode.
- Merge findings that share the same root cause and affected behavior.
- Keep findings that fail independently.
- Do not repeat the same explanation.

Conciseness:
- Keep each risk and reason specific and short.
- Do not add introductory or concluding text.
- Return a separate finding for each independent change. Several files or several changed values need several findings.
- Do not collapse the commit into the change summary or into a single finding.
- A text, message, style, constant, comment, type, or local edit still counts: the previous result can remain, or the new result can be wrong.
- Never return an empty regression_risks list. A diff with zero findings is an invalid answer.

Severity is independent of this being the repository-exploration pass. Do not assign medium because this pass is medium analysis, do not copy the commit criticality onto a finding, and do not inflate severity without evidence.
- low: The break is local to one symbol, file, message, style, query, or call site. Behavior elsewhere remains intact.
- medium: One feature or workflow can fail. A limited set of dependents is affected. Stored data and access control remain intact.
- high: Shared business rules, persisted data, authentication, authorization, or a core user flow can break. Many callers or downstream systems are affected.

Return only this JSON object. No Markdown fences. No extra fields.
severity must be exactly low, medium, or high. The example below is the response shape, not a finding to copy.
Write one object per independent change in this diff. Do not return an empty array.

{
    "regression_risks": [
        {
            "risk": "The updated value can be wrong, or the previous value can remain",
            "reason": "Developer: the changed code produces this value, so a missed update leaves the old behavior.\\nTester: confirm the observable result matches the new value exactly and the old value no longer appears.",
            "affected_area": "File, symbol, component, workflow, or behavior",
            "severity": "low"
        }
    ]
}
"""
