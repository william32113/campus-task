import time

import pytest

from app.geolocation import LOCATIONS, distance_meters
from test_workflow import register, task_body


def test_distance_in_meters():
    assert distance_meters(25, 121, 25, 121) == 0
    assert distance_meters(0, 0, 0, 1) == pytest.approx(111195, abs=1)
    assert distance_meters(0, 0, 0, 180) == pytest.approx(20015087, abs=1)


def test_physical_check_in_validation_and_record(client):
    owner = register(client, 'gps_owner')
    worker = register(client, 'gps_worker')
    task = client.post('/tasks', headers=owner, json=task_body()).json()
    assert task['checkInRule']['required'] is True
    assert task['checkInRule']['radiusMeters'] == 150
    assignment = client.post(f"/tasks/{task['id']}/accept", headers=worker).json()
    url = f"/assignments/{assignment['id']}/start"
    latitude, longitude, _ = LOCATIONS['國璽樓']
    position = {'latitude': latitude, 'longitude': longitude, 'accuracy': 10, 'capturedAt': time.time()}
    assert client.post(url, headers=owner, json=position).status_code == 403
    assert client.post(url, headers=worker).status_code == 422
    for change in [
        {'latitude': 24}, {'accuracy': 101}, {'accuracy': -1},
        {'latitude': 91}, {'longitude': 181}, {'latitude': True},
        {'latitude': 'NaN'}, {'capturedAt': time.time() - 121},
        {'capturedAt': time.time() + 60}, {'method': 'online'},
    ]:
        response = client.post(url, headers=worker, json={**position, **change})
        assert response.status_code == 422, response.text
    unchanged = client.get('/me/assignments', headers=worker).json()[0]
    assert unchanged['status'] == '待執行'
    assert unchanged['startedAt'] is None
    assert unchanged['checkIn'] is None
    success = client.post(url, headers=worker, json=position)
    assert success.status_code == 200, success.text
    record = success.json()
    assert record['status'] == '執行中'
    assert record['checkIn'] == {'method': 'geolocation', 'distanceMeters': 0, 'accuracyMeters': 10}
    assert 'latitude' not in str(record['checkIn'])
    assert client.post(url, headers=worker, json=position).status_code == 409
    assert client.get('/me/applicants', headers=owner).json()[0]['checkIn'] == record['checkIn']
    assert client.post('/tasks', headers=owner, json=task_body(location='不存在的地點')).status_code == 422


def test_online_task_needs_no_position(client):
    owner = register(client, 'online_owner')
    worker = register(client, 'online_worker')
    task = client.post('/tasks', headers=owner, json=task_body(location='線上任務')).json()
    assert task['checkInRule']['required'] is False
    assignment = client.post(f"/tasks/{task['id']}/accept", headers=worker).json()
    response = client.post(f"/assignments/{assignment['id']}/start", headers=worker)
    assert response.status_code == 200
    assert response.json()['checkIn'] == {'method': 'online', 'distanceMeters': None, 'accuracyMeters': None}
