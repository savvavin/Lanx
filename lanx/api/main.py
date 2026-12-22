from fastapi import FastAPI, HTTPException
from uuid import UUID, uuid4

from lanx.api.schemas import ProblemCreate, ProblemResponse, SubmissionCreate, SubmissionAccepted


app = FastAPI(title='LANX')
problems: dict[UUID, ProblemResponse] = {}
submissions: dict[UUID, tuple[SubmissionCreate, SubmissionAccepted]] = {}


@app.get('/health')
def health() -> dict[str, str]:
    return {'status': 'ok'}


@app.post('/problems', response_model=ProblemResponse, status_code=201)
def create_problem(payload: ProblemCreate) -> ProblemResponse:
    problem = ProblemResponse(id=uuid4(), title=payload.title, statement=payload.statement)
    problems[problem.id] = problem
    return problem


@app.get('/problems/{problem_id}', response_model=ProblemResponse)
def get_problem(problem_id: UUID) -> ProblemResponse:
    problem = problems.get(problem_id)
    if problem is None:
        raise HTTPException(status_code=404, detail='Problem not found')
    return problem


@app.post('/submissions', response_model=SubmissionAccepted, status_code=202)
def create_submission(payload: SubmissionCreate) -> SubmissionAccepted:
    if payload.problem_id not in problems:
        raise HTTPException(status_code=404, detail='Problem not found')
    accepted = SubmissionAccepted(submission_id=uuid4(), judgement_id=uuid4())
    submissions[accepted.submission_id] = (payload, accepted)
    return accepted


@app.get('/submissions/{submission_id}', response_model=SubmissionAccepted)
def get_submission(submission_id: UUID) -> SubmissionAccepted:
    record = submissions.get(submission_id)
    if record is None:
        raise HTTPException(status_code=404, detail='Submission not found')
    _, accepted = record
    return accepted
