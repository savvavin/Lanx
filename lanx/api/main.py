from fastapi import FastAPI, HTTPException, BackgroundTasks
from uuid import UUID, uuid4

from lanx.api.schemas import ProblemCreate, ProblemResponse, SubmissionCreate, SubmissionAccepted, SubmissionStatusResponse
from lanx.domain.models import Verdict


app = FastAPI(title='LANX')
problems: dict[UUID, ProblemResponse] = {}
submissions: dict[UUID, tuple[SubmissionCreate, SubmissionStatusResponse]] = {}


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


def finish_mock_submission(submission_id: UUID) -> None:
    record = submissions.get(submission_id)
    if record is None:
        return
    payload, current_status = record
    finished = SubmissionStatusResponse(submission_id=current_status.submission_id, judgement_id=current_status.judgement_id, status='FINISHED', verdict=Verdict.OK)
    submissions[submission_id] = (payload, finished)


@app.post('/submissions', response_model=SubmissionAccepted, status_code=202)
def create_submission(payload: SubmissionCreate, background_tasks: BackgroundTasks) -> SubmissionAccepted:
    if payload.problem_id not in problems:
        raise HTTPException(status_code=404, detail='Problem not found')
    accepted = SubmissionAccepted(submission_id=uuid4(), judgement_id=uuid4())
    current_status = SubmissionStatusResponse(submission_id=accepted.submission_id, judgement_id=accepted.judgement_id, status='QUEUED')
    submissions[accepted.submission_id] = (payload, current_status)
    background_tasks.add_task(finish_mock_submission, accepted.submission_id)
    return accepted


@app.get('/submissions/{submission_id}', response_model=SubmissionStatusResponse)
def get_submission(submission_id: UUID) -> SubmissionStatusResponse:
    record = submissions.get(submission_id)
    if record is None:
        raise HTTPException(status_code=404, detail='Submission not found')
    _, current_status = record
    return current_status
