import sqlite3
from datetime import datetime, date
import os

DB = os.path.join(os.path.dirname(__file__), 'database.db')

schema = '''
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
'''

seed_tasks = [
    ("4-4-Breathing", "Breathe in for 4s, hold 4s, breathe out 4s. Repeat for the duration.", 30),
    ("Grounding 5-4-3-2-1", "Identify 5 things you can see, 4 you can touch, 3 you can hear, 2 you can smell, 1 you can taste.", 45),
    ("Box Breathing", "Inhale 4s, hold 4s, exhale 4s, hold 4s. Keep steady.", 60),
    ("Quick Muscle Relax",
     "Tense each major muscle group for 5s then release. Head -> Toes.", 45),
    ("Mindful Focus", "Close eyes and focus on one sound. If your mind wanders, bring it back gently.", 60)
]


def init_db(db_path=None):
    db = db_path or DB
    conn = sqlite3.connect(db)
    cur = conn.cursor()
    cur.executescript(schema)
    # Seed tasks if none
    cur.execute('SELECT COUNT(*) FROM tasks')
    if cur.fetchone()[0] == 0:
        cur.executemany(
            'INSERT INTO tasks (title, description, duration_seconds) VALUES (?, ?, ?)', seed_tasks)
    # Ensure single user_stats row
    cur.execute('SELECT COUNT(*) FROM user_stats')
    if cur.fetchone()[0] == 0:
        cur.execute('INSERT INTO user_stats (id, last_activity_date, streak_count, completions) VALUES (1, ?, 0, 0)',
                    (date.today().isoformat(),))
    conn.commit()
    conn.close()


if __name__ == '__main__':
    init_db()
    print('Database initialized at', DB)
