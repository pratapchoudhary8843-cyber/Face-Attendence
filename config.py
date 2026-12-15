import os

BASE = os.path.dirname(os.path.abspath(__file__))
DB = os.path.join(BASE, "attendance_fr.db")
HOST, PORT = "127.0.0.1", 5055

TOLERANCE = 0.50
LATE_AFTER = "09:30:00"

ADMIN_PIN = os.environ.get("ADMIN_PIN", "1234")
SECRET_KEY = os.environ.get("SECRET_KEY", "change-this-secret-key")
