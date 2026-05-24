import json
from fastapi import APIRouter, Body
from typing import Optional, List, Dict, Any
from sse_starlette.sse import EventSourceResponse
from app.core.logging import logger
from app.models.chat import ChatRequest, ChatMessage
from app.services.skill import skill_service
from app.services.skill_executor import skill_executor
from app.services.skill_state_machine import SkillState
from app.services.skill_state_manager import skill_state_manager
from app.services.agent import agent_executor
from app.services.session_service import load_session_messages, save_session_message, build_session_messages
from app.database import get_conversation_history

router = APIRouter(prefix="/chat", tags=["chat"])


def sse_json_response(data: Any, event: Optional[str] = None) -> Dict[str, Any]:
    result = {"data": json.dumps(data, ensure_ascii=False)}
    if event:
        result["event"] = event
    return result


def get_enabled_skills_data() -> List[Dict[str, Any]]:
    enabled_skills = skill_service.get_skills()
    skills_data = []
    for s in enabled_skills:
        skill = skill_service.get_skill(s.name)
        if skill:
            skills_data.append({
                "name": s.name,
                "description": s.description,
                "instructions": skill.instructions
            })
    return skills_data


async def analyze_intent_with_state(user_request: str, skills_data, session_id: str):
    from app.services.intent_analyzer import intent_analyzer

    context = skill_state_manager.get_session(session_id)
    if context and context.state == SkillState.AWAITING_CONFIRMATION.value:
        return {
            "intent": "skill",
            "matched_skill": context.skill_name,
            "task_type": "skill_resume",
            "main_goal": context.user_request
        }

    return await intent_analyzer.analyze_intent(user_request, skills_data)


async def handle_skill_execution(
    skill_obj,
    user_input: str,
    messages: List[ChatMessage],
    session_id: str,
    model: Optional[str],
    temperature: float,
    max_tokens: int
):
    skill_state_manager.start_skill(session_id, skill_obj.name, user_input)

    async def event_generator():
        full_response = ""
        full_reasoning = ""

        async def save_and_check_done(event_type, resp_text):
            if session_id:
                await save_session_message(session_id, "assistant", resp_text, full_reasoning)
                logger.info(f"Saved session context for sessionId: {session_id}")

        try:
            async for chunk in skill_executor.execute(
                skill=skill_obj,
                user_request=user_input,
                conversation_history=messages,
                model=model,
                temperature=temperature,
                max_tokens=max_tokens
            ):
                event_type = chunk.get("event")
                data = chunk.get("data")

                if event_type == "skill_paused":
                    paused_data = chunk.get("data", {})
                    logger.info(f"Saved skill paused state for session {session_id}")
                    continue

                if event_type == "error":
                    yield sse_json_response({"type": "error", "error": data, "area": "thought"}, "error")
                    yield {"event": "end", "data": "[DONE]"}
                    return
                elif event_type in ["done", "end"]:
                    await save_and_check_done(event_type, full_response)
                    yield {"event": "end", "data": "[DONE]"}
                    return
                else:
                    if event_type == "content":
                        full_response += data
                        yield sse_json_response({"content": data})
                    elif event_type == "reasoning":
                        full_reasoning += data
                        yield sse_json_response({"reasoning": data})
                    else:
                        yield sse_json_response({event_type: data})

        except Exception as e:
            logger.error(f"Error in skill execution: {str(e)}")
            yield sse_json_response({"type": "error", "error": str(e), "area": "thought"}, "error")
            yield {"event": "end", "data": "[DONE]"}

    return EventSourceResponse(event_generator())


async def handle_agent_execution(
    messages: List[ChatMessage],
    user_input: str,
    skills_data: Optional[List[Dict[str, Any]]],
    session_id: str,
    model: Optional[str],
    temperature: float,
    max_tokens: int,
    task_analysis: Optional[Dict[str, Any]] = None
):
    async def event_generator():
        full_response = ""
        full_reasoning = ""

        async def save_and_check_done(event_type, resp_text):
            if session_id:
                await save_session_message(session_id, "assistant", resp_text, full_reasoning)
                logger.info(f"Saved session context for sessionId: {session_id}")

        try:
            async for chunk in agent_executor.execute(
                messages=messages,
                user_request=user_input,
                model=model,
                temperature=temperature,
                max_tokens=max_tokens,
                skills=skills_data,
                sessionId=session_id,
                task_analysis=task_analysis
            ):
                event_type = chunk.get("event")
                data = chunk.get("data")

                if event_type == "error":
                    yield sse_json_response({"type": "error", "error": data, "area": "thought"}, "error")
                    yield {"event": "end", "data": "[DONE]"}
                    return
                elif event_type in ["done", "end"]:
                    await save_and_check_done(event_type, full_response)
                    yield {"event": "end", "data": "[DONE]"}
                    return
                else:
                    if event_type == "content":
                        full_response += data
                        yield sse_json_response({"content": data})
                    elif event_type == "reasoning":
                        full_reasoning += data
                        yield sse_json_response({"reasoning": data})
                    else:
                        yield sse_json_response({event_type: data})

        except Exception as e:
            logger.error(f"Error in agent execution: {str(e)}")
            yield sse_json_response({"type": "error", "error": str(e), "area": "thought"}, "error")
            yield {"event": "end", "data": "[DONE]"}

    return EventSourceResponse(event_generator())


