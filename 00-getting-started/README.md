# Getting Started with Strands Agents

New to [Strands Agents](https://strandsagents.com)? This notebook introduces the core concepts you need for the workshop.

**If you already know Strands Agents, skip this and go to [`01-graphrag-demo/`](../01-graphrag-demo/).**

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

- [Strands Agents Documentation](https://strandsagents.com/docs/)
- [Agents](https://strandsagents.com/docs/user-guide/concepts/agents/)
- [Tools](https://strandsagents.com/docs/user-guide/concepts/tools/)
- [Hooks](https://strandsagents.com/docs/user-guide/concepts/hooks/)
- [Multi-Agent](https://strandsagents.com/docs/user-guide/concepts/multi-agent/)
- [Model Providers](https://strandsagents.com/docs/user-guide/concepts/model-providers/)
