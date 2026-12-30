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


def test_search_todo_no_token_returns_401():
    r = requests.get(
        BASE_URL + "/api/todos",
        timeout=5,
    )
    assert r.status_code == 401


def test_search_single_todo_no_token_returns_401(create_todo):
    r = create_todo(title="test1111")

    todo_id = r.get("id")
    r = requests.get(
        BASE_URL + "/api/todos/{}".format(todo_id),
        timeout=5,
    )
    assert r.status_code == 401


def test_update_todo_no_token_returns_401(create_todo):
    r = create_todo(title="test1111")

    todo_id = r.get("id")
    r = requests.put(
        BASE_URL + "/api/todos/{}".format(todo_id),
        json={"title": "test2222"},
        timeout=5,
    )
    assert r.status_code == 401


def test_delete_todo_no_token_returns_401(create_todo):
    r = create_todo(title="test1111")

    todo_id = r.get("id")
    r = requests.delete(
        BASE_URL + "/api/todos/{}".format(todo_id),
        timeout=5,
    )
    assert r.status_code == 401


@pytest.mark.parametrize(
    "title, expected_status",
    [
        ("a" * 50, 201),
        ("", 400),
        pytest.param(
            "a" * 51,
            400,
            marks=pytest.mark.xfail(
                reason="BUG D1: 51 字符标题应返回 400，实际返回 201",
                strict=True,
            ),
        ),
        pytest.param(
            "  ",
            400,
            marks=pytest.mark.xfail(
                reason="BUG D2: 空白标题应返回 400，实际返回 201",
                strict=True,
            ),
        ),
    ], ids=["50合法", "空串400", "51应400", "空白应400"],
)
def test_create_title_validation(alice_headers, title, expected_status):
    r = requests.post(
        BASE_URL + "/api/todos",
        headers=alice_headers,
        json={"title": title},
        timeout=5,
    )
    try:
        assert r.status_code == expected_status
    finally:
        if r.status_code == 201:
            requests.delete(
                BASE_URL + "/api/todos/{}".format(r.json().get("id")),
                headers=alice_headers,
                timeout=5,
            )


@pytest.mark.xfail(
    reason="BUG D3: 查询未完成的todo应只返回未完成的todo，实际返回包含了已完成todo",
    strict=True,
)
def test_search_todo_false_completed(alice_headers, create_todo):

    finished = create_todo(title="finished")
    unfinished = create_todo(title="unfinished")

    r = requests.put(
        BASE_URL + "/api/todos/{}".format(finished.get("id")),
        headers=alice_headers, timeout=5, json={"completed": True},
    )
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


@pytest.mark.parametrize(
    "limit, expected_status",
    [
        (1, 200),
        (100, 200),
        pytest.param(
            0,
            400,
            marks=pytest.mark.xfail(
                reason="BUG D5: 查询todo 传入limit为0 应返回400，实际返回200",
                strict=True,
            ),
        ),
        (101, 400),
        (20.5, 400),
    ], ids=["1成功", "100成功", "0失败", "101失败", "小数失败"],
)
def test_search_todo_limit_validation(alice_headers, limit, expected_status):
    r = requests.get(
        BASE_URL + "/api/todos",
        headers=alice_headers,
        params={"limit": limit},
        timeout=5,
    )
    assert r.status_code == expected_status


@pytest.mark.xfail(
    reason="BUG D6: bob查询alice的todo 应返回404，实际返回200",
    strict=True,
)
def test_bob_read_alice_todo_returns_404(alice_headers, bob_headers, create_todo):

    alice_todo = create_todo(title="alice_todo")

    r_bob = requests.get(
        BASE_URL + "/api/todos/{}".format(alice_todo.get("id")),
        headers=bob_headers,
        timeout=5,
    )

    assert r_bob.status_code == 404


def test_search_todo_limit_returns_one(alice_headers, create_todo):
    create_todo(title="a")
    create_todo(title="b")
    r = requests.get(
        BASE_URL + "/api/todos", headers=alice_headers,
        params={"limit": 1}, timeout=5,
    )
    assert r.status_code == 200
    assert len(r.json()["items"]) == 1


