import json
import sqlite3
from datetime import date, datetime

from config import DB, LATE_AFTER


def db():
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    return con


def init_db():
    with db() as c:
        c.executescript("""
        CREATE TABLE IF NOT EXISTS students(roll TEXT PRIMARY KEY, name TEXT NOT NULL, address TEXT NOT NULL, encodings TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS daily(roll TEXT, day TEXT, in_time TEXT, out_time TEXT, PRIMARY KEY(roll, day));""")


def get_student(roll):
    with db() as c:
        return c.execute("SELECT roll, name, address FROM students WHERE roll=?", (roll,)).fetchone()


def list_students():
    with db() as c:
        return [dict(r) for r in c.execute("SELECT roll, name, address FROM students ORDER BY roll")]


def all_encodings():
    with db() as c:
        return [(r["roll"], json.loads(r["encodings"])) for r in c.execute("SELECT roll, encodings FROM students")]


def add_student(roll, name, address, encodings):
    try:
        with db() as c:
            c.execute("INSERT INTO students VALUES(?,?,?,?)", (roll, name, address, json.dumps(encodings)))
        return True
    except sqlite3.IntegrityError:
        return False


def delete_student(roll):
    with db() as c:
        for table in ("students", "daily"):
            c.execute(f"DELETE FROM {table} WHERE roll=?", (roll,))


def secs(t_in, t_out):
    if not (t_in and t_out):
        return 0
    return max(0, int((datetime.strptime(t_out, "%H:%M:%S") - datetime.strptime(t_in, "%H:%M:%S")).total_seconds()))


def fmt(sec):
    return f"{sec // 3600}h {sec % 3600 // 60}m"


def duration(t_in, t_out):
    return fmt(secs(t_in, t_out)) if (t_in and t_out) else ""


def mark_attendance(roll, mode):
    today, now = date.today().isoformat(), datetime.now().strftime("%H:%M:%S")
    s = get_student(roll)
    if not s:
        return None
    with db() as c:
        row = c.execute("SELECT * FROM daily WHERE roll=? AND day=?", (roll, today)).fetchone()
        if mode == "in":
            if row:
                code = "in_dup"
            else:
                c.execute("INSERT INTO daily VALUES(?,?,?,NULL)", (roll, today, now)); code = "in_ok"
        elif not row:
            code = "out_noin"
        elif row["out_time"] and secs(row["out_time"], now) < 60:
            code = "out_dup"
        else:
            c.execute("UPDATE daily SET out_time=? WHERE roll=? AND day=?", (now, roll, today)); code = "out_ok"
        row = c.execute("SELECT * FROM daily WHERE roll=? AND day=?", (roll, today)).fetchone()
    t_in, t_out = (row["in_time"], row["out_time"]) if row else ("", "")
    return dict(code=code, roll=roll, name=s["name"], address=s["address"], in_time=t_in, out_time=t_out,
                duration=duration(t_in, t_out), late=bool(t_in) and t_in > LATE_AFTER)


def build_report(start, end):
    """Everything for a date range: day-by-day log + per-student totals across days."""
    with db() as c:
        studs = [dict(r) for r in c.execute("SELECT roll,name,address FROM students ORDER BY roll")]
        recs = [dict(r) for r in c.execute("SELECT * FROM daily WHERE day BETWEEN ? AND ? ORDER BY day, in_time", (start, end))]
    days = sorted({r["day"] for r in recs})
    info = {s["roll"]: s for s in studs}
    by_roll, log = {}, []
    for r in recs:
        if r["roll"] not in info:
            continue
        by_roll.setdefault(r["roll"], {})[r["day"]] = r
        s = info[r["roll"]]
        log.append(dict(day=r["day"], roll=s["roll"], name=s["name"], address=s["address"], in_time=r["in_time"],
                        out_time=r["out_time"] or "", duration=duration(r["in_time"], r["out_time"]),
                        status="Left" if r["out_time"] else "Inside", late=r["in_time"] > LATE_AFTER))
    for s in studs:
        mine = by_roll.get(s["roll"], {})
        s["records"] = {d: {"in": r["in_time"], "out": r["out_time"] or "", "duration": duration(r["in_time"], r["out_time"]),
                            "late": r["in_time"] > LATE_AFTER}
                        for d, r in mine.items()}
        s["present"], s["days"] = len(mine), len(days)
        s["percent"] = round(100 * len(mine) / len(days)) if days else 0
        s["total_time"] = fmt(sum(secs(r["in_time"], r["out_time"]) for r in mine.values()))
        s["no_exit"] = sum(1 for r in mine.values() if not r["out_time"])
        s["late_days"] = sum(1 for r in mine.values() if r["in_time"] > LATE_AFTER)
    return dict(start=start, end=end, days=days, students=studs, log=log)
