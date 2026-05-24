from pydantic import BaseModel, Field
from typing import Optional, Dict, Any


class Skill(BaseModel):
    name: str
    description: str
    instructions: str
    parameters: Optional[Dict[str, Any]] = None


class SkillInfo(BaseModel):
    name: str
    description: str
    enabled: bool = True


class SkillImportRequest(BaseModel):
    url: str
    name: Optional[str] = None


class SkillLocalRequest(BaseModel):
    name: str
    content: str
