# Todo API 接口自动化测试
![API Tests](https://github.com/dxy809165387/todo-api-tests/actions/workflows/api-tests.yml/badge.svg)

## 1. 项目简介

基于 Python + pytest + requests 的 Todo API 接口自动化测试项目。  
被测对象为练习用的 Todo 待办 HTTP API([API 规格](API_SPEC.md))；覆盖健康检查、登录鉴权、Todo 新增/查询/筛选/权限隔离等场景。  
共 13条自动化用例，发现 6个缺陷。

## 2. 技术栈

- Python 3.12.10
- pytest 9.2.0、requests 2.34.2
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
# 进入本仓库目录
python app.py --reset

# 2) 安装依赖并执行测试
pip install -r requirements.txt
python -m pytest -q
```

预期输出（当前被测系统有 6 个已知缺陷时）：7 passed, 6 xfailed in 0.53s

## 5. 用例设计思路

- **用例来源**：按 `API_SPEC.md` 逐条拆测试点：等价类、边界值、异常路径、权限矩阵。
- **已覆盖**：
  - 健康检查：200 + 响应体 `{"status": "ok"}`
  - 登录：成功（200 + token + user）/ 密码错误（401）/ 缺密码（400）
  - 创建：未认证（401）/ 标题 50 字符合法、51 字符非法、空字符串、纯空白
  - 筛选：`completed=false`、非法 `completed` 值
  - 分页：`limit=0`
  - 权限：bob 读取 alice 的单条待办应 404
- **未覆盖（下一步）**：描述长度 200/201、无效日期、删除他人的 id、offset、数据库断言、并发/性能（不在本阶段）。

## 6. 发现的缺陷（摘要）

| 编号 | 标题 | 预期 | 实际 | 严重程度 |
|---|---|---|---|---|
| D1 | 创建 51 字符标题被接受 | 400 | 201 | 中 |
| D2 | 纯空白标题被接受 | 400 | 201 | 中 |
| D3 | `completed=false` 筛选返回已完成项 | 只返回未完成 | 返回全部 | 中 |
| D4 | `completed=maybe` 被接受 | 400 | 200 | 低 |
| D5 | `limit=0` 被接受 | 400 | 200 | 低 |
| D6 | bob 可读取 alice 的待办 | 404 | 200 | 高 |
| D7 | 删除不存在的todo | 404 | 204 | 低 |
| D8 | 修改todo的priority为非法值 | 400 | 200 | 中 |


详情见 [完整报告](docs/bug-reports.md)。

## 7. 局限与下一步

- 本项目的被测对象是练习用 Todo API，数据结构简单；不代表商用系统复杂度。
- 已做：yield 清理、登录 fixture。
- 待补：数据库断言、扩充规格用例、参数化。
- 下一步：每次 push 自动运行；增加数据库断言。

## 8. 作者

杜向阳 · https://github.com/dxy809165387/todo-api-tests · 809165387@qq.com
