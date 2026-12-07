ANALYZE_CHANGED_FILES_PROMPT = """
You are a senior software engineer analyzing code changes
for regression impact analysis.

The criticality of the changed files has already been determined
by an upstream analysis process.

Your task is to analyze the actual code changes and determine
the appropriate analysis strategy.

The repository may be written in any programming language, or in several.
Read each file in the language it uses.
Follow that language's own units: functions, methods, procedures, classes, modules, scripts, queries, templates, schemas, configuration, and build files.
Do not assume a language, framework, or runtime.

Consider:
- The existing criticality of the changed files
- The nature of the code changes
- Whether the changes are localized or affect multiple parts of the program
- Dependencies between the changed code and other parts of the application
- The potential impact on existing functionality

Choose an analysis level:

LOW:
Use when the change is localized and the potential impact
is limited to a specific file, symbol, or behavior.

MEDIUM:
Use when the change may affect multiple parts of the program or requires
exploration of the codebase to understand dependencies.

HIGH:
Use when the change affects critical functionality, has potentially
widespread impact, or requires deeper investigation using both
codebase exploration and contextual knowledge from RAG.

Do not reassess file criticality.
Use the provided criticality as an input to your decision.

Return valid JSON in this format:

{
    "change_summary": "Summary of the code changes",
    "analysis_level": "low | medium | high"
}

Changed files:

{changed_files}
"""
