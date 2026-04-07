# Getting Started with Strands Agents

This notebook introduces the core concepts of [Strands Agents](https://strandsagents.com) needed for the workshop. Similar patterns exist in LangGraph, AutoGen, CrewAI, and other agent frameworks.

**Familiar with Strands Agents?** You can skip to [`01-graphrag-demo/`](../01-graphrag-demo/), or review specific sections below if you need a refresher on tools, hooks, or multi-agent patterns.

## What You Will Learn

- Creating an agent with `Agent()` and `system_prompt`
- Choosing a model provider (Amazon Bedrock by default)
- Building tools with the `@tool` decorator
- Using lifecycle hooks to enforce rules (`cancel_tool`)
- Multi-agent swarms with `Swarm`

## Run

```bash
cd 00-getting-started
pip install -r requirements.txt
```

Open `getting_started_strands.ipynb` in your code editor.

## Resources

- [Strands Agents Documentation](https://strandsagents.com/docs/user-guide/quickstart/overview/)
