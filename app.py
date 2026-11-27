
import os
import sqlite3
from datetime import datetime
from flask import Flask, request, redirect, url_for, render_template_string

app = Flask(__name__)
DATABASE = os.path.join(os.path.dirname(__file__), "tasks.db")

def get_db():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    with get_db() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                priority TEXT NOT NULL DEFAULT 'Medium',
                completed INTEGER NOT NULL DEFAULT 0,
                created_at TEXT
            )
        """)
        columns = {row["name"] for row in conn.execute("PRAGMA table_info(tasks)")}
        for name, definition in {
            "priority": "TEXT NOT NULL DEFAULT 'Medium'",
            "completed": "INTEGER NOT NULL DEFAULT 0",
            "created_at": "TEXT"
        }.items():
            if name not in columns:
                conn.execute(f"ALTER TABLE tasks ADD COLUMN {name} {definition}")

PAGE = """
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>CloudTask | Dashboard</title>
<style>
:root{--bg:#f3f6fb;--nav:#101827;--blue:#4f46e5;--text:#172033;--muted:#64748b;--line:#e2e8f0}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);font-family:Inter,Arial,sans-serif;color:var(--text)}
.layout{display:flex;min-height:100vh}
.sidebar{width:245px;background:var(--nav);color:white;padding:30px 22px;flex-shrink:0}
.brand{font-size:25px;font-weight:800;margin-bottom:46px}
.brand span{color:#818cf8}
.nav{padding:14px 16px;background:#27334a;border-radius:12px;font-weight:600}
.side-note{margin-top:45px;color:#a8b5c9;font-size:13px;line-height:1.9}
.main{flex:1;min-width:0;max-width:1500px;padding:40px 48px;margin:auto}
.top{display:flex;justify-content:space-between;align-items:center;gap:16px;margin-bottom:30px}
.eyebrow{color:var(--blue);font-weight:750;font-size:12px;letter-spacing:2px;text-transform:uppercase}
h1{font-size:32px;margin:8px 0}
.subtitle{color:var(--muted)}
.avatar{background:#e0e7ff;color:#4338ca;border-radius:50%;padding:14px;font-weight:800}
.stats{display:grid;grid-template-columns:repeat(4,1fr);gap:18px;margin-bottom:28px}
.card,.panel{background:white;border:1px solid var(--line);border-radius:18px;padding:24px;box-shadow:0 5px 20px #17203308}
.stat-label{color:var(--muted);font-size:13px;font-weight:600}
.stat-number{font-size:34px;font-weight:800;margin-top:12px}
.panel{margin-bottom:24px}
.panel h2{margin:0 0 20px;font-size:20px}
.add-form{display:flex;gap:12px;flex-wrap:wrap}
input,select{border:1px solid var(--line);border-radius:10px;padding:13px 15px;font:inherit;background:white;min-width:0}
.add-form input{flex:1;min-width:180px}
button{border:0;border-radius:10px;padding:12px 18px;font-weight:700;cursor:pointer}
.primary{background:var(--blue);color:white}
.filters{display:flex;gap:12px;flex-wrap:wrap;margin-bottom:20px}
.filters input{flex:1;min-width:150px}
.task{display:flex;justify-content:space-between;align-items:center;gap:12px;padding:17px 0;border-bottom:1px solid var(--line)}
.task:last-child{border-bottom:0}
.task-info{display:flex;align-items:center;gap:12px;min-width:0}
.task-title{font-weight:650;overflow-wrap:anywhere}
.done{text-decoration:line-through;color:#94a3b8}
.meta{font-size:12px;color:var(--muted);margin-top:5px}
.actions{display:flex;gap:8px;flex-shrink:0}
.actions form{display:inline}
.complete{background:#dcfce7;color:#166534}
.delete{background:#fee2e2;color:#991b1b}
.priority{font-size:11px;border-radius:20px;padding:5px 9px;font-weight:800}
.High{background:#fee2e2;color:#b91c1c}
.Medium{background:#fef3c7;color:#92400e}
.Low{background:#dcfce7;color:#166534}
.empty{color:var(--muted);padding:24px;text-align:center}
.progress{background:#e2e8f0;height:9px;border-radius:10px;overflow:hidden}
.progress-fill{background:var(--blue);height:100%;width:{{ percent }}%}
.footer{color:var(--muted);font-size:12px;text-align:center;padding:20px}
@media(max-width:950px){.stats{grid-template-columns:repeat(2,1fr)}.sidebar{width:180px}.main{padding:25px}}
@media(max-width:650px){.sidebar{display:none}.stats{grid-template-columns:repeat(2,1fr)}.main{padding:18px}.top{align-items:flex-start}.task{align-items:flex-start;flex-direction:column}.actions{margin-left:0}}
</style>
</head>
<body>
<div class="layout">
<aside class="sidebar">
    <div class="brand">Cloud<span>Task.</span></div>
    <div class="nav">▦ &nbsp; Dashboard</div>
    <div class="side-note">
        WORKSPACE<br>
        AWS Task Tracker<br><br>
        TECHNOLOGIES<br>
        Python · Flask<br>
        SQLite · AWS Ready
    </div>
</aside>

<main class="main">
    <header class="top">
        <div>
            <div class="eyebrow">Cloud Engineering Project</div>
            <h1>Task Dashboard</h1>
            <div class="subtitle">Organize, prioritize and track your work.</div>
        </div>
        <div class="avatar">CT</div>
    </header>

    <section class="stats">
        <div class="card"><div class="stat-label">Total Tasks</div><div class="stat-number">{{ total }}</div></div>
        <div class="card"><div class="stat-label">Completed</div><div class="stat-number">{{ completed }}</div></div>
        <div class="card"><div class="stat-label">In Progress</div><div class="stat-number">{{ pending }}</div></div>
        <div class="card"><div class="stat-label">High Priority</div><div class="stat-number">{{ high }}</div></div>
    </section>

    <section class="panel">
        <h2>Overall Progress — {{ percent }}%</h2>
        <div class="progress"><div class="progress-fill"></div></div>
    </section>

    <section class="panel">
        <h2>Create New Task</h2>
        <form class="add-form" method="post" action="{{ url_for('add_task') }}">
            <input name="title" maxlength="200" placeholder="What needs to be done?" required>
            <select name="priority">
                <option>Medium</option>
                <option>High</option>
                <option>Low</option>
            </select>
            <button class="primary">+ Add Task</button>
        </form>
    </section>

    <section class="panel">
        <h2>My Tasks</h2>
        <form class="filters" method="get">
            <input name="search" placeholder="Search tasks..." value="{{ search }}">
            <select name="status">
                <option value="all" {% if status == 'all' %}selected{% endif %}>All Tasks</option>
                <option value="pending" {% if status == 'pending' %}selected{% endif %}>Pending</option>
                <option value="completed" {% if status == 'completed' %}selected{% endif %}>Completed</option>
            </select>
            <button class="primary">Filter</button>
        </form>

        {% for task in tasks %}
        <div class="task">
            <div class="task-info">
                <div>
                    <div class="task-title {% if task['completed'] %}done{% endif %}">{{ task['title'] }}</div>
                    <div class="meta">
                        <span class="priority {{ task['priority'] }}">{{ task['priority'] }}</span>
                        &nbsp; {{ "Completed" if task['completed'] else "Pending" }}
                    </div>
                </div>
            </div>
            <div class="actions">
                <form method="post" action="{{ url_for('toggle_task', task_id=task['id']) }}">
                    <button class="complete">{{ "Undo" if task['completed'] else "Complete" }}</button>
                </form>
                <form method="post" action="{{ url_for('delete_task', task_id=task['id']) }}">
                    <button class="delete">Delete</button>
                </form>
            </div>
        </div>
        {% else %}
        <div class="empty">No tasks found. Add your first task!</div>
        {% endfor %}
    </section>
    <div class="footer">CloudTask · Built with Python, Flask & SQLite · AWS deployment planned</div>
</main>
</div>
</body>
</html>
"""

@app.get("/")
def home():
    search = request.args.get("search", "").strip()
    status = request.args.get("status", "all")
    if status not in ("all", "pending", "completed"):
        status = "all"

    with get_db() as conn:
        all_tasks = conn.execute("SELECT * FROM tasks").fetchall()
        sql = "SELECT * FROM tasks WHERE title LIKE ?"
        params = ["%" + search + "%"]
        if status != "all":
            sql += " AND completed = ?"
            params.append(1 if status == "completed" else 0)
        sql += " ORDER BY completed ASC, id DESC"
        tasks = conn.execute(sql, params).fetchall()

    total = len(all_tasks)
    completed = sum(bool(t["completed"]) for t in all_tasks)
    pending = total - completed
    high = sum(t["priority"] == "High" and not t["completed"] for t in all_tasks)
    percent = round(completed * 100 / total) if total else 0

    return render_template_string(
        PAGE, tasks=tasks, total=total, completed=completed,
        pending=pending, high=high, percent=percent,
        search=search, status=status
    )

@app.post("/add")
def add_task():
    title = request.form.get("title", "").strip()
    priority = request.form.get("priority", "Medium")
    if priority not in ("Low", "Medium", "High"):
        priority = "Medium"
    if title and len(title) <= 200:
        with get_db() as conn:
            conn.execute(
                "INSERT INTO tasks (title, priority, completed, created_at) VALUES (?, ?, 0, ?)",
                (title, priority, datetime.now().isoformat())
            )
    return redirect(url_for("home"))

@app.post("/toggle/<int:task_id>")
def toggle_task(task_id):
    with get_db() as conn:
        conn.execute(
            "UPDATE tasks SET completed = CASE WHEN completed = 1 THEN 0 ELSE 1 END WHERE id = ?",
            (task_id,)
        )
    return redirect(url_for("home"))

@app.post("/delete/<int:task_id>")
def delete_task(task_id):
    with get_db() as conn:
        conn.execute("DELETE FROM tasks WHERE id = ?", (task_id,))
    return redirect(url_for("home"))

if __name__ == "__main__":
    init_db()
    app.run(debug=True)
