#!/usr/bin/env python
"""Todo API - 一个用于软件测试练习的待测系统。

只依赖 Python 标准库，支持 Python 3.7+。

用法：
    python app.py                 # 使用现有 todo.db 启动，监听 127.0.0.1:8000
    python app.py --reset         # 清空数据后启动
    python app.py --port 8001     # 换端口

接口说明见 API_SPEC.md；不要把它用于生产环境（密码是明文保存的）。
"""
import argparse
import json
import os
import re
import secrets
import sqlite3
from datetime import date, datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "todo.db")
DEFAULT_HOST = "127.0.0.1"
DEFAULT_PORT = 8000

# token -> user_id（重启后失效，需要重新登录）
TOKENS = {}
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def get_db():
    conn = sqlite3.connect(DB_PATH, timeout=10)
    conn.row_factory = sqlite3.Row
    return conn


def init_db(reset=False):
    if reset and os.path.exists(DB_PATH):
        os.remove(DB_PATH)
    conn = get_db()
    conn.executescript(
        """
        PRAGMA journal_mode=WAL;

        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY,
            username TEXT NOT NULL UNIQUE,
            password TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS todos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            title TEXT NOT NULL,
            description TEXT NOT NULL DEFAULT '',
            completed INTEGER NOT NULL DEFAULT 0,
            priority TEXT NOT NULL DEFAULT 'medium',
            due_date TEXT,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL,
            FOREIGN KEY (user_id) REFERENCES users(id)
        );
        """
    )
    # 教学用账号，密码明文仅为了练习方便；真实系统不能这样存密码。
    conn.execute(
        "INSERT OR IGNORE INTO users (id, username, password) VALUES (?, ?, ?)",
        (1, "alice", "password123"),
    )
    conn.execute(
        "INSERT OR IGNORE INTO users (id, username, password) VALUES (?, ?, ?)",
        (2, "bob", "password456"),
    )
    conn.commit()
    conn.close()


def now_iso():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def todo_to_dict(row):
    return {
        "id": row["id"],
        "title": row["title"],
        "description": row["description"],
        "completed": bool(row["completed"]),
        "priority": row["priority"],
        "due_date": row["due_date"],
        "created_at": row["created_at"],
        "updated_at": row["updated_at"],
    }


def validate_due_date(value):
    """None 表示不设置；否则必须是 YYYY-MM-DD 的真实日期。"""
    if value is None:
        return True
    if not isinstance(value, str) or not DATE_RE.match(value):
        return False
    try:
        date.fromisoformat(value)
    except ValueError:
        return False
    return True


