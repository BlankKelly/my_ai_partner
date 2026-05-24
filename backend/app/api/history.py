from fastapi import APIRouter, Query
from typing import List, Dict, Any
from app.core.logging import logger
from app.database import get_conversation_history, delete_conversation_history, get_sessions

router = APIRouter(prefix="/chat/history", tags=["chat history"])


@router.get("/sessions")
async def get_sessions_endpoint(
    limit: int = Query(10, ge=1, le=100, description="每页数量"),
    offset: int = Query(0, ge=0, description="偏移量")
) -> Dict[str, Any]:
    """获取会话列表"""
    try:
        result = await get_sessions(limit=limit, offset=offset)
        return result
    except Exception as e:
        logger.error(f"Error getting sessions: {str(e)}")
        return {"error": str(e)}


@router.get("/{session_id}")
async def get_session_history(session_id: str) -> Dict[str, Any]:
    """获取指定会话的历史消息"""
    try:
        messages = await get_conversation_history(session_id)
        return {
            "session_id": session_id,
            "messages": messages
        }
    except Exception as e:
        logger.error(f"Error getting session history: {str(e)}")
        return {"error": str(e)}


@router.delete("/{session_id}")
async def delete_session_history(session_id: str) -> Dict[str, Any]:
    """删除指定会话的历史"""
    try:
        await delete_conversation_history(session_id)
        return {"message": "Session history deleted successfully"}
    except Exception as e:
        logger.error(f"Error deleting session history: {str(e)}")
        return {"error": str(e)}
