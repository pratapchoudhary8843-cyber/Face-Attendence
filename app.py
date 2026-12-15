import csv
import hmac
import io
import os
from datetime import date
from functools import wraps

from flask import Flask, Response, jsonify, request, send_from_directory, session

import config
import database
import face_engine

app = Flask(__name__)
app.secret_key = config.SECRET_KEY


def admin_only(f):
    @wraps(f)
    def wrapper(*args, **kwargs):
        if not session.get("admin"):
            return jsonify(error="login required"), 401
        return f(*args, **kwargs)
    return wrapper


def get_range():
    try:
        start = date.fromisoformat(request.args.get("from") or request.args.get("date") or date.today().isoformat())
        end = date.fromisoformat(request.args.get("to") or request.args.get("date") or start.isoformat())
    except ValueError:
        start = end = date.today()
    if start > end:
        start, end = end, start
    return start.isoformat(), end.isoformat()


def make_csv(kind, rep):
    buf = io.StringIO(); w = csv.writer(buf)
    if kind == "summary":
        w.writerow(["Roll", "Name", "Address", "Days present", "Absent days", "College days", "Attendance %", "Total time inside", "Days without OUT", "Late days"])
        for s in rep["students"]:
            w.writerow([s["roll"], s["name"], s["address"], s["present"], s["days"] - s["present"], s["days"], f'{s["percent"]}%', s["total_time"], s["no_exit"], s["late_days"]])
    elif kind == "grid":
        w.writerow(["Roll", "Name", "Address", *rep["days"], "Days present", "Attendance %"])
        for s in rep["students"]:
            cells = []
            for d in rep["days"]:
                r = s["records"].get(d)
                cells.append((f'P ({r["in"]} - {r["out"] or "no exit"})' + (" LATE" if r["late"] else "")) if r else "A")
            w.writerow([s["roll"], s["name"], s["address"], *cells, s["present"], f'{s["percent"]}%'])
    else:
        w.writerow(["Date", "Roll", "Name", "Address", "In", "Out", "Time inside", "Status", "Arrival"])
        for r in rep["log"]:
            w.writerow([r["day"], r["roll"], r["name"], r["address"], r["in_time"], r["out_time"], r["duration"], r["status"], "Late" if r["late"] else "On time"])
    return "\ufeff" + buf.getvalue()


@app.get("/ping")
def ping():
    return "Face Attendance server OK"


@app.get("/")
def index():
    if not os.path.exists(os.path.join(config.BASE, "attendance.html")):
        return "attendance.html not found next to app.py: " + config.BASE, 404
    resp = send_from_directory(config.BASE, "attendance.html")
    resp.headers["Cache-Control"] = "no-store"
    return resp


@app.post("/api/login")
def login():
    pin = str((request.get_json(force=True) or {}).get("pin", ""))
    if hmac.compare_digest(pin, config.ADMIN_PIN):
        session["admin"] = True
        return jsonify(ok=True)
    return jsonify(error="Wrong PIN."), 403


@app.get("/api/auth")
@admin_only
def auth():
    return jsonify(ok=True)


@app.post("/api/register")
@admin_only
def register():
    d = request.get_json(force=True)
    roll, name, addr = (d.get("roll") or "").strip(), (d.get("name") or "").strip(), (d.get("address") or "").strip()
    if not (roll and name and addr):
        return jsonify(error="Roll number, name and address are all required."), 400
    if len(roll) > 20 or len(name) > 80 or len(addr) > 200:
        return jsonify(error="Roll (max 20), name (max 80) or address (max 200) is too long."), 400
    encs = face_engine.encodings_from_photos(d.get("images", []))
    if len(encs) < 2:
        return jsonify(error="Need at least 2 clear photos with ONE face. Face the camera in good light and retake."), 422
    other, _ = face_engine.best_match(encs[0])
    if other and other != roll:
        return jsonify(error=f"This face is already registered under roll {other}."), 409
    if not database.add_student(roll, name, addr, encs):
        return jsonify(error=f"Roll number {roll} is already registered."), 409
    face_engine.load_known()
    return jsonify(ok=True, message=f"{name} registered with {len(encs)} face samples.")


@app.get("/api/students")
@admin_only
def students():
    return jsonify(database.list_students())


@app.delete("/api/students/<roll>")
@admin_only
def delete_student(roll):
    database.delete_student(roll)
    face_engine.load_known()
    return jsonify(ok=True)


@app.post("/api/recognize")
def recognize():
    """Only identifies faces - nothing is saved here."""
    faces = []
    for f in face_engine.identify(request.get_json(force=True)["image"]):
        item = {"box": f["box"], "known": False}
        s = database.get_student(f["roll"]) if f["roll"] else None
        if s:
            item.update(known=True, roll=s["roll"], name=s["name"], address=s["address"],
                        confidence=round(max(0, min(100, 100 - f["dist"] / 0.6 * 50))))
        faces.append(item)
    return jsonify(faces=faces)


@app.post("/api/mark")
def mark():
    d = request.get_json(force=True)
    result = database.mark_attendance(d.get("roll"), d.get("mode"))
    if result is None:
        return jsonify(error="Unknown student"), 404
    return jsonify(result)


@app.get("/api/report")
@admin_only
def report():
    return jsonify(database.build_report(*get_range()))


@app.get("/api/export")
@admin_only
def export():
    start, end = get_range()
    kind = request.args.get("type", "detail")
    name = f"attendance_{kind}_{start}" + (f"_to_{end}" if end != start else "") + ".csv"
    return Response(make_csv(kind, database.build_report(start, end)), mimetype="text/csv; charset=utf-8",
                    headers={"Content-Disposition": f"attachment; filename={name}"})


if __name__ == "__main__":
    database.init_db()
    face_engine.load_known()
    print(f"\nOpen this in your browser:  http://{config.HOST}:{config.PORT}\n(keep this window open)\n")
    app.run(host=config.HOST, port=config.PORT, debug=False)
