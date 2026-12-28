# AGENTS.md

Six independent demos (`00-getting-started` to `06-agentcore-boto3-demo`) on controlling agent hallucinations with Strands Agents 1.27+ and Amazon Bedrock. Root README says Python 3.9+; demo 06 needs 3.11+. Each folder is its own project with its own `requirements.txt`. The folder's `README.md` is the walkthrough.

## Commands

Set up one demo. Run from its folder; there is no root install.

```bash
cd 01-graphrag-demo
uv venv && uv pip install -r requirements.txt
```

Run a demo (needs AWS credentials with Bedrock model access, and more for 01, 05 and 06; see the folder README):

```bash
uv run load_vector_data_lite.py    # 01: FAISS index, lite subset
uv run build_graph_lite.py         # 01: Neo4j graph, lite subset
uv run travel_agent_demo.py        # 01: agent demo
uv run setup_controls.py           # 05: once, before the steering demo
uv run test_hooks_vs_control.py    # 05
uv run test_multiagent_hallucinations.py   # 03
uv run test_neurosymbolic_hooks.py         # 04
uv run token_comparison_app.py     # 02
uv run python cleanup.py           # 06: deletes the AWS resources the notebook created
```

Most demos also ship a notebook (`*.ipynb`) with the same steps; open it in Jupyter or VS Code.

Offline check, no AWS or model calls. Run it on every Python file you change:

```bash
python -m py_compile $(git ls-files '*.py')
```

There is no test suite or linter config. The `test_*.py` scripts call live models.

## Gotchas

- Dependencies are lower bounds (`>=`), with no lock file, and each folder has its own list. Do not add a root `requirements.txt`.
- Some scripts need an extra install that is not in `requirements.txt`: `pip install "strands-agents[openai]"` and `OPENAI_API_KEY`. The comments in `03-multiagent-demo/test_multiagent_hallucinations.py:25` show the pattern.
- `01-graphrag-demo`: extract `hotel-faqs.zip` into `data/` before the loaders. The generated `faqs_*` files are gitignored; rebuild them, do not commit them.
- `05-steering-demo` uses an Agent Control server, not `controls.yaml`. Start the server and run `setup_controls.py` once before the demo.
- `06-agentcore-boto3-demo/agent_requirements.txt` is the runtime package deployed to AgentCore. Local setup uses `requirements.txt`.
- `.bedrock_agentcore.yaml` is generated and gitignored because it holds account-specific values.
- "Failed to detach context" OpenTelemetry warnings in demos 03 to 05 are harmless.

## Boundaries

- Always: run the `py_compile` check above before committing. Keep each folder's README commands copy-pasteable.
- Ask first: running `deploy_agentcore.ipynb` or `cleanup.py` against a real AWS account; adding a dependency; changing a model ID.
- Never: commit `.env`, `.bedrock_agentcore.yaml`, account IDs, ARNs, profile names or API keys; commit generated `faqs_*` files or `neo4j/` data; remove `LICENSE` or `CODE_OF_CONDUCT.md`.
