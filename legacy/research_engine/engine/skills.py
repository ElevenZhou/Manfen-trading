"""Allowlisted local research skills. Manifest metadata never expands runtime permissions."""
from pathlib import Path
import json
from .evidence import digest
from pydantic import BaseModel, ConfigDict, Field

ALLOWED={"mock.read","compute.ratios","compute.ev","compute.wacc","compute.dcf","compute.comps","render.markdown"}

class Skill(BaseModel):
    model_config=ConfigDict(extra="forbid")
    id:str
    version:str
    role:str
    input:list[str]
    output:list[str]
    allowed_tools:list[str]
    max_cost_usd:float=Field(ge=0)
    timeout_seconds:int=Field(gt=0)
    acceptance:str

class SkillRegistry:
    def __init__(self,path:Path):
        raw=json.loads(path.read_text(encoding="utf-8"))
        self.entries={}
        for row in raw:
            skill=Skill.model_validate(row)
            if skill.id in self.entries or not set(skill.allowed_tools)<=ALLOWED or skill.max_cost_usd!=0:
                raise ValueError("Skill registry denied")
            self.entries[skill.id]=skill
        self.hash=digest(raw)
    def authorize(self,skill_id,role,tools=()):
        skill=self.entries.get(skill_id)
        if not skill or role not in skill.role.split(",") or not set(tools)<=set(skill.allowed_tools):
            raise ValueError("Skill execution denied")
        return skill
    def versions(self):
        return {key:s.version for key,s in self.entries.items()}
