from typing import List, Optional, Dict, Any
from sqlalchemy import select, delete, distinct, func
from sqlalchemy.ext.asyncio import AsyncSession
from app.database.models import Conversation
from app.database.connection import AsyncSessionLocal


async def save_message(session_id: str, role: str, content: str, reasoning_content: Optional[str] = None) -> Optional[Conversation]:
    async with AsyncSessionLocal() as session:
        async with session.begin():
            conversation = Conversation(
                session_id=session_id,
                role=role,
                content=content,
                reasoning_content=reasoning_content
            )
            session.add(conversation)
            await session.flush()
            await session.commit()
            return conversation


async def get_conversation_history(session_id: str, limit: int = 10) -> List[Dict[str, Any]]:
    async with AsyncSessionLocal() as session:
        async with session.begin():
            stmt = select(Conversation).where(
                Conversation.session_id == session_id
            ).order_by(Conversation.created_at.desc()).limit(limit)
            result = await session.execute(stmt)
            conversations = result.scalars().all()
            return [conv.to_dict() for conv in reversed(conversations)]


async def save_messages_batch(session_id: str, messages: List[Dict[str, Any]]) -> None:
    async with AsyncSessionLocal() as session:
        async with session.begin():
            for msg in messages:
                conversation = Conversation(
                    session_id=session_id,
                    role=msg.get("role", "user"),
                    content=msg.get("content", ""),
                    reasoning_content=msg.get("reasoning_content", None)
                )
                session.add(conversation)
            await session.commit()


async def delete_conversation_history(session_id: str) -> None:
    async with AsyncSessionLocal() as session:
        async with session.begin():
            stmt = delete(Conversation).where(Conversation.session_id == session_id)
            await session.execute(stmt)
            await session.commit()


async def get_sessions(limit: int = 10, offset: int = 0) -> Dict[str, Any]:
    async with AsyncSessionLocal() as session:
        async with session.begin():
            sessions_stmt = select(
                Conversation.session_id,
                func.max(Conversation.created_at).label('last_activity'),
                func.count(Conversation.id).label('message_count'),
                func.min(Conversation.id).label('first_msg_id')
            ).group_by(
                Conversation.session_id
            ).order_by(
                func.max(Conversation.created_at).desc()
            ).limit(limit).offset(offset)

            result = await session.execute(sessions_stmt)
            rows = result.all()

            sessions = []
            for row in rows:
                session_id = row.session_id
                last_activity = row.last_activity
                message_count = row.message_count
                first_msg_id = row.first_msg_id

                first_msg_stmt = select(Conversation.content).where(
                    Conversation.id == first_msg_id
                )
                first_msg_result = await session.execute(first_msg_stmt)
                first_msg_content = first_msg_result.scalar()

                title = (first_msg_content[:50] + "...") if first_msg_content else "Untitled"

                messages_stmt = select(Conversation).where(
                    Conversation.session_id == session_id
                ).order_by(Conversation.created_at.asc())
                messages_result = await session.execute(messages_stmt)
                session_messages = messages_result.scalars().all()

                messages = [
                    {"role": msg.role, "content": msg.content}
                    for msg in session_messages
                ]

                sessions.append({
                    "id": session_id,
                    "title": title,
                    "timestamp": last_activity.timestamp() if last_activity else 0,
                    "messages": messages
                })

            count_stmt = select(func.count(distinct(Conversation.session_id)))
            count_result = await session.execute(count_stmt)
            total = count_result.scalar() or 0

            return {
                "sessions": sessions,
                "total": total,
                "limit": limit,
                "offset": offset
            }
