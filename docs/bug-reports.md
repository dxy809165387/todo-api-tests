# Bug 报告：D2 创建51长度的标题todo应该失败，但是成功了

## 基本信息

| 项目 | 内容 |
|---|---|
| Bug 编号 | BUG-D1 |
| 标题 | `创建51个字符长度的标题，应该返回400，实际返回201` |
| 发现日期 | 2026-12-28 |
| 发现人 | dxy |
| 严重程度 | **中** |
| 优先级 | P2 |
| 状态 | 新建 |
| 被测版本 / 环境 | Todo API（`app.py`）；Windows；Python 3.12.10；requests 2.34.2；Base URL `http://127.0.0.1:8000` |
| 测试账号 | alice / bob（规格里的练习账号） |

## 前置条件

1. Todo API 已启动（`python app.py --reset`）。

## 复现步骤

1. 用 alice 登录，拿到 token（登录接口见 `API_SPEC.md` 4.2）。
2. 用 alice 的 token 请求 `GET /api/todos`，取返回 响应code。

```requests.post(
        BASE_URL + "/api/todos",
        headers=alice_headers,
        json={
            "title": "a" * 51,
        },
        timeout=5,
    )
```


## 预期结果

按 `API_SPEC.md`中的接口 POST /api/todos 中的描述 `title`：必填；必须为字符串；去除首尾空白后长度 1–50；
**校验不通过 → 400**


## 实际结果

- 状态码：**201**
- 响应体：返回了 alice 创建的 Todo，title的长度超过了50。


## 证据

- 自动化用例：`test_create_todo_51_title_returns_400`，运行结果 `assert 201 == 400`。

## 影响与严重程度理由

接口实现与接口规格说明不一致,边界/空白校验缺失，异常数据进入库，严重程度中

## 备注

- 必现：按步骤执行即可复现。
- 自动化用例已能稳定复现；修复后删掉对应的 `xfail`（如有）并重新执行，应得到 400。

# Bug 报告：D2 创建空的标题todo应该失败，但是成功了

## 基本信息

| 项目 | 内容 |
|---|---|
| Bug 编号 | BUG-D2 |
| 标题 | `D2 纯空白标题被接受` |
| 发现日期 | 2026-12-28 |
| 发现人 | dxy |
| 严重程度 | **中** |
| 优先级 | P2 |
| 状态 | 新建 |
| 被测版本 / 环境 | Todo API（`app.py`）；Windows；Python 3.12.10；requests 2.34.2；Base URL `http://127.0.0.1:8000` |
| 测试账号 | alice / bob（规格里的练习账号） |

## 前置条件

1. Todo API 已启动（`python app.py --reset`）。

## 复现步骤

1. 用 alice 登录，拿到 token（登录接口见 `API_SPEC.md` 4.2）。
2. 用 alice 的 token 请求 `GET /api/todos`，取返回 响应code。

```requests.post(
        BASE_URL + "/api/todos",
        headers=alice_headers,
        json={"title": "   "},
        timeout=5,
    )
```


## 预期结果

按 `API_SPEC.md`中的接口 POST /api/todos 中的描述 `title`：必填；必须为字符串；去除首尾空白后长度 1–50；
**校验不通过 → 400**

## 实际结果

- 状态码：**201**
- 响应体：返回了 alice 创建的 Todo，title的值为空。

## 证据

- 自动化用例：`test_create_todo_whitespace_title_returns_400`，运行结果 `assert 201 == 400`。

## 影响与严重程度理由

接口实现与接口规格说明不一致,边界/空白校验缺失，异常数据进入库，严重程度中

## 备注

- 必现：按步骤执行即可复现。
- 自动化用例已能稳定复现；修复后删掉对应的 `xfail`（如有）并重新执行，应得到 400。


# Bug 报告示例：D6 bob 可以读取 alice 的待办


## 基本信息

| 项目 | 内容 |
|---|---|
| Bug 编号 | BUG-D6 |
| 标题 | `普通用户 bob 可用 id 读取 alice 的待办（越权读取）` |
| 发现日期 | 2026-12-28 |
| 发现人 | dxy |
| 严重程度 | **高** |
| 优先级 | P1 |
| 状态 | 新建 |
| 被测版本 / 环境 | Todo API（`app.py`）；Windows；Python 3.12.10；requests 2.34.2；Base URL `http://127.0.0.1:8000` |
| 测试账号 | alice / bob（规格里的练习账号） |

## 前置条件

1. Todo API 已启动（`python app.py --reset`）。
2. alice 至少有一条自己的 Todo（下面的例子用 id=1；实际 id 以你环境为准）。

## 复现步骤

1. 用 alice 登录，拿到 token（登录接口见 `API_SPEC.md` 4.2）。
2. 用 alice 的 token 请求 `GET /api/todos`，取返回 `items[0].id`，记为 `{id}`。
3. 用 **bob** 登录，拿到 bob 的 token。
4. 用 **bob 的 token** 请求：

```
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
```

## 预期结果

按 `API_SPEC.md` 4.5：单条查询只能返回当前用户自己的 Todo；**待办属于其他用户时应返回 404**（不能泄露内容）。


## 实际结果

- 状态码：**200**
- 响应体：返回了 alice 的 Todo 完整内容（标题、描述、priority、due_date 等字段）。
- 对比：bob 用 `GET /api/todos` 列表查询时只看到自己的待办（看不到 alice 的），说明**列表接口做了用户隔离，单条详情接口没有**。

关键响应摘录：

```json
{
  "id": 1,
  "title": "我的第一条待办-已编辑",
  "description": "",
  "completed": true,
  "priority": "high",
  "due_date": null
}
```

## 证据

- 自动化用例：`test_todo_api.py::test_bob_read_alice_todo_returns_404`，运行结果 `assert 200 == 404`。

## 影响与严重程度理由

- 任何已登录用户只要试出一个整数 id（自增，容易猜），就能读取**其他用户**的私人待办内容（标题、描述、截止日期等），属于越权访问 / 数据泄露。

## 备注

- 必现：按步骤执行即可复现。
- 自动化用例已能稳定复现；修复后删掉对应的 `xfail`（如有）并重新执行，应得到 404。

