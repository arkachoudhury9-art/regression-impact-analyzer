# Install the Python package

This file is the install path for the library. `apm install` does not install it.

From the impact-change-regression repository:

```bash
uv venv
uv pip install -e "regression_agents[rag]"
```

`rag` is required. Importing `regression_agents` loads the specification store, which needs those packages. Add `,sandbox` only when `medium_runner` is `sandbox`.

The library is not published from this artifact. To use it outside this repository, build a wheel from `regression_agents/` and publish that wheel to an internal Python index, then install `regression-agents[rag]` from that index. Do not copy the source into this directory.
