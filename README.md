# Face-Attendence
FACE ATTENDANCE SYSTEM (IN / OUT)
=================================

A web-based attendance system that recognises students by face, records when they
enter (IN) and leave (OUT) the college, and gives day-wise and multi-day reports
with CSV download. Python (Flask + dlib) on the server, HTML / CSS / JavaScript in the browser.


FILES (keep all of them in one folder, all names in lowercase)
--------------------------------------------------------------
config.py          settings: ADMIN_PIN, LATE_AFTER, TOLERANCE, port
database.py        SQLite database: students, IN/OUT marking, reports
face_engine.py     face detection and recognition (dlib)
app.py             web routes (the server)
desktop_app.py     starts the server and opens it in its own app window
attendance.html   the whole user interface (HTML, CSS and JavaScript)
requirements.txt   libraries to install
accuracy_test.py   hypothesis test for the recognition accuracy
start_app.bat      double-click to start the app (Windows)
build_exe.bat      builds FaceAttendance.exe (Windows, optional)

The database file attendance_fr.db is created automatically on the first run.


INSTALL
-------
1. Install Python 3.10 or newer (tick "Add Python to PATH").
2. Open a terminal in the project folder and run:
       python -m pip install -r requirements.txt


RUN
---
Option A: double-click start_app.bat
          (or run: python desktop_app.py)
          The app opens in its own window using Edge or Chrome.

Option B: run   python app.py
          then open   http://127.0.0.1:5055   in Chrome or Edge.
          Keep the terminal window open while you use the page.

Allow the camera when the browser asks.


HOW TO USE
----------
Register student   Enter roll number, name and address, capture 3 to 5 photos
                   (straight, slightly left, slightly right), press Register.
Take attendance    Choose Entry (IN) at the gate in the morning and Exit (OUT)
                   when students leave. Look at the camera for 2 to 3 seconds.
                   The card shows name, roll number, address and times.
Records            Pick From and To dates (or Today, Last 3 days, Last 7 days,
                   This month). Views: Daily log, Summary, Day-wise grid.
                   Download CSV saves the view you are looking at.

Register student and Records ask for the admin PIN. Scanning at the gate needs no PIN.

Colours:  green = Present,  red = Absent,  orange = Late,  blue = buttons and info.


SETTINGS (config.py)
--------------------
ADMIN_PIN    default 1234. Change it before real use.
LATE_AFTER   default 09:30:00. An IN scan after this time is marked Late.
TOLERANCE    default 0.50. Lower (0.45) is stricter, higher (0.55) is easier.
PORT         default 5055.


MEASURING ACCURACY
------------------
Count how many scans recognised the right student, then run:
    python accuracy_test.py --correct 46 --total 50 --claimed 0.90
It prints the sample accuracy, p-values, a 95 percent interval and the decision.


TROUBLESHOOTING
---------------
Page does not load              Check that python app.py (or start_app.bat) is running.
Another page opens              Close old terminals; another program may use the port.
ImportError about a file name   Make sure config.py, database.py and face_engine.py are
                                spelled exactly like that, in lowercase, in one folder.
Camera does not start           Allow the camera in the browser, close other programs that
                                use it, and open the page in Chrome or Edge.
Real students show as Unknown   Register again with more photos in good light, or raise
                                TOLERANCE slightly.
Wrong people are accepted       Lower TOLERANCE and register with more photos.
dlib-bin will not install       Use Python 3.10 to 3.12.
Desktop app does not open       Read app_error.log in the project folder.


NOTES
-----
Only face encodings (lists of numbers) are stored, not photos.
There is no liveness detection, so a photo of a student may fool the camera.
