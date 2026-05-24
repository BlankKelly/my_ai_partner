import json
import re
from typing import Dict, Any, Optional, List
from app.models.chat import ChatMessage
from app.services.llm import llm_service


class IntentAnalyzer:
    def __init__(self):
        self.llm = llm_service

    async def analyze_intent(
        self,
        user_request: str,
        skills: Optional[List[Dict[str, Any]]] = None
    ) -> Dict[str, Any]:
        """
        分析用户意图，判断是命中 skill 还是走 agent 模式
        """
        system_prompt = """You are an intent analyzer. Analyze the user's request and determine:

1. Does the user's request match any of the available skills? (intent: "skill")
2. Or is it a general question/agentic task that requires planning? (intent: "agent")

Available Skills:
{skills_context}

IMPORTANT: Only use "skill" intent if the request clearly aligns with a specific skill's purpose.
If unsure, use "agent" intent and let the agentic loop handle it.

Response with JSON:
- "intent": "skill" or "agent"
- "matched_skill": Skill name if matched (only for intent="skill")
- "main_goal": The main goal of the request
- "task_type": "simple" or "complex" (only for intent="agent")
- "sub_tasks": Array of sub-task descriptions (only for intent="agent" and task_type="complex")

Examples:
- "Draw a flowchart for login process" + skill:diagram-design available -> intent: "skill", matched_skill: "diagram-design"
- "What's the weather in Beijing?" -> intent: "agent", task_type: "simple"
- "Write a report and save it to file" -> intent: "agent", task_type: "complex", sub_tasks: ["Write the report", "Save to file"]
"""

        if skills:
            skills_context = "\n\n".join([
                f"## Skill: {s['name']}\nDescription: {s.get('description', 'No description')}"
                for s in skills
            ])
            system_prompt = system_prompt.format(skills_context=skills_context)
        else:
            system_prompt = system_prompt.format(skills_context="(No skills available)")

        messages = [
            ChatMessage(role="system", content=system_prompt),
            ChatMessage(role="user", content=user_request)
        ]

        response = []
        async for chunk in self.llm.stream_chat(messages, temperature=0.3, max_tokens=2000, task_type="simple"):
            if "content" in chunk:
                response.append(chunk["content"])
            elif "error" in chunk:
                return {
                    "intent": "agent",
                    "task_type": "simple",
                    "main_goal": user_request,
                    "sub_tasks": [],
                    "error": chunk["error"]
                }

        content = "".join(response)
        try:
            json_match = re.search(r'\{[\s\S]*\}', content)
            if json_match:
                result = json.loads(json_match.group(0))
                if "intent" not in result:
                    result["intent"] = "agent"
                return result
        except Exception:
            pass

        return {
            "intent": "agent",
            "task_type": "simple",
            "main_goal": user_request,
            "sub_tasks": []
        }


intent_analyzer = IntentAnalyzer()