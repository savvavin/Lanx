from fastapi import FastAPI, HTTPException
from uuid import UUID, uuid4

from lanx.api.schemas import ProblemCreate, ProblemResponse


app = FastAPI(title='LANX')
problems: dict[UUID, ProblemResponse] = {}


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
