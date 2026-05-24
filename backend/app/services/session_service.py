from typing import List, Optional, Dict, Any
from app.models.chat import ChatMessage
from app.database import get_conversation_history, save_message


MAX_MESSAGES = 10


async def load_session_messages(session_id: str) -> List[ChatMessage]:
    if not session_id:
        return []
    history = await get_conversation_history(session_id, limit=MAX_MESSAGES)
    messages = []
    for h in history:
        message = ChatMessage(role=h["role"], content=h["content"])
        if h.get("reasoning_content"):
            message.reasoning_content = h["reasoning_content"]
        messages.append(message)
    return messages


async def save_session_message(session_id: str, role: str, content: str, reasoning_content: Optional[str] = None):
    if session_id:
        await save_message(session_id, role, content, reasoning_content)


async def build_session_messages(
    session_id: str,
    user_input: str,
    existing_messages: Optional[List[ChatMessage]] = None
) -> List[ChatMessage]:
    user_message = ChatMessage(
        role="user",
        content=user_input
    )

    if existing_messages:
        messages = existing_messages + [user_message]
        if len(messages) > MAX_MESSAGES:
            messages = messages[-MAX_MESSAGES:]
    else:
        messages = [user_message]

    return messages
