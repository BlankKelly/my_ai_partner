from typing import Dict, Optional
from app.services.skill_state_machine import SkillExecutionContext, skill_state_machine, SkillState
from app.core.logging import logger


class SkillStateManager:
    def __init__(self):
        self._sessions: Dict[str, SkillExecutionContext] = {}

    def create_session(self, session_id: str) -> SkillExecutionContext:
        if session_id not in self._sessions:
            self._sessions[session_id] = SkillExecutionContext(skill_name="", state=SkillState.IDLE)
            logger.info(f"Created skill state session for {session_id}")
        return self._sessions[session_id]

    def get_session(self, session_id: str) -> Optional[SkillExecutionContext]:
        return self._sessions.get(session_id)

    def has_active_skill(self, session_id: str) -> bool:
        context = self._sessions.get(session_id)
        if not context:
            return False
        return context.state in [SkillState.RUNNING, SkillState.AWAITING_CONFIRMATION, SkillState.PAUSED]

    def start_skill(self, session_id: str, skill_name: str, user_request: str) -> SkillExecutionContext:
        context = self.create_session(session_id)
        skill_state_machine.start_skill(context, skill_name, user_request)
        logger.info(f"Started skill {skill_name} for session {session_id}")
        return context

    def pause_for_confirmation(self, session_id: str) -> bool:
        context = self._sessions.get(session_id)
        if not context:
            return False
        result = skill_state_machine.pause_for_confirmation(context)
        if result:
            logger.info(f"Paused skill {context.skill_name} for confirmation in session {session_id}")
        return result

    def resume_from_confirmation(self, session_id: str) -> bool:
        context = self._sessions.get(session_id)
        if not context:
            return False
        result = skill_state_machine.resume_from_confirmation(context)
        if result:
            logger.info(f"Resumed skill {context.skill_name} from confirmation in session {session_id}")
        return result

    def complete_skill(self, session_id: str):
        context = self._sessions.get(session_id)
        if context:
            skill_state_machine.complete(context)
            logger.info(f"Completed skill {context.skill_name} in session {session_id}")

    def fail_skill(self, session_id: str):
        context = self._sessions.get(session_id)
        if context:
            skill_state_machine.fail(context)
            logger.info(f"Failed skill {context.skill_name} in session {session_id}")

    def reset_session(self, session_id: str):
        context = self._sessions.get(session_id)
        if context:
            skill_state_machine.reset(context)
            logger.info(f"Reset skill state for session {session_id}")

    def clear_session(self, session_id: str):
        if session_id in self._sessions:
            del self._sessions[session_id]
            logger.info(f"Cleared skill state session for {session_id}")

    def update_context(self, session_id: str, **kwargs):
        context = self._sessions.get(session_id)
        if context:
            for key, value in kwargs.items():
                if hasattr(context, key):
                    setattr(context, key, value)

    def get_context_snapshot(self, session_id: str) -> Optional[Dict]:
        context = self._sessions.get(session_id)
        if context:
            return {
                "skill_name": context.skill_name,
                "state": context.state.value,
                "execution_step": context.execution_step,
                "last_response": context.last_response,
                "user_request": context.user_request,
                "metadata": context.metadata
            }
        return None


skill_state_manager = SkillStateManager()