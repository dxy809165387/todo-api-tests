import requests
import pytest

BASE_URL = "http://127.0.0.1:8000"


def test_health():
    r = requests.get(BASE_URL + "/api/health", timeout=5)
    assert r.status_code == 200
    assert r.json() == {"status": "ok"}


def test_login():
    r = requests.post(
        BASE_URL + "/api/auth/login",
        json={"username": "alice", "password": "password123"},
        timeout=5,
    )
    assert r.status_code == 200
    assert isinstance(r.json().get("token"), str) and r.json()["token"]
    assert r.json().get("user") == {"id": 1, "username": "alice"}


def test_login_wrong_password_returns_401():
    r = requests.post(
        BASE_URL + "/api/auth/login",
        json={"username": "alice", "password": "password"},
        timeout=5,
    )
    assert r.status_code == 401


def test_login_missing_password_returns_400():
    r = requests.post(
        BASE_URL + "/api/auth/login",
        json={"username": "alice"},
        timeout=5,
    )
    assert r.status_code == 400


def test_create_todo_no_token_returns_401():
    r = requests.post(
        BASE_URL + "/api/todos",
        json={
            "title": "test1111",
            "priority": "high",
        },
        timeout=5,
    )
    assert r.status_code == 401


def test_create_todo_50_title_success(create_todo):
    r = create_todo(title="a" * 50)
    assert r.get("completed") is False
    assert r.get("priority") == 'medium'

@pytest.mark.xfail(
    reason="BUG D1: 51 字符标题应返回 400，实际返回 201",
    strict=True,
)
def test_create_todo_51_title_returns_400(alice_headers):
    r = requests.post(
        BASE_URL + "/api/todos",
        headers=alice_headers,
        json={
            "title": "a" * 51,
        },
        timeout=5,
    )
    assert r.status_code == 400

@pytest.mark.xfail(
    reason="BUG D2: 空白标题应返回 400，实际返回 201",
    strict=True,
)
def test_create_todo_whitespace_title_returns_400(alice_headers):
    r = requests.post(
        BASE_URL + "/api/todos",
        headers=alice_headers,
        json={"title": "   "},
        timeout=5,
    )
    assert r.status_code == 400

def test_create_todo_0_title_returns_400(alice_headers):
    r = requests.post(
        BASE_URL + "/api/todos",
        headers=alice_headers,
        json={
            "title": "",
        },
        timeout=5,

    )
    assert r.status_code == 400

@pytest.mark.xfail(
    reason="BUG D3: 查询未完成的todo应只返回未完成的todo，实际返回包含了已完成todo",
    strict=True,
)
def test_search_todo_false_completed(alice_headers, create_todo):

    finished = create_todo(title="finished")
    unfinished = create_todo(title="unfinished")

    r = requests.put(
        BASE_URL + "/api/todos/{}".format(finished.get("id")),
        headers=alice_headers, timeout=5, json={"completed": True})
    assert r.status_code == 200

    r = requests.get(
        BASE_URL + "/api/todos",
        headers=alice_headers,
        params={
            "completed": "false",
        },
        timeout=5,
    )

    assert r.status_code == 200
    rsp_ids = []
    for i in r.json().get("items"):
        rsp_ids.append(i["id"])
    assert finished.get("id") not in rsp_ids
    assert unfinished.get("id") in rsp_ids

@pytest.mark.xfail(
    reason="BUG D4: 查询todo 传入completed为maybe 应返回400，实际返回200",
    strict=True,
)
def test_search_todo_maybe_completed_returns_400(alice_headers):
    r = requests.get(
        BASE_URL + "/api/todos",
        headers=alice_headers,
        params={
            "completed": "maybe",
        },
        timeout=5,

    )

    assert r.status_code == 400

@pytest.mark.xfail(
    reason="BUG D5: 查询todo 传入limit为0 应返回400，实际返回200",
    strict=True,
)
def test_search_todo_0_limit_returns_400(alice_headers):
    r = requests.get(
        BASE_URL + "/api/todos",
        headers=alice_headers,
        params={
            "limit": "0",
        },
        timeout=5,

    )

    assert r.status_code == 400

@pytest.mark.xfail(
    reason="BUG D6: bob查询alice的todo 应返回404，实际返回200",
    strict=True,
)
def test_bob_read_alice_todo_returns_404(alice_headers, bob_headers, create_todo):

    alice_todo = create_todo(title="alice_todo")

    r_bob = requests.get(
        BASE_URL + "/api/todos/{}".format(alice_todo.get("id")),
        headers=bob_headers,
    )

    assert r_bob.status_code == 404


@pytest.mark.xfail(
    reason="BUG D7: alice删除不存在的todo 应返回404，实际返回204",
    strict=True,
)
def test_delete_nonexistent_todo_returns_404(alice_headers):
    nonexistent_todo = 999999

    # 先验证alice下不存在该todo
    r = requests.get(
        BASE_URL + "/api/todos/{}".format(nonexistent_todo),
        headers=alice_headers,
        timeout=5,
    )
    assert r.status_code == 404
    assert r.json().get("error") == "todo_not_found"

    r = requests.delete(
        BASE_URL + "/api/todos/{}".format(nonexistent_todo),
        headers=alice_headers,
        timeout=5,
    )
    assert r.status_code == 404

