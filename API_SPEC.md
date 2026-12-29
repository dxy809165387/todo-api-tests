# Todo API 需求说明（测试练习用）

> 这是练习项目的唯一“需求文档”。做黑盒测试时，先只看这一份和 README，不要提前读 `app.py`。

## 1. 基本信息

- Base URL：`http://127.0.0.1:8000`
- 请求/响应体均为 JSON（UTF-8）。
- 认证：除 `GET /api/health` 和 `POST /api/auth/login` 外，所有接口都需要请求头  
  `Authorization: Bearer <token>`。
- 时间格式：UTC，例如 `2026-12-28T08:00:00Z`。
- 错误响应格式：`{"error": "错误代码"}`（具体错误代码不作硬性要求，只要状态码和 `error` 非空即可）。

## 2. 测试账号

| 用户 | 密码 |
|---|---|
| alice | password123 |
| bob | password456 |

## 3. 数据对象

Todo 对象：

| 字段 | 类型 | 说明 |
|---|---|---|
| id | 整数 | 服务端生成，唯一，从 1 开始递增 |
| title | 字符串 | 必填。去除首尾空白后长度为 1–50 个字符；保存去除首尾空白后的值 |
| description | 字符串 | 可选，默认空字符串 `""`；最长 200 个字符 |
| completed | 布尔 | 是否已完成；创建后默认 `false` |
| priority | 字符串 | `low` / `medium` / `high`，默认 `medium` |
| due_date | 字符串或 null | 可选的截止日期，格式 `YYYY-MM-DD`，必须是真实存在的日期；未设置时为 `null` |
| created_at | 字符串 | 服务端生成的创建时间 |
| updated_at | 字符串 | 服务端生成的最后更新时间 |

## 4. 接口

### 4.1 健康检查

`GET /api/health`

- 200 → `{"status": "ok"}`
- 不需要登录。

### 4.2 登录

`POST /api/auth/login`

请求体：

```json
{"username": "alice", "password": "password123"}
```

- 200 → `{"token": "<string>", "user": {"id": 1, "username": "alice"}}`
- 用户名或密码错误 → 401
- 缺少 username 或 password，或类型不是字符串 → 400

### 4.3 创建 Todo

`POST /api/todos`（需要登录）

请求体示例：

```json
{
  "title": "写测试计划",
  "description": "覆盖登录与待办",
  "priority": "high",
  "due_date": "2027-01-05"
}
```

- 成功 → 201，返回完整 Todo 对象。
- `title`：必填；必须为字符串；去除首尾空白后长度 1–50；保存去除首尾空白后的值。
- `description`：可选，默认为 `""`；必须是字符串且长度 ≤ 200。
- `priority`：可选，默认 `medium`；只允许 `low`、`medium`、`high`。
- `due_date`：可选，null 或合法的 `YYYY-MM-DD` 日期。
- 校验不通过 → 400。
- 允许创建标题相同的多条待办。
- 新建的 `completed` 必须为 `false`。
- 创建请求中的 `completed` 字段不用于设置初始状态：传入布尔值会被忽略（仍返回 201，响应与入库均为 `false`）；传入非布尔值按类型校验错误返回 400。

### 4.4 查询当前用户的 Todo 列表

`GET /api/todos`（需要登录）

查询参数：

| 参数 | 规则 |
|---|---|
| completed | 可选。`true` 只返回已完成；`false` 只返回未完成；其他值 → 400 |
| limit | 可选。整数 1–100，默认 20；超出范围或非整数 → 400 |
| offset | 可选。非负整数，默认 0；负数或非整数 → 400 |

规则：

- 只能看到当前登录用户自己的待办；不能看到其他用户的待办。
- 先按条件过滤，再分页；按 `id` 升序返回。
- 200 响应：

```json
{"total": 3, "limit": 20, "offset": 0, "items": [ /* Todo 对象 */ ]}
```

  `total` 是**过滤后、分页前**符合条件的记录总数；`items` 是当前页数据。`total` 不受 `limit`/`offset` 影响，也不等于 `len(items)`；例如过滤后有 4 条、`limit=2&offset=2` 时，`total` 仍为 4，`items` 只有 2 条。

### 4.5 查询单个 Todo

`GET /api/todos/{id}`（需要登录）

- 200 → 当前用户自己的该条 Todo。
- 待办不存在、id 不是正整数、或者该待办属于其他用户 → 404 / 400（id 格式错为 400）。
- 不能通过猜 id 读取到其他用户的待办。

### 4.6 更新 Todo

`PUT /api/todos/{id}`（需要登录）

- 只更新当前用户自己的 Todo；不存在或属于其他用户 → 404。
- 请求体可以包含以下任意字段的一个或多个：`title`、`description`、`priority`、`due_date`、`completed`。不传的字段保持原值。
- 字段校验规则与创建相同；其中 `due_date` 传 `null` 表示清空，`completed` 必须是布尔值。
- 至少要传一个可更新字段，否则 → 400。
- 成功 → 200，返回更新后的完整 Todo；`updated_at` 应反映本次更新时间（测试时可只检查它没有倒退）。

### 4.7 删除 Todo

`DELETE /api/todos/{id}`（需要登录）

- 删除当前用户自己的 Todo；成功 → 204，无响应体。
- 待办不存在、或者属于其他用户 → 404。
- id 格式非法 → 400。

## 5. 通用规则

- 未带 token、token 无效 → todo 相关接口一律 401，且不得修改数据。
- token 在服务重启后失效，需要重新登录。
- 所有错误都应是 JSON，不得返回 HTML 堆栈。
- 不存在的路径 → 404 JSON；不支持的 HTTP 方法 → 405 JSON（`PATCH` 已明确不支持）。

## 6. 不在本轮范围内

- 并发/压力下的数据一致性（第 10 周再练）。
- 找回密码、token 过期、刷新 token。
- 前端页面。
