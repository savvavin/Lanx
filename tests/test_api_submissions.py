from fastapi.testclient import TestClient

from lanx.api.main import app


def test_create_and_get_submission():
    with TestClient(app) as client:
        problem = client.post('/problems', json={'title': 'Сложение', 'statement': 'Сложите два числа.'})
        assert problem.status_code == 201
        problem_id = problem.json()['id']
        created = client.post('/submissions', json={'problem_id': problem_id, 'language': 'python', 'source_code': 'print(5)\n'})
        assert created.status_code == 202
        data = created.json()
        assert data['status'] == 'QUEUED'
        assert data['verdict'] is None
        submission_id = data['submission_id']
        response = client.get(f'/submissions/{submission_id}')
        assert response.status_code == 200
        result = response.json()
        assert result['submission_id'] == data['submission_id']
        assert result['judgement_id'] == data['judgement_id']
        assert result['status'] == 'FINISHED'
        assert result['verdict'] == 'OK'


def test_create_submission_for_missing_problem_returns_404():
    with TestClient(app) as client:
        response = client.post('/submissions', json={'problem_id': '00000000-0000-4000-8000-000000000000', 'language': 'python', 'source_code': 'print(5)\n'})
        assert response.status_code == 404
        assert response.json() == {'detail': 'Problem not found'}
