import json
from fastapi import APIRouter, Body
from typing import Optional, List
from sse_starlette.sse import EventSourceResponse
from app.core.logging import logger
from app.models.chat import ChatRequest, ChatMessage
from app.services.skill import skill_service
from app.services.llm import llm_service
from app.services.session_service import load_session_messages, save_session_message, build_session_messages

router = APIRouter(prefix="/chat", tags=["chat"])


def get_enabled_skills_data() -> List[dict]:
    enabled_skills = skill_service.get_skills()
    skills_data = []
    for s in enabled_skills:
        skill = skill_service.get_skill(s.name)
        if skill:
            skills_data.append({
                "name": s.name,
                "instructions": skill.instructions
            })
    return skills_data


@router.post("/simple")
async def chat_simple(request: ChatRequest = Body(...)):
    session_id = request.sessionId

    await save_session_message(session_id, "user", request.user_input)

    existing_messages = await load_session_messages(session_id)
    if existing_messages:
        messages = existing_messages + (request.messages or [])
        if len(messages) > 10:
            messages = messages[-10:]
        logger.info(f"Using existing session context with {len(existing_messages)} messages")
    else:
        messages = (request.messages or []).copy()
        logger.info(f"Creating new session context for sessionId: {session_id}")

    skills_data = get_enabled_skills_data()

    async def event_generator():
        full_response = ""

        async def save_and_check_done(event_type, resp_text):
            if session_id:
                await save_session_message(session_id, "assistant", resp_text)
                logger.info(f"Saved session context for sessionId: {session_id}")

        try:
            async for chunk in llm_service.stream_chat(
                messages=messages,
                model=request.model,
                temperature=request.temperature,
                max_tokens=request.max_tokens,
                sessionId=request.sessionId,
                task_type="simple"
            ):
                if "done" in chunk and chunk["done"]:
                    await save_and_check_done("done", full_response)
                    yield {"event": "end", "data": "[DONE]"}
                elif "error" in chunk:
                    yield {"data": json.dumps({"error": chunk["error"]})}
                else:
                    full_response += chunk["content"]
                    yield {"data": json.dumps({"content": chunk["content"]})}
        except Exception as e:
            logger.error(f"Error in chat_simple: {str(e)}")
            yield {"data": json.dumps({"error": str(e)})}
            yield {"event": "end", "data": "[DONE]"}

    return EventSourceResponse(event_generator())
