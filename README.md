# Todo API 练习项目

一个只依赖 Python 标准库的“待办事项”HTTP API，专门用来练**功能测试、接口测试、用例设计、缺陷报告，后续再练 pytest 自动化和 SQL**。

## 启动

在 PowerShell 中：

```powershell
cd D:\软件测试\练习项目\todo-api
python app.py --reset
```

看到 `Todo API listening on http://127.0.0.1:8000` 后保持这个窗口运行。另一个窗口访问：

```powershell
curl.exe http://127.0.0.1:8000/api/health
```

应该返回 `{"status": "ok"}`。

- 换端口：`python app.py --reset --port 8001`
- 停止：在服务窗口按 `Ctrl+C`
- 重置数据：先停止服务，再 `python app.py --reset`；或直接删除 `todo.db`（会连同 WAL 文件一起重建）。
- 只依赖 Python 3.7+；不用安装第三方包。

## 练习账号

| 用户 | 密码 |
|---|---|
| alice | password123 |
| bob | password456 |

登录示例（PowerShell）：

```powershell
$body = '{"username":"alice","password":"password123"}'
$login = Invoke-RestMethod -Method Post -Uri 'http://127.0.0.1:8000/api/auth/login' -ContentType 'application/json' -Body $body
$headers = @{ Authorization = "Bearer $($login.token)" }
Invoke-RestMethod -Method Post -Uri 'http://127.0.0.1:8000/api/todos' -Headers $headers -ContentType 'application/json' -Body '{"title":"我的第一条待办","priority":"high"}'
```

也可以把上面的请求搬到 Postman，或从 Python 的 `requests` 开始。

## 第一份作业（约 3–4 小时）

**规则：先只读 [API_SPEC.md](API_SPEC.md)，把 `app.py` 当黑盒，完成后再看参考答案。**

1. 启动服务并用 alice 登录，完成一次“创建 → 查看 → 更新 → 完成 → 按条件筛选 → 删除”的手工冒烟流程。
2. 针对以下区域，写一份测试计划 + **至少 30 条测试用例**：
   - 登录（正确/错误/缺字段/类型错误）
   - 创建 Todo：标题边界（空、纯空白、1 个字符、50 个字符、51 个字符、带首尾空格）、描述长度、优先级、截止日期
   - 列表筛选：`completed=true/false/非法值`
   - 分页：`limit` 的 0、1、100、101；`offset` 及 `total` 的计算
   - 权限：无 token、伪 token；alice 能不能看/改/删 bob 的待办；按 id 猜别人的数据
   - 删除：存在/不存在/别人的 id
3. 用 Postman 或 Python（`requests`）执行你最有把握的 15–20 条，保存请求/响应证据。
4. 对失败项写 5–8 条缺陷报告：标题、环境、前置条件、复现步骤、预期结果、实际结果、严重程度、附件/响应摘录。
5. 完成后再对照 [参考答案/待办 API 缺陷清单](../参考答案/todo-api_缺陷清单.md)，看看漏了什么、哪些是误报。
6. 把这一轮的“用例 → 实际结果 → 缺陷”放进一个 Markdown 或表格，作为第一个作品。

> 这份系统里**故意留了缺陷**，所以测试中出现失败是正常的、也是预期的。不要为了“让测试通过”去改我们的预期；先确认需求怎么写的。

## 提交给我点评的方式

把以下任意内容贴到对话里即可：

- 你的测试计划目录（模块 / 测试点 / 方法）
- 你写的 Bug 报告（至少 3 条）
- 失败请求与响应截取

我会按“是否可复现、是否符合规格、优先级判断是否合理”来点评，再带你进入 Python + pytest 自动化。

## 文件说明

| 文件 | 用途 |
|---|---|
| `app.py` | 待测系统实现（**先别读**，会剧透） |
| `API_SPEC.md` | 需求规格，写用例的唯一依据 |
| `todo.db` | 首次运行自动生成的数据文件，可删除重置 |
| `../参考答案/todo-api_缺陷清单.md` | 做完作业后再看 |

> 仅用于学习：密码明文保存，没有生产级安全措施，不要部署到公网。
