# Bug 报告：D2 创建51长度的标题todo应该失败，但是成功了

## 基本信息

| 项目 | 内容 |
|---|---|
| Bug 编号 | BUG-002 |
| 标题 | `创建51个字符长度的标题，应该返回400，实际返回201` |
| 发现日期 | 2026-12-28 |
| 发现人 | dxy |
| 严重程度 | **中** |
| 优先级 | P1 |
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

按 `API_SPEC.md` `title`：必填；必须为字符串；去除首尾空白后长度 1–50；**校验不通过 → 400**


## 实际结果

- 状态码：**201**
- 响应体：返回了 alice 创建的 Todo 完整内容（标题、描述、priority、due_date 等字段）。


## 证据


- 自动化用例：`test_create_todo_51_title_returns_400`，运行结果 `assert 201 == 400`。

## 影响与严重程度理由



## 备注

- 必现：按步骤执行即可复现。
- 自动化用例已能稳定复现；修复后删掉对应的 `xfail`（如有）并重新执行，应得到 404。
