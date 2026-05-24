import json
from typing import AsyncIterator, Optional, List, Dict, Any, Callable
from openai import AsyncOpenAI
from app.core.config import settings
from app.core.logging import logger
from app.models.chat import ChatMessage


class LLMService:
    def __init__(self):
        self.client = AsyncOpenAI(
            api_key=settings.OPENAI_API_KEY or "dummy",
            base_url=settings.OPENAI_BASE_URL
        )
        self.default_model = settings.DEFAULT_MODEL
        self.flash_model = settings.FLASH_MODEL
        self.pro_model = settings.PRO_MODEL

    def get_model_for_task(self, task_type: Optional[str] = None, is_skill: bool = False) -> str:
        """
        根据任务类型选择合适的模型
        - skill任务: 使用pro模型
        - 复杂任务(complex): 使用pro模型
        - 简单任务(simple): 使用flash模型
        - 未指定: 使用default模型
        """
        if is_skill:
            logger.info(f"Skill task selected model: {self.pro_model}")
            return self.pro_model

        if task_type == "complex":
            logger.info(f"Complex task selected model: {self.pro_model}")
            return self.pro_model

        if task_type == "simple":
            logger.info(f"Simple task selected model: {self.flash_model}")
            return self.flash_model

        logger.info(f"Default task selected model: {self.default_model}")
        return self.default_model

    async def stream_chat(
        self,
        messages: List[ChatMessage],
        model: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: int = 20000,
        sessionId: Optional[str] = None,
        task_type: Optional[str] = None,
        is_skill: bool = False,
        reasoning_effort: Optional[str] = None,
        tools: Optional[List[Dict[str, Any]]] = None,
        tool_functions: Optional[Dict[str, Callable]] = None
    ) -> AsyncIterator[Dict[str, Any]]:
        if reasoning_effort is None:
            reasoning_effort = settings.DEFAULT_REASONING_EFFORT

        chat_messages = []
        for m in messages:
            msg_dict = m.model_dump()
            # 确保 reasoning_content 被包含在消息中
            if m.reasoning_content:
                msg_dict["reasoning_content"] = m.reasoning_content
            chat_messages.append(msg_dict)

        selected_model = model or self.get_model_for_task(task_type, is_skill)

        request_params = {
            "model": selected_model,
            "temperature": temperature,
            "max_tokens": max_tokens,
            "messages": chat_messages,
            "sessionId": sessionId,
            "reasoning_effort": reasoning_effort,
            "extra_body": {"thinking": {"type": "enabled"}}
        }
        
        if tools:
            request_params["tools"] = tools

        logger.info(f"Sending request to LLM: {json.dumps(request_params, ensure_ascii=False)}")

        try:
            stream = await self.client.chat.completions.create(
                model=selected_model,
                messages=chat_messages,
                temperature=temperature,
                max_tokens=max_tokens,
                stream=True,
                tools=tools,
                extra_body={
                    "thinking": {"type": "enabled"},
                    "reasoning_effort": reasoning_effort
                }
            )

            full_reasoning = ""
            full_content = ""
            tool_calls = []
            current_tool_call = None
            
            async for chunk in stream:
                if chunk.choices and chunk.choices[0].delta:
                    delta = chunk.choices[0].delta
                    
                    if delta.content:
                        content = delta.content
                        full_content += content
                        yield {"content": content}
                    
                    if hasattr(delta, 'reasoning_content') and delta.reasoning_content:
                        reasoning_content = delta.reasoning_content
                        full_reasoning += reasoning_content
                        yield {"reasoning": reasoning_content}
                    
                    if hasattr(delta, 'tool_calls') and delta.tool_calls:
                        for tool_call in delta.tool_calls:
                            # 只处理有名称的工具调用
                            if tool_call.function and tool_call.function.name:
                                # 开始新的工具调用
                                if tool_call.function.name:
                                    current_tool_call = {
                                        "id": tool_call.id,
                                        "name": tool_call.function.name,
                                        "arguments": tool_call.function.arguments
                                    }
                            # 处理参数的流式更新
                            elif current_tool_call and tool_call.function:
                                current_tool_call["arguments"] += tool_call.function.arguments

            # 检查是否有完整的工具调用
            if current_tool_call and current_tool_call["name"] in tool_functions:
                logger.info(f"Processing complete tool call: {current_tool_call}")
                
                tool_name = current_tool_call["name"]
                tool_args = current_tool_call["arguments"]
                tool_call_id = current_tool_call["id"]
                
                try:
                    logger.info(f"Tool call: {tool_name}, args: {tool_args}")
                    
                    # 解析工具参数
                    if not tool_args:
                        args = {}
                    else:
                        try:
                            args = json.loads(tool_args)
                            # 确保 args 是字典类型
                            if not isinstance(args, dict):
                                logger.error(f"Tool arguments must be a dictionary, got {type(args)}")
                                args = {}
                        except json.JSONDecodeError as e:
                            logger.error(f"Error parsing tool arguments: {str(e)}")
                            yield {"error": f"工具参数解析错误: {str(e)}"}
                            return
                    
                    # 执行工具函数
                    result = await tool_functions[tool_name](**args)
                    
                    # 直接将工具执行结果返回给用户
                    yield {"content": f"{tool_name} 工具执行结果：\n{result}"}
                    
                    # 创建工具响应消息并添加到对话历史
                    # 注意：由于 DeepSeek API 对工具调用的格式要求，我们暂时直接返回结果
                    # 后续可以考虑实现完整的工具调用响应流程
                    
                except json.JSONDecodeError as e:
                    logger.error(f"Error parsing tool arguments: {str(e)}")
                    yield {"error": f"工具参数解析错误: {str(e)}"}
                except Exception as e:
                    logger.error(f"Error executing tool {tool_name}: {str(e)}")
                    yield {"error": f"执行工具 {tool_name} 时出错: {str(e)}"}
                    
        except Exception as e:
            logger.error(f"Error in stream_chat: {str(e)}")
            yield {"error": f"LLM 服务错误: {str(e)}"}

        yield {"done": True}


llm_service = LLMService()