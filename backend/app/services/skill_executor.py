from typing import AsyncIterator, Dict, Any, List, Optional
from app.models.chat import ChatMessage
from app.models.skill import Skill
from app.core.logging import logger
from app.services.command_parser import command_parser
from app.services.command_executor import command_executor
from app.services.skill_state_machine import SkillState


class SkillExecutor:
    def __init__(self):
        pass

    async def execute(
        self,
        skill: Skill,
        user_request: str,
        conversation_history: Optional[List[ChatMessage]] = None,
        model: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: int = 20000,
        llm_client=None,
        execution_context: Optional[Dict[str, Any]] = None,
        user_confirmation: Optional[str] = None
    ) -> AsyncIterator[Dict[str, Any]]:
        if conversation_history is None:
            conversation_history = []

        yield {"event": "skill_start", "data": {"skill_name": skill.name, "description": skill.description}}
        yield {"event": "thinking", "data": f"正在执行 {skill.name}..."}

        if execution_context is None:
            execution_context = {
                "messages": [],
                "execution_step": 0,
                "last_response": ""
            }

        system_message = f"""You are executing a skill: {skill.name}

## Skill Description
{skill.description}

## Skill Instructions
{skill.instructions}

Follow the skill instructions above to help the user complete their request.

## Command Execution
When you need to read files, use the <read file="path/to/file" /> command.
When you need to write files, use the <write file="path/to/file" content="file content" /> command.

When you need user confirmation before proceeding, use the <ask_confirmation message="Your question here" /> command.
This will pause execution and wait for the user's response.

The system will execute these commands and provide you with the results. You should then continue with the skill execution based on the command results.
"""
        messages_to_send = [ChatMessage(role="system", content=system_message)]
        for m in conversation_history:
            if isinstance(m, dict):
                messages_to_send.append(ChatMessage(**m))
            else:
                messages_to_send.append(m)

        if execution_context["execution_step"] == 0:
            if conversation_history:
                user_message = ChatMessage(
                    role="user",
                    content=f"\n\n## User Request\n{user_request}\n\nPlease execute the skill to fulfill this request."
                )
                messages_to_send.append(user_message)
            else:
                messages_to_send.append(ChatMessage(role="user", content=user_request))
        else:
            if user_confirmation:
                confirmation_message = ChatMessage(
                    role="user",
                    content=f"\n\n## User Confirmation\n{user_confirmation}\n\nPlease continue executing the skill."
                )
                messages_to_send.append(confirmation_message)

        saved_messages = execution_context.get("messages", [])
        if saved_messages:
            for m in saved_messages:
                if isinstance(m, dict):
                    messages_to_send.append(ChatMessage(**m))
                else:
                    messages_to_send.append(m)
        else:
            for m in conversation_history:
                if isinstance(m, dict):
                    messages_to_send.append(ChatMessage(**m))
                else:
                    messages_to_send.append(m)

        last_response = execution_context.get("last_response", "")
        step = execution_context.get("execution_step", 0)

        try:
            from app.services.llm import llm_service
            client = llm_client or llm_service

            while True:
                current_response = ""
                async for chunk in client.stream_chat(
                    messages=messages_to_send,
                    model=model,
                    temperature=temperature,
                    max_tokens=max_tokens,
                    is_skill=True
                ):
                    if "content" in chunk:
                        current_response += chunk["content"]
                        yield {"event": "content", "data": chunk["content"]}
                    elif "error" in chunk:
                        yield {"event": "error", "data": chunk["error"]}
                        return
                    elif "done" in chunk and chunk["done"]:
                        pass

                content_before_commands = command_parser.extract_content_before_commands(current_response)
                if content_before_commands:
                    last_response = content_before_commands

                commands = command_parser.parse_commands(current_response)

                confirmation_commands = [c for c in commands if c["name"] == "ask_confirmation"]
                if confirmation_commands:
                    for cmd in confirmation_commands:
                        confirmation_message = cmd["attributes"].get("message", "请确认是否继续？")
                        yield {"event": "awaiting_confirmation", "data": {"message": confirmation_message}}
                        yield {
                            "event": "skill_paused",
                            "data": {
                                "skill_name": skill.name,
                                "messages": [m.dict() if hasattr(m, 'dict') else m for m in messages_to_send],
                                "last_response": last_response,
                                "execution_step": step,
                                "confirmation_request": confirmation_message
                            }
                        }
                        return

                if not commands:
                    last_response = current_response
                    break

                command_results = []
                for command in commands:
                    if command["name"] == "ask_confirmation":
                        continue
                    result = await command_executor.execute_command(command, skill_name=skill.name)
                    if result is not None:
                        yield {"event": "thinking", "data": f"执行指令: {command['name']}..."}
                        command_results.append(result)
                        yield {"event": "content", "data": f"\n指令执行结果: {result}\n"}

                command_results_str = "\n\n## Command Execution Results\n"
                for i, result in enumerate(command_results):
                    command_results_str += f"Command {i+1}: {result}\n"

                messages_to_send.append(ChatMessage(role="assistant", content=current_response))
                messages_to_send.append(ChatMessage(role="system", content=command_results_str))
                step += 1

            yield {"event": "skill_complete", "data": {"skill_name": skill.name, "result": last_response}}
            yield {"event": "done", "data": {"final_response": last_response}}

        except Exception as e:
            logger.error(f"Error executing skill {skill.name}: {str(e)}")
            yield {"event": "error", "data": str(e)}
            yield {"event": "done", "data": {"final_response": last_response}}


skill_executor = SkillExecutor()