# Getting Started with Strands Agents

New to [Strands Agents](https://strandsagents.com)? This notebook introduces the core concepts you need for the workshop.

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
- [Agent Loop](https://strandsagents.com/docs/user-guide/concepts/agents/agent-loop/)
- [Tools](https://strandsagents.com/docs/user-guide/concepts/tools/overview/)
- [Hooks](https://strandsagents.com/docs/user-guide/concepts/agents/hooks/)
- [Multi-Agent Swarm](https://strandsagents.com/docs/user-guide/concepts/multi-agent/swarm/)
- [Model Providers](https://strandsagents.com/docs/user-guide/concepts/model-providers/bedrock/)
