CHANGE_CATEGORY_PROMPT = {
    "category": {
        "instructions": (
            "Using `change` as the diffs for every file in one commit and `file_content` as those files after the commit, "
            "which kind of change does the commit make overall? "
            "The files may be in any programming language. Judge the behavior, not the language or framework."
        ),
        "criteria": {
            "template": (
                "The commit adds scaffolding, generated files, or repeated structure and does not change product behavior. "
                "The files are shells, boilerplate, or copied layout."
            ),
            "business_logic": (
                "The commit changes rules, calculations, data handling, or API behavior that decide what the product does. "
                "Choose this when any changed file changes validation, persistence, permissions, or a response, even if other files are presentation."
            ),
            "ui": (
                "The commit changes what a person sees or interacts with, and the files keep the same rules. "
                "Examples: layout, styling, copy, templates, or other presentation, in whatever language those files use."
            ),
        },
    },
    "criticality": {
        "instructions": (
            "Using `change` as the diffs for every file in one commit and `file_content` as those files after the commit, "
            "how much harm can this commit cause if it is wrong? Judge the commit as a whole, using its most serious effect. "
            "The files may be in any programming language. Judge the behavior, not the language or framework."
        ),
        "criteria": [
            "The commit is local copy, formatting, or presentation. The files show no change to behavior, data, security, or availability.",
            "The commit changes one feature's behavior. A mistake stays inside that feature and can be reverted without losing or exposing data.",
            "The commit touches authentication, payments, data writes, or shared infrastructure. A mistake can lose data, expose data, or stop a core flow, and the files show no safe workaround.",
        ],
    },
}