@pytest.mark.xfail(
    reason="BUG D7",
    strict=True,
)
def test_bob_delete_alice_todo_return_404(alice_headers, bob_headers, create_todo):
    alice_todo = create_todo(title="alice_todo")

    r = requests.delete(
        BASE_URL + "/api/todos/{}".format(alice_todo.get("id")),
        headers=bob_headers,
        timeout=5,
    )

    assert r.status_code == 404


def test_bob_put_alice_todo_return_404(alice_headers, bob_headers, create_todo):
    alice_todo = create_todo(title="alice_todo")

    r = requests.put(
        BASE_URL + "/api/todos/{}".format(alice_todo.get("id")),
        headers=bob_headers,
        timeout=5,
    )

    assert r.status_code == 404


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
def test_put_todo_illegal_priority_returns_400(alice_headers, create_todo):

    alice_new_todo = create_todo(title="alice_new_todo")

    r = requests.put(
        BASE_URL + "/api/todos/{}".format(alice_new_todo.get("id")),
        headers=alice_headers,
        json={"priority": "urgent"},
        timeout=5,
    )

    assert r.status_code == 400


@pytest.mark.parametrize(
    "description, expected_status",
    [("", 201), ("a" * 200, 201), ("a" * 201, 400)],
    ids=["无description", "200description", "201description"],
)
def test_create_todo_description_validation(
    alice_headers,
    description,
    expected_status,
):
    r = requests.post(
        BASE_URL + "/api/todos",
        headers=alice_headers,
        json={"title": "test", "description": description},
        timeout=5,
    )
    try:
        assert r.status_code == expected_status
    finally:
        if r.status_code == 201:
            requests.delete(
                BASE_URL + "/api/todos/{}".format(
                    r.json().get("id"),
                ),
                headers=alice_headers,
                timeout=5, )

    def test_create_todo_due_date_success(create_todo):
        todo = create_todo(title="aaaa", due_date="2026-03-31")
        assert todo["title"] == "aaaa"
        assert todo["due_date"] == "2026-03-31"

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
            headers=alice_headers, timeout=5, json={"completed": True},
        )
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

    def test_search_combination(alice_headers, create_todo, delete_all_todo):

        todos = [create_todo(title=f"todo_{i}") for i in range(5)]
        for t in todos[:4]:
            r = requests.put(
                f"{BASE_URL}/api/todos/{t['id']}",
                headers=alice_headers,
                json={"completed": True},
                timeout=5,
            )
            assert r.status_code == 200

        r = requests.get(
            BASE_URL + "/api/todos",
            headers=alice_headers,
            params={
                "completed": "true",
                "limit": 3,
                "offset": 2,
            },
            timeout=5,
        )

        assert r.status_code == 200
        assert r.json()["total"] == 4
        assert [it["title"] for it in r.json()["items"]] == ["todo_2", "todo_3"]

    def test_create_todo_in_db(alice_headers, create_todo, db_connection):
        r = create_todo(
            title="todo_1",
            description="test",
            priority="low",
            due_date="2026-03-31",
        )
        conn = db_connection
        row = conn.execute(
            "select title, description, priority, due_date from todos where id={"
            "}".format(
                r.get("id"),
            ),
        ).fetchone()
        assert row == ("todo_1", "test", "low", "2026-03-31")

    def test_put_todo_completed_in_db(alice_headers, create_todo, db_connection):
        r1 = create_todo(title="todo_1")
        conn = db_connection
        row = conn.execute(
            "select completed from todos where id={}".format(
                r1.get("id"),
            ),
        ).fetchone()
        assert row == (0,)

        r = requests.put(
            BASE_URL + "/api/todos/{}".format(r1.get("id")),
            headers=alice_headers,
            json={"completed": True},
            timeout=5,
        )
        row = conn.execute(
            "select completed from todos where id={}".format(
                r1.get("id"),
            ),
        ).fetchone()

        assert row == (1,)
