from fastapi.testclient import TestClient

from lanx.api.main import app


def test_create_and_get_problem():
    with TestClient(app) as client:
        created = client.post('/problems', json={'title': 'Сложение', 'statement': 'Сложите два числа.'})
        assert created.status_code == 201
        data = created.json()
        assert data['title'] == 'Сложение'
        assert data['statement'] == 'Сложите два числа.'
        assert data['status'] == 'draft'
        problem_id = data['id']
        fetched = client.get(f'/problems/{problem_id}')
        assert fetched.status_code == 200
        assert fetched.json() == data


def test_get_missing_problem_returns_404():
    with TestClient(app) as client:
        problem_id = '00000000-0000-4000-8000-000000000000'
        response = client.get(f'/problems/{problem_id}')
        assert response.status_code == 404
        assert response.json() == {'detail': 'Problem not found'}


def test_create_problem_rejects_blank_title():
    with TestClient(app) as client:
        response = client.post('/problems', json={'title': '   ', 'statement': 'Сложите два числа.'})
        assert response.status_code == 422
        errors = response.json()['detail']
        assert errors[0]['loc'] == ['body', 'title']
