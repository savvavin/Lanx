from pydantic import BaseModel, ConfigDict, Field
from uuid import UUID
from typing import Literal


class ProblemCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    title: str = Field(min_length=1, max_length=200)
    statement: str = Field(min_length=1)


class ProblemResponse(ProblemCreate):
    id: UUID
    status: Literal['draft'] = 'draft'
