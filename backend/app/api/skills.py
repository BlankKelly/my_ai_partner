from fastapi import APIRouter, Depends
from typing import List
from app.models.skill import SkillInfo, SkillImportRequest, SkillLocalRequest
from app.services.skill import skill_service

router = APIRouter(prefix="/skills", tags=["skills"])


@router.get("", response_model=List[SkillInfo])
async def get_skills():
    return skill_service.get_skills()


@router.post("/import", response_model=SkillInfo)
async def import_skill(request: SkillImportRequest):
    return await skill_service.import_from_url(request.url, request.name)


@router.post("/local", response_model=SkillInfo)
async def add_local_skill(request: SkillLocalRequest):
    return skill_service.add_local(request.name, request.content)


@router.delete("/{name}")
async def delete_skill(name: str):
    success = skill_service.delete_skill(name)
    return {"success": success}
