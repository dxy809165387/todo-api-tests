# Bug 报告示例：D6 bob 可以读取 alice 的待办


## 基本信息

| 项目 | 内容 |
|---|---|
| Bug 编号 | BUG-001 |
| 标题 | `[待办详情] 普通用户 bob 可用 id 读取 alice 的待办（越权读取）` |
| 发现日期 | 2026-12-28 |
| 发现人 | （你的名字） |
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

```http
GET /api/todos/{id}
Authorization: Bearer <bob token>
```

（对应 Python：`requests.get(BASE_URL + f"/api/todos/{id}", headers={"Authorization": f"Bearer {bob_token}"}, timeout=5)`。）

## 预期结果

按 `API_SPEC.md` 4.5：单条查询只能返回当前用户自己的 Todo；**待办属于其他用户时应返回 404**（不能泄露内容）。

```http
HTTP/1.1 404
{"error": "todo_not_found"}
```

## 实际结果

- 状态码：**200**
- 响应体：返回了 alice 的 Todo 完整内容（标题、描述、priority、due_date 等字段）。
- 对比：bob 用 `GET /api/todos` 列表查询时只看到自己的待办（看不到 alice 的），说明**列表接口做了用户隔离，单条详情接口没有**。

关键响应摘录（示例）：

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
- 手工确认：用 alice 的列表拿到 id，再用 bob 的 token 请求 `GET /api/todos/{id}`，返回 200。
- 根治建议（可留空，交给开发）：详情查询应同时按 `id` 和当前用户 `user_id` 过滤；对不存在或非本人数据统一返回 404。

## 影响与严重程度理由

- 任何已登录用户只要试出一个整数 id（自增，容易猜），就能读取**其他用户**的私人待办内容（标题、描述、截止日期等），属于越权访问 / 数据泄露。
- 因为涉及跨用户数据安全，定为 **高（P1）**，应优先于边界校验类问题（D1 等）修复。

## 备注

- 必现：按步骤执行即可复现。
- 自动化用例已能稳定复现；修复后删掉对应的 `xfail`（如有）并重新执行，应得到 404。

