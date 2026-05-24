from typing import AsyncIterator, Optional, List, Dict, Any
from app.models.chat import ChatMessage
from app.services.llm import llm_service
from app.services.intent_analyzer import intent_analyzer
from app.services.completion_checker import completion_checker
from app.services.tools import tool_registry


class AgentExecutor:
    def __init__(self):
        self.llm = llm_service
        self.intent_analyzer = intent_analyzer
        self.completion_checker = completion_checker
        self.max_iterations = 10

    async def execute(
        self,
        messages: List[ChatMessage],
        user_request: str,
        model: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: int = 20000,
        skills: Optional[List[Dict[str, Any]]] = None,
        sessionId: Optional[str] = None,
        task_analysis: Optional[Dict[str, Any]] = None
    ) -> AsyncIterator[Dict[str, Any]]:
        """
        Agent 模式执行器，协调意图分析、任务执行和完成检查
        """
        iteration = 0
        conversation_history = list(messages)
        last_response = ""

        # 从工具注册表获取工具
        tools = []
        tool_functions = {}
        
        for tool_name, tool_info in tool_registry.list().items():
            tools.append({
                "type": "function",
                "function": {
                    "name": tool_name,
                    "description": tool_info["description"],
                    "parameters": tool_info["parameters"]
                }
            })
            
            tool_instance = tool_registry.get(tool_name)
            if tool_instance:
                tool_functions[tool_name] = tool_instance.execute

        yield {"event": "thinking", "data": "正在分析任务..."}

        if task_analysis is None:
            task_analysis = await self.intent_analyzer.analyze_intent(user_request, skills)

        if "error" in task_analysis:
            yield {"event": "error", "data": task_analysis["error"]}
            return

        yield {"event": "task_analysis", "data": task_analysis}

        if task_analysis.get("task_type") == "complex":
            yield {"event": "thinking", "data": f"检测到复杂任务，已分解为 {len(task_analysis['sub_tasks'])} 个子任务"}

            for i, subtask in enumerate(task_analysis['sub_tasks'], 1):
                yield {"event": "subtask_start", "data": {"current": i, "total": len(task_analysis['sub_tasks']), "description": subtask}}

                subtask_message = ChatMessage(
                    role="user",
                    content=f"请完成以下子任务 ({i}/{len(task_analysis['sub_tasks'])}): {subtask}\n\n用户原始请求: {user_request}"
                )

                subtask_response = []
                subtask_reasoning = []
                async for chunk in self.llm.stream_chat(
                    messages=conversation_history + [subtask_message],
                    model=model,
                    temperature=temperature,
                    max_tokens=max_tokens,
                    sessionId=sessionId,
                    task_type="complex",
                    tools=tools,
                    tool_functions=tool_functions
                ):
                    if "content" in chunk:
                        subtask_response.append(chunk["content"])
                        yield {"event": "subtask_progress", "data": {"content": chunk["content"]}}
                    elif "reasoning" in chunk:
                        subtask_reasoning.append(chunk["reasoning"])
                        yield {"event": "reasoning", "data": chunk["reasoning"]}
                    elif "tool_call" in chunk:
                        yield {"event": "tool_call", "data": chunk["tool_call"]}
                    elif "error" in chunk:
                        yield {"event": "error", "data": f"工具调用错误: {chunk['error']}"}
                        return
                    elif "done" in chunk and chunk["done"]:
                        pass

                subtask_result = "".join(subtask_response)
                subtask_reasoning_content = "".join(subtask_reasoning)
                last_response = subtask_result
                conversation_history.append(subtask_message)
                # 创建包含 reasoning_content 的助手消息
                assistant_message = ChatMessage(
                    role="assistant", 
                    content=subtask_result,
                    reasoning_content=subtask_reasoning_content
                )
                conversation_history.append(assistant_message)

                yield {"event": "subtask_complete", "data": {"current": i, "total": len(task_analysis['sub_tasks']), "result": subtask_result}}

        else:
            yield {"event": "thinking", "data": "直接回答用户问题"}

            response_reasoning = []
            async for chunk in self.llm.stream_chat(
                messages=messages,
                model=model,
                temperature=temperature,
                max_tokens=max_tokens,
                sessionId=sessionId,
                task_type="simple",
                tools=tools,
                tool_functions=tool_functions
            ):
                if "content" in chunk:
                    last_response += chunk["content"]
                    yield {"event": "content", "data": chunk["content"]}
                elif "reasoning" in chunk:
                    response_reasoning.append(chunk["reasoning"])
                    yield {"event": "reasoning", "data": chunk["reasoning"]}
                elif "tool_call" in chunk:
                    yield {"event": "tool_call", "data": chunk["tool_call"]}
                elif "error" in chunk:
                    yield {"event": "error", "data": chunk["error"]}
                    return
                elif "done" in chunk and chunk["done"]:
                    pass
            
            # 创建包含 reasoning_content 的助手消息并添加到对话历史
            if last_response:
                response_reasoning_content = "".join(response_reasoning)
                assistant_message = ChatMessage(
                    role="assistant", 
                    content=last_response,
                    reasoning_content=response_reasoning_content
                )
                conversation_history.append(assistant_message)

        yield {"event": "checking_completion", "data": "正在检查任务完成状态..."}

        completion_status = await self.completion_checker.check_task_completion(user_request, last_response)
        yield {"event": "completion_status", "data": completion_status}

        if not completion_status.get("completed", True) and iteration < self.max_iterations:
            remaining_work = completion_status.get("remaining_work", "")
            if remaining_work:
                yield {"event": "iterating", "data": f"任务未完成，继续: {remaining_work}"}

                iteration_message = ChatMessage(
                    role="user",
                    content=f"请继续完成剩余工作: {remaining_work}\n\n之前已完成的内容:\n{last_response[:500]}..."
                )

                conversation_history.append(iteration_message)

                additional_response = []
                additional_reasoning = []
                async for chunk in self.llm.stream_chat(
                    messages=conversation_history,
                    model=model,
                    temperature=temperature,
                    max_tokens=max_tokens,
                    sessionId=sessionId,
                    task_type="complex",
                    tools=tools,
                    tool_functions=tool_functions
                ):
                    if "content" in chunk:
                        additional_response.append(chunk["content"])
                        yield {"event": "content", "data": chunk["content"]}
                    elif "reasoning" in chunk:
                        additional_reasoning.append(chunk["reasoning"])
                        yield {"event": "reasoning", "data": chunk["reasoning"]}
                    elif "tool_call" in chunk:
                        yield {"event": "tool_call", "data": chunk["tool_call"]}
                    elif "error" in chunk:
                        yield {"event": "error", "data": f"工具调用错误: {chunk['error']}"}
                        return
                    elif "done" in chunk and chunk["done"]:
                        pass

                additional_content = "".join(additional_response)
                additional_reasoning_content = "".join(additional_reasoning)
                last_response += additional_content
                
                # 创建包含 reasoning_content 的助手消息并添加到对话历史
                if additional_content:
                    assistant_message = ChatMessage(
                        role="assistant", 
                        content=additional_content,
                        reasoning_content=additional_reasoning_content
                    )
                    conversation_history.append(assistant_message)
                completion_status = await self.completion_checker.check_task_completion(user_request, last_response)
                yield {"event": "completion_status", "data": completion_status}
                iteration += 1

        yield {"event": "done", "data": {"final_response": last_response}}


agent_executor = AgentExecutor()
