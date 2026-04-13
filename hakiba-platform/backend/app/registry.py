from typing import Type


class AgentRegistry:
    _agents: dict[str, Type] = {}

    @classmethod
    def register(cls, name: str, agent_class: Type) -> None:
        cls._agents[name] = agent_class

    @classmethod
    def get(cls, name: str):
        agent_class = cls._agents.get(name)
        if agent_class is None:
            raise KeyError(f"Agent '{name}' not found in registry. Available: {list(cls._agents.keys())}")
        return agent_class()
