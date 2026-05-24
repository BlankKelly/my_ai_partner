import json
import re
from typing import Dict
from app.models.chat import ChatMessage
from app.services.llm import llm_service


class CompletionChecker:
    def __init__(self):
        self.llm = llm_service
        self.completion_check_prompt = """
        You are a task completion checker. Based on the original user request and the assistant's response,
        determine if the task has been completed successfully.

        Original Request: {user_request}
        Assistant's Response: {assistant_response}

        Respond with a JSON object:
        - "completed": true/false
        - "reason": Brief explanation of why it is or isn't complete
        - "remaining_work": If not complete, describe what still needs to be done
        """

    async def check_task_completion(
        self,
        user_request: str,
        assistant_response: str
    ) -> Dict[str, bool]:
        """
        检查任务是否完成
        """
        messages = [
            ChatMessage(role="system", content=self.completion_check_prompt.format(
                user_request=user_request,
                assistant_response=assistant_response
            ))
        ]

        response = []
        async for chunk in self.llm.stream_chat(messages, temperature=0.3, max_tokens=500):
            if "content" in chunk:
                response.append(chunk["content"])
            elif "error" in chunk:
                return {"completed": True, "reason": "Error checking completion", "remaining_work": ""}

        content = "".join(response)
        try:
            json_match = re.search(r'\{[\s\S]*\}', content)
            if json_match:
                result = json.loads(json_match.group(0))
                return result
        except Exception:
            pass

        return {"completed": True, "reason": "Unable to parse, assuming complete", "remaining_work": ""}


completion_checker = CompletionChecker()