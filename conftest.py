import os

import pytest
import requests
import sqlite3

BASE_URL = "http://127.0.0.1:8000"

DB_PATH = os.path.join(os.path.dirname(__file__), "todo.db")

@pytest.fixture
def db_connection():
    conn = sqlite3.connect(DB_PATH)
    yield conn
    conn.close()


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
    ids = []

    def _create_todo(**kwargs):
        r = requests.post(
            BASE_URL + "/api/todos",
            headers=alice_headers,
            json=kwargs,
            timeout=5,
        )
        assert r.status_code == 201
        ids.append(r.json()["id"])
        return r.json()

    yield _create_todo

    for todid in ids:
        requests.delete(
            BASE_URL + "/api/todos/" + str(todid), headers=alice_headers, timeout=5,
        )


@pytest.fixture
def delete_all_todo(alice_headers, bob_headers):

    def _search_todo(login_headers):
        ids = []
        r = requests.get(
            BASE_URL + "/api/todos",
            headers=login_headers,
            params={"limit": 100},
            timeout=5,
        )
        assert r.status_code == 200
        for i in r.json()["items"]:
            ids.append(i["id"])
        return ids

    for todid in _search_todo(alice_headers):
        requests.delete(
            BASE_URL + "/api/todos/" + str(todid), headers=alice_headers, timeout=5,
        )

    for todid in _search_todo(bob_headers):
        requests.delete(
            BASE_URL + "/api/todos/" + str(todid), headers=bob_headers, timeout=5,
        )
