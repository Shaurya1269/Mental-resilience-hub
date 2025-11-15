from flask import Flask, render_template, jsonify, request
import sqlite3
import os
from datetime import date, datetime, timedelta

# Local DB path
ROOT = os.path.dirname(__file__)
DB = os.path.join(ROOT, 'database.db')

# Try to import initializer from init_db
try:
    from init_db import init_db
except Exception:
    def init_db(db_path=None):
        db = db_path or DB
        conn = sqlite3.connect(db)
        conn.executescript('''
		CREATE TABLE IF NOT EXISTS tasks (
		  id INTEGER PRIMARY KEY AUTOINCREMENT,
		  title TEXT NOT NULL,
		  description TEXT NOT NULL,
		  duration_seconds INTEGER DEFAULT 30
		);

		CREATE TABLE IF NOT EXISTS user_stats (
		  id INTEGER PRIMARY KEY CHECK (id = 1),
		  last_activity_date TEXT,
		  streak_count INTEGER DEFAULT 0,
		  completions INTEGER DEFAULT 0
		);
		''')
        conn.commit()
        conn.close()


def get_db_conn():
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    return conn


# Ensure DB exists and is properly initialized
# init_db is idempotent - safe to call multiple times
init_db(DB)

app = Flask(__name__, static_folder='static', template_folder='templates')


@app.route('/')
def index():
    return render_template('index.html')


@app.route('/api/tasks')
def api_tasks():
    conn = get_db_conn()
    cur = conn.cursor()
    cur.execute('SELECT id,title,description,duration_seconds FROM tasks')
    rows = cur.fetchall()
    tasks = [dict(r) for r in rows]
    conn.close()
    return jsonify(tasks)


@app.route('/api/stats')
def api_stats():
    conn = get_db_conn()
    cur = conn.cursor()
    cur.execute(
        'SELECT streak_count,completions,last_activity_date FROM user_stats WHERE id=1')
    r = cur.fetchone()
    if r:
        res = dict(r)
    else:
        res = {'streak_count': 0, 'completions': 0, 'last_activity_date': None}
    conn.close()
    return jsonify(res)


@app.route('/api/complete_task', methods=['POST'])
def complete_task():
    payload = request.get_json() or {}
    task_id = payload.get('task_id')
    today = date.today()
    conn = get_db_conn()
    cur = conn.cursor()
    
    # Ensure user_stats row exists
    cur.execute('SELECT COUNT(*) FROM user_stats WHERE id=1')
    if cur.fetchone()[0] == 0:
        cur.execute('INSERT INTO user_stats (id, last_activity_date, streak_count, completions) VALUES (1, ?, 0, 0)',
                    (today.isoformat(),))
        conn.commit()
    
    cur.execute(
        'SELECT last_activity_date, streak_count FROM user_stats WHERE id=1')
    row = cur.fetchone()
    last = row['last_activity_date'] if row else None
    streak = row['streak_count'] if row else 0
    last_date = None
    if last:
        try:
            # Parse ISO date string (YYYY-MM-DD)
            last_date = date.fromisoformat(last)
        except (ValueError, AttributeError):
            try:
                last_date = datetime.fromisoformat(last).date()
            except Exception:
                last_date = None

    if last_date == today:
        new_streak = streak
    elif last_date == (today - timedelta(days=1)):
        new_streak = streak + 1
    else:
        new_streak = 1

    # increment completions and set new streak/last_activity_date
    cur.execute('UPDATE user_stats SET last_activity_date=?, streak_count=?, completions = completions + 1 WHERE id=1',
                (today.isoformat(), new_streak))
    conn.commit()
    cur.execute('SELECT streak_count, completions FROM user_stats WHERE id=1')
    updated = cur.fetchone()
    resp = {'streak_count': updated['streak_count'],
            'completions': updated['completions']}
    conn.close()
    return jsonify(resp)


if __name__ == '__main__':
    app.run(debug=True, port=5000)
