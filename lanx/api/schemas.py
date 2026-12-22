from pydantic import BaseModel, ConfigDict, Field
from uuid import UUID
from typing import Literal

from lanx.domain.models import Verdict


class ProblemCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    title: str = Field(min_length=1, max_length=200)
    statement: str = Field(min_length=1)


class ProblemResponse(ProblemCreate):
    id: UUID
    status: Literal['draft'] = 'draft'


class SubmissionCreate(BaseModel):
    problem_id: UUID
    language: Literal['python']
    source_code: str = Field(min_length=1)


class SubmissionAccepted(BaseModel):
    submission_id: UUID
    judgement_id: UUID
    status: Literal['QUEUED'] = 'QUEUED'
    verdict: None = None


class SubmissionStatusResponse(BaseModel):
    submission_id: UUID
    judgement_id: UUID
    status: Literal['QUEUED', 'FINISHED']
    verdict: Verdict | None = None
