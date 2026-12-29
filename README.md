# Todo API 接口自动化测试

> 把 `[方括号]` 换成你的真实信息。写 README 的目的只有一个：**让不认识你的 HR/面试官 5 分钟内看懂、跑起来、问得出问题。**
> 建议放在一个独立的 Git 仓库根目录（例如 `todo-api-tests`），并且**不要**把 `.venv/`、`.idea/`、`todo.db` 提交进去。

---

## 1. 项目简介

基于 Python + pytest + requests 的 Todo API 接口自动化测试项目。  
被测对象为自建的 Todo 待办 HTTP API（[API 规格](链接)）；覆盖健康检查、登录鉴权、Todo 新增/查询/筛选/权限隔离等场景。  
共 [13] 条自动化用例，发现 [6] 个缺陷（[D1–D6]）。

## 2. 技术栈

- Python [3.12.10]
- pytest [9.2.0]、requests [2.34.2]
- （后续加）Allure / pytest-html 报告、GitHub Actions、SQLite 断言

## 3. 目录结构

```text
todo-api-tests/
├── conftest.py          # alice_headers / bob_headers 等 fixture
├── test_todo_api.py     # 接口测试用例
├── requirements.txt     # pytest、requests
├── README.md
└── docs/
    └── bug-reports.md   # 缺陷报告
```

## 4. 如何运行

```powershell
# 1) 启动被测系统（另一个终端，先重置数据）
cd [被测系统目录，例如 D:\软件测试\练习项目\todo-api]
python app.py --reset

# 2) 安装依赖并执行测试
pip install -r requirements.txt
python -m pytest -q
```

预期输出（当前被测系统有 6 个已知缺陷时）：

```text
[把最近一次真实 pytest 输出贴在这里，例如：7 passed, 6 failed in 0.xx s]
```

## 5. 用例设计思路

- **用例来源**：按 `API_SPEC.md` 逐条拆测试点：等价类、边界值、异常路径、权限矩阵。
- **已覆盖**：
  - 健康检查：200 + 响应体 `{"status": "ok"}`
  - 登录：成功（200 + token + user）/ 密码错误（401）/ 缺密码（400）
  - 创建：未认证（401）/ 标题 50 字符合法、51 字符非法、空字符串、纯空白
  - 筛选：`completed=false`、非法 `completed` 值
  - 分页：`limit=0`
  - 权限：bob 读取 alice 的单条待办应 404
- **未覆盖（下一步）**：描述长度 200/201、无效日期、PUT 非法 priority、删除不存在/他人的 id、offset、数据库断言、并发/性能（不在本阶段）。

## 6. 发现的缺陷（摘要）

| 编号 | 标题 | 预期 | 实际 | 严重程度 |
|---|---|---|---|---|
| D1 | 创建 51 字符标题被接受 | 400 | 201 | 中 |
| D2 | 纯空白标题被接受 | 400 | 201 | 中 |
| D3 | `completed=false` 筛选返回已完成项 | 只返回未完成 | 返回全部 | 中 |
| D4 | `completed=maybe` 被接受 | 400 | 200 | 低 |
| D5 | `limit=0` 被接受 | 400 | 200 | 低 |
| D6 | bob 可读取 alice 的待办 | 404 | 200 | 高 |

完整报告见 [docs/bug-reports.md]。

## 7. 局限与下一步

- 本项目的被测对象是自建练习系统，数据结构简单；不代表商用系统复杂度。
- 测试数据清理、参数化、报告和 CI 在后续迭代中补齐（[已做/计划]）。
- 下一步：接入 GitHub Actions，每次 push 自动运行；增加数据库断言与数据清理 fixture。

## 8. 作者

[杜向阳] · [https://github.com/dxy809165387/todo-api-tests] · [809165387@qq.com]
