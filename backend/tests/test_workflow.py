from concurrent.futures import ThreadPoolExecutor
from datetime import date
import time

from app.geolocation import LOCATIONS


def register(client, username):
    response = client.post('/auth/register', json={'username': username, 'password': 'test-password-123', 'name': username})
    assert response.status_code == 201, response.text
    return {'Authorization': 'Bearer ' + response.json()['token']}


def task_body(**overrides):
    return {
        'title': '測試活動支援', 'category': '活動支援', 'description': '協助來賓報到並在活動結束後復原場地。',
        'location': '國璽樓', 'date': date.today().isoformat(), 'time': '13:00–16:00',
        'duration': 3, 'reward': 600, 'total': 1, 'service': True, 'urgent': False,
        **overrides,
    }


def test_complete_two_account_workflow_and_permissions(client):
    owner = register(client, 'owner')
    worker = register(client, 'worker')
    stranger = register(client, 'stranger')
    published = client.post('/tasks', headers=owner, json=task_body())
    assert published.status_code == 201
    task_id = published.json()['id']
    assert client.post(f'/tasks/{task_id}/accept', headers=owner).status_code == 403
    accepted = client.post(f'/tasks/{task_id}/accept', headers=worker)
    assert accepted.status_code == 201
    assignment_id = accepted.json()['id']
    assert client.post(f'/tasks/{task_id}/accept', headers=worker).status_code == 409
    assert client.post(f'/tasks/{task_id}/accept', headers=stranger).status_code == 409
    assert client.post(f'/assignments/{assignment_id}/start', headers=stranger).status_code == 403
    assert client.post(f'/assignments/{assignment_id}/submit', headers=worker, json={'text': '已完成'}).status_code == 409
    latitude, longitude, _ = LOCATIONS['國璽樓']
    assert client.post(f'/assignments/{assignment_id}/start', headers=worker, json={
        'latitude': latitude, 'longitude': longitude, 'accuracy': 10, 'capturedAt': time.time(),
    }).status_code == 200
    assert client.post(f'/assignments/{assignment_id}/submit', headers=worker, json={'text': '報到與場地復原已完成。'}).status_code == 200
    assert client.post(f'/assignments/{assignment_id}/approve', headers=worker).status_code == 403
    assert client.post(f'/assignments/{assignment_id}/reviews', headers=worker, json={'rating': 5}).status_code == 409
    applicants = client.get('/me/applicants', headers=owner).json()
    assert applicants[0]['submission'] == '報到與場地復原已完成。'
    assert client.post(f'/assignments/{assignment_id}/approve', headers=owner).status_code == 200
    assert client.post(f'/assignments/{assignment_id}/reviews', headers=owner, json={'rating': 4}).status_code == 201
    finished = client.post(f'/assignments/{assignment_id}/reviews', headers=worker, json={'rating': 5})
    assert finished.status_code == 201
    assert finished.json()['status'] == '已完成'
    assert finished.json()['rating'] == 5
    assert finished.json()['ownerRating'] == 4
    assert client.post(f'/assignments/{assignment_id}/reviews', headers=worker, json={'rating': 5}).status_code == 409
    records = client.get('/me/assignments', headers=worker).json()
    assert records[0]['task']['duration'] == 3
    assert records[0]['task']['reward'] == 600
    assert client.get('/me/assignments', headers=stranger).json() == []
    assert client.get('/me/applicants', headers=stranger).json() == []


def test_login_logout_and_validation(client):
    headers = register(client, 'student')
    assert client.post('/auth/register', json={'username': 'student', 'name': '同學', 'password': 'test-password-123'}).status_code == 409
    bad = client.post('/auth/login', json={'username': 'student', 'password': 'wrong-password'})
    assert bad.status_code == 401
    login = client.post('/auth/login', json={'username': 'STUDENT', 'password': 'test-password-123'})
    assert login.status_code == 200
    assert client.get('/me', headers=headers).status_code == 200
    assert client.post('/auth/logout', headers=headers).status_code == 204
    assert client.get('/me', headers=headers).status_code == 401
    assert client.post('/tasks', json=task_body()).status_code == 401
    valid = {'Authorization': 'Bearer ' + login.json()['token']}
    assert client.post('/tasks', headers=valid, json=task_body(reward=-1)).status_code == 422
    assert client.post('/tasks', headers=valid, json=task_body(total=0)).status_code == 422
    assert client.post('/tasks', headers=valid, json=task_body(owner_id=999)).status_code == 422
    invalid_password = 'short'
    error = client.post('/auth/login', json={'username': 'student', 'password': invalid_password})
    assert error.status_code == 422
    assert invalid_password not in error.text


def test_last_slot_is_atomic(client):
    owner = register(client, 'owner')
    workers = [register(client, 'worker_a'), register(client, 'worker_b')]
    task_id = client.post('/tasks', headers=owner, json=task_body()).json()['id']
    with ThreadPoolExecutor(max_workers=2) as pool:
        responses = list(pool.map(lambda headers: client.post(f'/tasks/{task_id}/accept', headers=headers), workers))
    assert sorted(response.status_code for response in responses) == [201, 409]
    assert client.get('/tasks').json()[0]['joined'] == 1


def test_cors_and_rate_limit(client):
    origin = 'https://william32113.github.io'
    response = client.options('/tasks', headers={'Origin': origin, 'Access-Control-Request-Method': 'POST', 'Access-Control-Request-Headers': 'authorization,content-type'})
    assert response.status_code == 200
    assert response.headers['access-control-allow-origin'] == origin
    blocked = client.options('/tasks', headers={'Origin': 'https://unrelated.example', 'Access-Control-Request-Method': 'POST'})
    assert blocked.status_code == 400
    for _ in range(20):
        assert client.post('/auth/login', json={'username': 'unknown', 'password': 'test-password-123'}).status_code == 401
    assert client.post('/auth/login', json={'username': 'unknown', 'password': 'test-password-123'}).status_code == 429
