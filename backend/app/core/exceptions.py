class AppException(Exception):
    def __init__(self, message: str, code: str = "APP_ERROR"):
        self.message = message
        self.code = code
        super().__init__(self.message)


class SkillNotFoundError(AppException):
    def __init__(self, skill_name: str):
        super().__init__(
            message=f"Skill '{skill_name}' not found",
            code="SKILL_NOT_FOUND"
        )


class SessionNotFoundError(AppException):
    def __init__(self, session_id: str):
        super().__init__(
            message=f"Session '{session_id}' not found",
            code="SESSION_NOT_FOUND"
        )


class SkillExecutionError(AppException):
    def __init__(self, skill_name: str, reason: str):
        super().__init__(
            message=f"Error executing skill '{skill_name}': {reason}",
            code="SKILL_EXECUTION_ERROR"
        )


class LLMServiceError(AppException):
    def __init__(self, reason: str):
        super().__init__(
            message=f"LLM service error: {reason}",
            code="LLM_SERVICE_ERROR"
        )


class DatabaseError(AppException):
    def __init__(self, reason: str):
        super().__init__(
            message=f"Database error: {reason}",
            code="DATABASE_ERROR"
        )


class InvalidRequestError(AppException):
    def __init__(self, reason: str):
        super().__init__(
            message=f"Invalid request: {reason}",
            code="INVALID_REQUEST"
        )
