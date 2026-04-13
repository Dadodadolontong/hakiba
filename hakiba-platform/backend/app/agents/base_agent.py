import json
import re
from pathlib import Path
from typing import Any

import anthropic

from app.config import settings
from app.context import AgentResult, CampaignContext


class AgentMaxTurnsError(Exception):
    pass


class BaseAgent:
    def __init__(self, skill_name: str, tools: list[dict] | None = None):
        self.skill_name = skill_name
        self.tools = tools or []
        self.client = anthropic.AsyncAnthropic(api_key=settings.ANTHROPIC_API_KEY)
        self._current_context: CampaignContext | None = None

    def load_skill(self, skill_name: str) -> str:
        skill_path = Path(__file__).parent.parent / "skills" / skill_name / "SKILL.md"
        raw = skill_path.read_text(encoding="utf-8")
        # Strip YAML frontmatter between --- delimiters
        stripped = re.sub(r"^---\n.*?\n---\n", "", raw, flags=re.DOTALL).strip()
        return stripped

    def build_system_prompt(self, context: CampaignContext) -> str:
        skill_body = self.load_skill(self.skill_name)
        ctx_json = json.dumps(
            {
                "campaign_id": context.campaign_id,
                "brand": {
                    "id": context.brand.get("id"),
                    "name": context.brand.get("name"),
                    "handle": context.brand.get("handle"),
                    "tone": context.brand.get("tone"),
                    "voice_config": context.brand.get("voice_config"),
                    "target_audience": context.brand.get("target_audience"),
                    "language_mix": context.brand.get("language_mix"),
                },
                "product": context.product,
                "post_goal": context.post_goal,
                "competitor_summary": context.competitor_summary,
                "resonance_context": context.resonance_context,
                "override_notes": context.override_notes,
            },
            ensure_ascii=False,
            indent=2,
        )
        return f"{skill_body}\n\n---\n\n## Runtime Context\n\n```json\n{ctx_json}\n```"

    async def execute_tool(self, name: str, input: dict[str, Any]) -> str:
        raise NotImplementedError(
            f"Agent {self.__class__.__name__} does not implement tool: {name}"
        )

    async def run(self, user_message: str, context: CampaignContext) -> AgentResult:
        self._current_context = context
        system_prompt = self.build_system_prompt(context)
        messages: list[dict] = [{"role": "user", "content": user_message}]
        turns_used = 0

        kwargs: dict[str, Any] = {
            "model": "claude-sonnet-4-6",
            "max_tokens": 4096,
            "system": system_prompt,
            "messages": messages,
        }
        if self.tools:
            kwargs["tools"] = self.tools

        try:
            while True:
                if turns_used >= settings.MAX_AGENT_TURNS:
                    raise AgentMaxTurnsError(
                        f"Agent exceeded max turns ({settings.MAX_AGENT_TURNS})"
                    )

                response = await self.client.messages.create(**kwargs)
                turns_used += 1

                if response.stop_reason == "end_turn":
                    output_text = ""
                    for block in response.content:
                        if hasattr(block, "text"):
                            output_text += block.text
                    return AgentResult(
                        success=True,
                        output={"text": output_text, "messages": messages},
                        turns_used=turns_used,
                        skill_used=self.skill_name,
                    )

                if response.stop_reason == "tool_use":
                    # Append assistant message (serialize content blocks to dicts)
                    messages.append({
                        "role": "assistant",
                        "content": response.content,
                    })

                    # Execute each tool call and collect results
                    tool_results = []
                    for block in response.content:
                        if block.type == "tool_use":
                            try:
                                result = await self.execute_tool(block.name, block.input)
                            except NotImplementedError as exc:
                                result = f"Error: {exc}"
                            except Exception as exc:
                                result = f"Tool execution error for '{block.name}': {exc}"
                            tool_results.append(
                                {
                                    "type": "tool_result",
                                    "tool_use_id": block.id,
                                    "content": result,
                                }
                            )

                    messages.append({"role": "user", "content": tool_results})
                    kwargs["messages"] = messages
                else:
                    # Unexpected stop reason — treat as done
                    output_text = ""
                    for block in response.content:
                        if hasattr(block, "text"):
                            output_text += block.text
                    return AgentResult(
                        success=True,
                        output={"text": output_text, "messages": messages},
                        turns_used=turns_used,
                        skill_used=self.skill_name,
                    )

        except AgentMaxTurnsError:
            return AgentResult(
                success=False,
                output={},
                turns_used=turns_used,
                skill_used=self.skill_name,
                error="max turns exceeded",
            )
        except Exception as exc:
            return AgentResult(
                success=False,
                output={},
                turns_used=turns_used,
                skill_used=self.skill_name,
                error=str(exc),
            )
