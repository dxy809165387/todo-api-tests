import pytest
import requests

BASE_URL = "http://127.0.0.1:8000"


@pytest.fixture
def alice_headers():
    r = requests.post(
        BASE_URL + "/api/auth/login",
        json={"username": "alice", "password": "password123"},
        timeout=5,
    )
    assert r.status_code == 200
    return {"Authorization": "Bearer " + r.json()["token"]}

@pytest.fixture
def bob_headers():
    r = requests.post(
        BASE_URL + "/api/auth/login",
        json={"username": "bob", "password": "password456"},
        timeout=5,
    )
    assert r.status_code == 200
    return {"Authorization": "Bearer " + r.json()["token"]}

@pytest.fixture
def create_todo(alice_headers):
    ids=[]

    def _create_todo(title):
        r = requests.post(
            BASE_URL + "/api/todos",
            headers=alice_headers,
            json={
                "title": title,
            },
            timeout=5,
        )
        assert r.status_code == 201
        ids.append(r.json()["id"])
        return r.json()

    yield _create_todo

    for todid in ids:
        requests.delete(
            BASE_URL + "/api/todos/" + str(todid), headers=alice_headers,timeout=5
        )