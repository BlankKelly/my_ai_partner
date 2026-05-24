import os
import yaml
import httpx
from typing import Optional, List
from pathlib import Path
from app.core.config import settings
from app.models.skill import Skill, SkillInfo


class SkillService:
    def __init__(self):
        self.skills_dir = Path(settings.SKILLS_DIR)
        self.skills_dir.mkdir(parents=True, exist_ok=True)

    def _parse_skill_md(self, content: str) -> Optional[Skill]:
        if "---" not in content:
            return None

        parts = content.split("---", 2)
        if len(parts) < 3:
            return None

        frontmatter = parts[1].strip()
        markdown_content = parts[2].strip()

        try:
            meta = yaml.safe_load(frontmatter)
            if not meta or "name" not in meta or "description" not in meta:
                return None

            return Skill(
                name=meta["name"],
                description=meta["description"],
                instructions=markdown_content,
                parameters=meta.get("parameters")
            )
        except yaml.YAMLError:
            return None

    def _get_skill_path(self, name: str) -> Path:
        return self.skills_dir / name / "SKILL.md"

    def get_skills(self) -> List[SkillInfo]:
        skills = []
        if not self.skills_dir.exists():
            return skills

        for skill_dir in self.skills_dir.iterdir():
            if skill_dir.is_dir():
                skill_md = skill_dir / "SKILL.md"
                if skill_md.exists():
                    content = skill_md.read_text(encoding="utf-8")
                    skill = self._parse_skill_md(content)
                    if skill:
                        skills.append(SkillInfo(
                            name=skill.name,
                            description=skill.description,
                            enabled=True
                        ))
        return skills

    def get_skill(self, name: str) -> Optional[Skill]:
        skill_path = self._get_skill_path(name)
        if not skill_path.exists():
            return None

        content = skill_path.read_text(encoding="utf-8")
        return self._parse_skill_md(content)

    async def import_from_url(self, url: str, name: Optional[str] = None) -> SkillInfo:
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.get(url)
            response.raise_for_status()

        content = response.text
        skill = self._parse_skill_md(content)
        if not skill:
            raise ValueError("Invalid skill format: missing frontmatter or name/description")

        skill_name = name or skill.name
        skill_dir = self.skills_dir / skill_name
        skill_dir.mkdir(parents=True, exist_ok=True)

        skill_path = skill_dir / "SKILL.md"
        skill_path.write_text(content, encoding="utf-8")

        return SkillInfo(name=skill_name, description=skill.description, enabled=True)

    def add_local(self, name: str, content: str) -> SkillInfo:
        skill = self._parse_skill_md(content)
        if not skill:
            raise ValueError("Invalid skill format: missing frontmatter or name/description")

        skill_name = name or skill.name
        skill_dir = self.skills_dir / skill_name
        skill_dir.mkdir(parents=True, exist_ok=True)

        skill_path = skill_dir / "SKILL.md"
        skill_path.write_text(content, encoding="utf-8")

        return SkillInfo(name=skill_name, description=skill.description, enabled=True)

    def delete_skill(self, name: str) -> bool:
        skill_path = self._get_skill_path(name)
        if not skill_path.exists():
            return False

        import shutil
        shutil.rmtree(skill_path.parent)
        return True


skill_service = SkillService()