class TodoHandler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    server_version = "TodoPractice/1.0"

    # ---------- 基础工具 ----------
    def send_json(self, status, payload):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def send_no_content(self):
        self.send_response(204)
        self.end_headers()

    def read_json(self):
        """读取 JSON 对象；失败返回 None。"""
        raw_length = self.headers.get("Content-Length", "0")
        try:
            length = int(raw_length)
        except ValueError:
            return None
        raw = self.rfile.read(length) if length > 0 else b""
        if not raw:
            return {}
        try:
            data = json.loads(raw.decode("utf-8"))
        except (ValueError, UnicodeDecodeError):
            return None
        return data if isinstance(data, dict) else None

    def authenticate(self):
        header = self.headers.get("Authorization", "")
        if not header.startswith("Bearer "):
            return None
        token = header[len("Bearer "):].strip()
        return TOKENS.get(token)

    def require_auth(self):
        user_id = self.authenticate()
        if user_id is None:
            self.send_json(401, {"error": "unauthorized"})
        return user_id

    def path_id(self, path):
        """从 /api/todos/<id> 中解析整数 id；失败返回 None。"""
        tail = path[len("/api/todos/"):]
        if not tail or "/" in tail:
            return None
        try:
            value = int(tail)
        except ValueError:
            return None
        return value if value > 0 else None

    # ---------- 登录 ----------
    def handle_login(self):
        data = self.read_json()
        if data is None:
            self.send_json(400, {"error": "invalid_json"})
            return
        username = data.get("username")
        password = data.get("password")
        if not isinstance(username, str) or not isinstance(password, str):
            self.send_json(400, {"error": "username_and_password_required"})
            return
        if not username or not password:
            self.send_json(400, {"error": "username_and_password_required"})
            return
        conn = get_db()
        user = conn.execute(
            "SELECT id, username, password FROM users WHERE username = ?",
            (username,),
        ).fetchone()
        conn.close()
        if user is None or user["password"] != password:
            self.send_json(401, {"error": "invalid_credentials"})
            return
        token = secrets.token_hex(16)
        TOKENS[token] = user["id"]
        self.send_json(
            200,
            {"token": token, "user": {"id": user["id"], "username": user["username"]}},
        )

    # ---------- TODOS ----------
    def validate_fields(self, data, creating=True):
        """校验创建/更新共用的字段。返回 (错误信息, 清洗后的字段)。"""
        allowed = {"title", "description", "priority", "due_date", "completed"}
        fields = {k: data[k] for k in allowed if k in data}

        if creating or "title" in fields:
            title = fields.get("title")
            if not isinstance(title, str) or title == "":
                return "title_required", None
            if len(title) > 51:
                return "title_too_long", None

        if "description" in fields:
            description = fields["description"]
            if not isinstance(description, str) or len(description) > 200:
                return "invalid_description", None

        if "priority" in fields and creating:
            if fields["priority"] not in ("low", "medium", "high"):
                return "invalid_priority", None

        if "due_date" in fields and not validate_due_date(fields["due_date"]):
            return "invalid_due_date", None

        if "completed" in fields and not isinstance(fields["completed"], bool):
            return "invalid_completed", None

        return None, fields

    def handle_create(self):
        user_id = self.require_auth()
        if user_id is None:
            return
        data = self.read_json()
        if data is None:
            self.send_json(400, {"error": "invalid_json"})
            return
        error, fields = self.validate_fields(data, creating=True)
        if error:
            self.send_json(400, {"error": error})
            return

        title = fields["title"]
        description = fields.get("description", "")
        priority = fields.get("priority", "medium")
        due_date = fields.get("due_date")
        stamp = now_iso()
        conn = get_db()
        cur = conn.execute(
            """INSERT INTO todos
               (user_id, title, description, completed, priority, due_date, created_at, updated_at)
               VALUES (?, ?, ?, 0, ?, ?, ?, ?)""",
            (user_id, title, description, priority, due_date, stamp, stamp),
        )
        todo_id = cur.lastrowid
        conn.commit()
        row = conn.execute("SELECT * FROM todos WHERE id = ?", (todo_id,)).fetchone()
        conn.close()
        self.send_json(201, todo_to_dict(row))

    def handle_list(self):
        user_id = self.require_auth()
        if user_id is None:
            return
        parsed = urlparse(self.path)
        qs = parse_qs(parsed.query, keep_blank_values=True)
        completed = qs.get("completed", [None])[0]

        try:
            limit = int(qs.get("limit", ["20"])[0])
            offset = int(qs.get("offset", ["0"])[0])
        except ValueError:
            self.send_json(400, {"error": "invalid_pagination"})
            return
        if limit < 0 or limit > 100 or offset < 0:
            self.send_json(400, {"error": "invalid_pagination"})
            return

        where = "user_id = ?"
        params = [user_id]
        if completed == "true":
            where += " AND completed = 1"
        elif completed == "false":
            pass
        elif completed is not None:
            pass

        conn = get_db()
        count_row = conn.execute(
            "SELECT COUNT(*) AS n FROM todos WHERE " + where, params
        ).fetchone()
        rows = conn.execute(
            "SELECT * FROM todos WHERE " + where + " ORDER BY id ASC LIMIT ? OFFSET ?",
            params + [limit, offset],
        ).fetchall()
        conn.close()

        self.send_json(
            200,
            {
                "total": count_row["n"],
                "limit": limit,
                "offset": offset,
                "items": [todo_to_dict(row) for row in rows],
            },
        )

    def handle_detail(self, todo_id):
        user_id = self.require_auth()
        if user_id is None:
            return
        conn = get_db()
        row = conn.execute("SELECT * FROM todos WHERE id = ?", (todo_id,)).fetchone()
        conn.close()
        if row is None:
            self.send_json(404, {"error": "todo_not_found"})
            return
        self.send_json(200, todo_to_dict(row))

    def handle_update(self, todo_id):
        user_id = self.require_auth()
        if user_id is None:
            return
        conn = get_db()
        existing = conn.execute(
            "SELECT * FROM todos WHERE id = ? AND user_id = ?", (todo_id, user_id)
        ).fetchone()
        if existing is None:
            conn.close()
            self.send_json(404, {"error": "todo_not_found"})
            return

        data = self.read_json()
        if data is None:
            conn.close()
            self.send_json(400, {"error": "invalid_json"})
            return
        error, fields = self.validate_fields(data, creating=False)
        if error:
            conn.close()
            self.send_json(400, {"error": error})
            return
        if not fields:
            conn.close()
            self.send_json(400, {"error": "no_fields_to_update"})
            return

        for key in ("priority",):
            if key in fields and not isinstance(fields[key], str):
                conn.close()
                self.send_json(400, {"error": "invalid_priority"})
                return

        assignments = []
        values = []
        for key in ("title", "description", "priority", "due_date", "completed"):
            if key in fields:
                assignments.append(key + " = ?")
                values.append(fields[key])
        assignments.append("updated_at = ?")
        values.append(now_iso())
        values.extend([todo_id, user_id])
        conn.execute(
            "UPDATE todos SET " + ", ".join(assignments) + " WHERE id = ? AND user_id = ?",
            values,
        )
        conn.commit()
        row = conn.execute("SELECT * FROM todos WHERE id = ?", (todo_id,)).fetchone()
        conn.close()
        self.send_json(200, todo_to_dict(row))

    def handle_delete(self, todo_id):
        user_id = self.require_auth()
        if user_id is None:
            return
        conn = get_db()
        conn.execute(
            "DELETE FROM todos WHERE id = ? AND user_id = ?", (todo_id, user_id)
        )
        conn.commit()
        conn.close()
        self.send_no_content()

    # ---------- 路由 ----------
    def do_GET(self):
        path = urlparse(self.path).path
        if path == "/api/health":
            self.send_json(200, {"status": "ok"})
        elif path == "/api/todos":
            self.handle_list()
        elif path.startswith("/api/todos/"):
            todo_id = self.path_id(path)
            if todo_id is None:
                self.send_json(400, {"error": "invalid_todo_id"})
            else:
                self.handle_detail(todo_id)
        else:
            self.send_json(404, {"error": "not_found"})

    def do_POST(self):
        path = urlparse(self.path).path
        if path == "/api/auth/login":
            self.handle_login()
        elif path == "/api/todos":
            self.handle_create()
        else:
            self.send_json(404, {"error": "not_found"})

    def do_PUT(self):
        path = urlparse(self.path).path
        if path.startswith("/api/todos/"):
            todo_id = self.path_id(path)
            if todo_id is None:
                self.send_json(400, {"error": "invalid_todo_id"})
            else:
                self.handle_update(todo_id)
        else:
            self.send_json(404, {"error": "not_found"})

    def do_DELETE(self):
        path = urlparse(self.path).path
        if path.startswith("/api/todos/"):
            todo_id = self.path_id(path)
            if todo_id is None:
                self.send_json(400, {"error": "invalid_todo_id"})
            else:
                self.handle_delete(todo_id)
        else:
            self.send_json(404, {"error": "not_found"})

    def do_PATCH(self):
        self.send_json(405, {"error": "method_not_allowed"})

    def log_message(self, fmt, *args):
        # 保留访问日志，便于观察接口调用顺序。
        print("[%s] %s" % (self.log_date_time_string(), fmt % args))


def main():
    parser = argparse.ArgumentParser(description="Todo API practice system")
    parser.add_argument("--host", default=DEFAULT_HOST)
    parser.add_argument("--port", type=int, default=DEFAULT_PORT)
    parser.add_argument("--reset", action="store_true", help="reset todo.db before starting")
    args = parser.parse_args()

    init_db(reset=args.reset)
    server = ThreadingHTTPServer((args.host, args.port), TodoHandler)
    print("Todo API listening on http://%s:%d" % (args.host, args.port))
    print("Try: GET http://%s:%d/api/health" % (args.host, args.port))
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping...")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