@pytest.mark.xfail(
    reason="BUG D8: 修改todo的priority为非法值 应返回400，实际返回200",
    strict=True,
)
def test_put_todo_illegal_priority_returns_400(alice_headers,create_todo):

    alice_new_todo = create_todo(title="alice_new_todo")

    r = requests.put(
        BASE_URL + "/api/todos/{}".format(alice_new_todo.get("id")),
        headers=alice_headers,
        json={"priority": "urgent"},
        timeout=5,
    )

    assert r.status_code == 400


def test_create_todo_200_description_success(alice_headers, create_todo):

    r = create_todo(title="aaaa",description="a"*200)

    assert r.get("title") == "aaaa"
    assert r.get("description") == "a"*200


def test_create_todo_201_description_fail(alice_headers):

    r = requests.post(
        BASE_URL + "/api/todos",
        headers=alice_headers,
        json={"title":"aaaa","description":"a"*201},
        timeout=5,
    )
    assert r.status_code == 400

def test_create_todo_due_date_success(alice_headers, create_todo):

    r = requests.post(
        BASE_URL + "/api/todos",
        headers=alice_headers,
        json={"title": "aaaa", "due_date": "2026-03-31"},
        timeout=5,
    )
    assert r.status_code == 201
    assert r.json().get("title") == "aaaa"
    assert r.json().get("due_date") == "2026-03-31"


def test_create_todo_illegal_due_date_fail(alice_headers):

    r = requests.post(
        BASE_URL + "/api/todos",
        headers=alice_headers,
        json={"title": "aaaa", "due_date": "2026-03-33"},
        timeout=5,
    )
    assert r.status_code == 400

@pytest.mark.xfail(
    reason="BUG D2",
    strict=True,
)
def test_create_todo_remove_spaces_title(alice_headers, create_todo):
    r = create_todo(title="  aaaa  ")
    assert r.get("title") == "aaaa"

def test_search_todo_true_completed(alice_headers, create_todo):

    finished = create_todo(title="finished")
    unfinished = create_todo(title="unfinished")

    r = requests.put(
        BASE_URL + "/api/todos/{}".format(finished.get("id")),
        headers=alice_headers, timeout=5, json={"completed": True})
    assert r.status_code == 200

    r = requests.get(
        BASE_URL + "/api/todos",
        headers=alice_headers,
        params={
            "completed": "true",
        },
        timeout=5,
    )

    assert r.status_code == 200
    rsp_ids = []
    for i in r.json().get("items"):
        rsp_ids.append(i["id"])
    assert finished.get("id") in rsp_ids
    assert unfinished.get("id") not in rsp_ids

def test_search_todo_1_limit(alice_headers, create_todo):
    for i in range(2):
        create_todo(title="todo_{}".format(i+1))

    r = requests.get(
        BASE_URL + "/api/todos",
        headers=alice_headers,
        params={
            "limit": 1,
        },
        timeout=5,
    )
    assert r.status_code == 200
    assert len(r.json().get("items")) == 1


def test_search_todo_100_limit(alice_headers, create_todo):

    create_todo(title="todo_{}".format(1))

    r = requests.get(
        BASE_URL + "/api/todos",
        headers=alice_headers,
        params={
            "limit": 100
        },
        timeout=5,
    )
    assert r.status_code == 200
    assert len(r.json().get("items")) <= 100


def test_search_todo_101_limit(alice_headers, create_todo):

    r = requests.get(
        BASE_URL + "/api/todos",
        headers=alice_headers,
        params={
            "limit": 101,
        },
        timeout=5,
    )
    assert r.status_code == 400

def test_search_2_limit_1_offset(alice_headers, create_todo, delete_all_todo):
    for i in range(3):
        create_todo(title="todo_{}".format(i + 1))

    r = requests.get(
        BASE_URL + "/api/todos",
        headers=alice_headers,
        params={
            "limit": 2,
            "offset": 1,
        },
        timeout=5,
    )
    assert r.status_code == 200
    assert r.json().get("total") == 3
    ids = []
    for i in r.json().get("items"):
        ids.append(i.get('title'))
    assert ids == ["todo_{}".format(i) for i in range(2, 4)]

def test_search_offset_overflow(alice_headers, create_todo, delete_all_todo):
    for i in range(3):
        create_todo(title="todo_{}".format(i))

    r = requests.get(
        BASE_URL + "/api/todos",
        headers=alice_headers,
        params={
            "offset": 4,
        },
        timeout=5,
    )

    assert r.status_code == 200
    assert r.json().get("total") == 3
    assert r.json().get("items") == []


@pytest.mark.xfail(
    reason="BUG D3",
    strict=True,
)
def test_search_combination(alice_headers, create_todo, delete_all_todo):
    for i in range(5):
        create_todo(title="todo_{}".format(i))

    for i in range(4):
        requests.put(
        BASE_URL + "/api/todos/{}".format(i),
        headers=alice_headers, timeout=5, json={"completed": True}
    )

    r = requests.get(
        BASE_URL + "/api/todos",
        headers=alice_headers,
        params={
            "completed" : True,
            "limit" : 3,
            "offset": 2,
        },
        timeout=5,
    )

    assert r.status_code == 200
    assert r.json().get("total") == 4
    assert r.json().get("items") == ["todo_{}".format(2)]
