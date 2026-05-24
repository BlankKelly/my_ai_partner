from enum import Enum
from typing import Optional, List, Dict, Any, AnyStr
from pydantic import BaseModel, Field
from app.models.chat import ChatMessage


class SkillState(str, Enum):
    IDLE = "idle"
    RUNNING = "running"
    AWAITING_CONFIRMATION = "awaiting_confirmation"
    PAUSED = "paused"
    COMPLETED = "completed"
    FAILED = "failed"


class Command(BaseModel):
    name: str
    args: Dict[str, Any] = Field(default_factory=dict)


class SkillExecutionContext(BaseModel):
    skill_name: str
    state: SkillState = SkillState.IDLE
    messages: List[ChatMessage] = Field(default_factory=list)
    last_response: str = ""
    pending_commands: List[Command] = Field(default_factory=list)
    execution_step: int = 0
    user_request: str = ""
    metadata: Dict[str, Any] = Field(default_factory=dict)

    class Config:
        arbitrary_types_allowed = True


class SkillStateMachine:
    def __init__(self):
        self._state_transitions = {
            SkillState.IDLE: [SkillState.RUNNING],
            SkillState.RUNNING: [SkillState.AWAITING_CONFIRMATION, SkillState.COMPLETED, SkillState.FAILED],
            SkillState.AWAITING_CONFIRMATION: [SkillState.RUNNING, SkillState.PAUSED],
            SkillState.PAUSED: [SkillState.RUNNING, SkillState.IDLE],
            SkillState.COMPLETED: [SkillState.IDLE],
            SkillState.FAILED: [SkillState.IDLE],
        }

    def can_transition(self, current_state: SkillState, target_state: SkillState) -> bool:
        if current_state not in self._state_transitions:
            return False
        return target_state in self._state_transitions[current_state]

    def transition(self, context: SkillExecutionContext, target_state: SkillState) -> bool:
        if not self.can_transition(context.state, target_state):
            return False
        context.state = target_state
        return True

    def start_skill(self, context: SkillExecutionContext, skill_name: str, user_request: str):
        context.skill_name = skill_name
        context.user_request = user_request
        context.state = SkillState.RUNNING
        context.execution_step = 0
        context.last_response = ""
        context.pending_commands = []
        context.messages = []

    def pause_for_confirmation(self, context: SkillExecutionContext):
        if context.state == SkillState.RUNNING:
            context.state = SkillState.AWAITING_CONFIRMATION
            return True
        return False

    def resume_from_confirmation(self, context: SkillExecutionContext):
        if context.state == SkillState.AWAITING_CONFIRMATION:
            context.state = SkillState.RUNNING
            return True
        return False

    def pause(self, context: SkillExecutionContext):
        if context.state == SkillState.AWAITING_CONFIRMATION:
            context.state = SkillState.PAUSED
            return True
        return False

    def complete(self, context: SkillExecutionContext):
        context.state = SkillState.COMPLETED

    def fail(self, context: SkillExecutionContext):
        context.state = SkillState.FAILED

    def reset(self, context: SkillExecutionContext):
        context.state = SkillState.IDLE
        context.skill_name = ""
        context.user_request = ""
        context.execution_step = 0
        context.last_response = ""
        context.pending_commands = []


skill_state_machine = SkillStateMachine()