@router.post("")
async def chat(request: ChatRequest = Body(...)):
    logger.info("Received chat request")
    logger.debug(f"Request messages: {request.messages}")
    logger.debug(f"Request user_input: {request.user_input}")
    logger.debug(f"Request model: {request.model}")
    logger.debug(f"Request sessionId: {request.sessionId}")

    user_input = request.user_input
    session_id = request.sessionId

    existing_messages = await load_session_messages(session_id)

    user_message = ChatMessage(
        role="user",
        content=user_input
    )

    messages = await build_session_messages(session_id, user_input, existing_messages)

    logger.info(f"Using existing session context with {len(existing_messages)} messages") if existing_messages else logger.info(f"Creating new session context for sessionId: {session_id}")

    await save_session_message(session_id, "user", user_input)

    context = skill_state_manager.get_session(session_id)
    if context and context.state in [SkillState.AWAITING_CONFIRMATION.value, SkillState.PAUSED.value]:
        logger.info(f"Resuming skill execution for session {session_id}")
        skill_obj = skill_service.get_skill(context.skill_name)
        if skill_obj:
            messages_for_resume = await load_session_messages(session_id)
            return await handle_skill_resume(
                request, session_id, context, user_input, skill_obj, messages_for_resume
            )
        else:
            skill_state_manager.reset_session(session_id)

    skills_data = get_enabled_skills_data()

    logger.info(f"User request: {user_input[:100]}..." if len(user_input) > 100 else f"User request: {user_input}")

    task_analysis = await analyze_intent_with_state(user_input, skills_data if skills_data else None, session_id)
    logger.info(f"Task analysis result: {task_analysis}")

    if task_analysis.get("intent") == "skill" and task_analysis.get("matched_skill"):
        matched_skill_name = task_analysis["matched_skill"]
        logger.info(f"Matched skill: {matched_skill_name}")

        skill_obj = skill_service.get_skill(matched_skill_name)
        if skill_obj:
            return await handle_skill_execution(
                skill_obj, user_input, messages, session_id,
                request.model, request.temperature, request.max_tokens
            )
        else:
            logger.warning(f"Skill {matched_skill_name} not found, falling back to agentic flow")

    return await handle_agent_execution(
        messages, user_input, skills_data if skills_data else None, session_id,
        request.model, request.temperature, request.max_tokens, task_analysis
    )


@router.post("/resume")
async def resume_skill(request: ChatRequest = Body(...)):
    logger.info("Received skill resume request")
    session_id = request.sessionId
    user_input = request.user_input

    if not session_id:
        return {"error": "sessionId is required"}

    context = skill_state_manager.get_session(session_id)
    if not context or context.state not in [SkillState.AWAITING_CONFIRMATION.value, SkillState.PAUSED.value]:
        return {"error": "No paused skill found for this session"}

    skill_obj = skill_service.get_skill(context.skill_name)
    if not skill_obj:
        logger.error(f"Skill {context.skill_name} not found")
        return {"error": f"Skill {context.skill_name} not found"}

    messages = await load_session_messages(session_id)
    if not messages:
        messages = [ChatMessage(role="user", content=context.user_request)]

    return await handle_skill_resume(request, session_id, context, user_input, skill_obj, messages)


async def handle_skill_resume(
    request: ChatRequest,
    session_id: str,
    context,
    user_input: str,
    skill_obj,
    messages: List[ChatMessage]
):
    from app.services.skill_state_machine import skill_state_machine

    skill_state_machine.resume_from_confirmation(context)

    execution_context = {
        "messages": context.messages if hasattr(context, 'messages') else [],
        "last_response": context.last_response or "",
        "execution_step": context.execution_step or 0
    }

    async def event_generator():
        full_response = context.last_response or ""
        full_reasoning = ""

        async def save_and_check_done(event_type, resp_text):
            if session_id:
                await save_session_message(session_id, "assistant", resp_text, full_reasoning)
                logger.info(f"Saved session context for sessionId: {session_id}")

        try:
            async for chunk in skill_executor.execute(
                skill=skill_obj,
                user_request=context.user_request or "",
                conversation_history=messages,
                model=request.model,
                temperature=request.temperature,
                max_tokens=request.max_tokens,
                execution_context=execution_context,
                user_confirmation=user_input
            ):
                event_type = chunk.get("event")
                data = chunk.get("data")

                if event_type == "skill_paused":
                    paused_data = chunk.get("data", {})
                    logger.info(f"Updated skill paused state for session {session_id}")
                    continue

                if event_type == "error":
                    yield sse_json_response({"type": "error", "error": data, "area": "thought"}, "error")
                    yield {"event": "end", "data": "[DONE]"}
                    skill_state_manager.reset_session(session_id)
                    return
                elif event_type in ["done", "end"]:
                    logger.info(f"Model response: {full_response[:100]}..." if len(full_response) > 100 else f"Model response: {full_response}")
                    await save_and_check_done(event_type, full_response)
                    skill_state_manager.reset_session(session_id)
                    logger.info(f"Completed skill, saved session context for sessionId: {session_id}")
                    yield {"event": "end", "data": "[DONE]"}
                    return
                else:
                    if event_type == "content":
                        full_response += data
                        yield sse_json_response({"content": data})
                    elif event_type == "reasoning":
                        full_reasoning += data
                        yield sse_json_response({"reasoning": data})
                    else:
                        yield sse_json_response({event_type: data})

        except Exception as e:
            logger.error(f"Error resuming skill: {str(e)}")
            yield sse_json_response({"type": "error", "error": str(e), "area": "thought"}, "error")
            yield {"event": "end", "data": "[DONE]"}
            skill_state_manager.reset_session(session_id)

    return EventSourceResponse(event_generator())
