
import base64
import html as htmllib
from datetime import datetime

import pandas as pd

from .. import config, dataset, database
from . import theme as t

SESSION_COLUMNS = ["Session", "Driver", "Duration (s)", "Blinks", "Yawns", "Head nods",
                   "Alarms", "Max fatigue", "Avg fatigue", "Safety", "Grade"]


def session_report(driver, summary, events):
    rows = "".join("<tr><td>%s</td><td>%s</td></tr>" % (a, htmllib.escape(b)) for a, b in events)
    facts = [("Driver", htmllib.escape(driver)), ("Date", datetime.now().strftime("%Y-%m-%d %H:%M")),
             ("Duration (sec)", summary["duration_sec"]), ("Blinks", summary["blinks"]),
             ("Yawns", summary["yawns"]), ("Head nods", summary["head_nods"]), ("Alarms", summary["alarms"]),
             ("Maximum fatigue score", summary["max_score"]), ("Average fatigue score", summary["avg_score"]),
             ("Seconds in Low / Medium / High", "%s / %s / %s" % (summary["sec_low"], summary["sec_medium"], summary["sec_high"])),
             ("Safety score", "%s / 100 (grade %s)" % (summary["safety"], summary["grade"]))]
    cells = "".join("<tr><td>%s</td><td><b>%s</b></td></tr>" % kv for kv in facts)
    css = ("body{font-family:Arial,sans-serif;margin:40px;color:#241c2b}h1{color:%s}"
           "table{border-collapse:collapse;width:100%%;margin-bottom:24px}td,th{border:1px solid #d9cfe0;padding:8px 12px;text-align:left}"
           "th{background:#efe6f3}" % t.PLUM)
    return ("<html><head><meta charset='utf-8'><title>Session report</title><style>%s</style></head><body>"
            "<h1>DrowsiGuard Session Report</h1><table>%s</table><h2>Event log</h2>"
            "<table><tr><th>Time</th><th>Event</th></tr>%s</table></body></html>" % (css, cells, rows))


def _image(path, width="46%"):
    if not path.exists():
        return ""
    b64 = base64.b64encode(path.read_bytes()).decode()
    return '<img src="data:image/png;base64,%s" style="width:%s;margin:6px;">' % (b64, width)


_BODY = """
<h2 class="s">1. Introduction and problem statement</h2>
<p>Drowsy driving is a major cause of road accidents, especially for long-distance, truck, bus and night drivers. Fatigue slows reaction time and reduces attention, and drivers often do not realise how tired they are until it is too late. This project watches the driver's face through a webcam in real time and warns the driver before an accident can happen.</p>
<h2 class="s">2. Objectives</h2>
<ol><li>Apply computer vision techniques to face and eye analysis.</li>
<li>Detect eye closure, yawning and head nodding in real time.</li>
<li>Train and evaluate machine learning models (Random Forest and SVM) that classify the driver as Alert or Drowsy.</li>
<li>Raise a timely audio and visual alert when fatigue is detected.</li>
<li>Present results through a live dashboard, graphs, confusion matrices and session reports.</li>
<li>Personalise detection to each driver with a calibration step instead of one fixed threshold.</li></ol>
<h2 class="s">3. Scope</h2>
<p><b>Included:</b> webcam capture, facial landmark detection, eye closure (EAR and PERCLOS), yawning (MAR) and head nod detection, personalised calibration, fatigue score, machine learning classifier, alerts, dashboard, session history and reports. <b>Not included:</b> integration with real vehicles, GPS tracking, drowsiness caused by medical conditions, vehicle control and a mobile application.</p>
<h2 class="s">4. System design and methodology</h2>
<p>Pipeline: webcam frame, face landmarks, feature extraction (EAR, MAR, head pose), personal calibration, fatigue score, machine learning classification, then alerts and logging.</p>
<h3>4.1 Facial landmarks</h3>
<p>Landmarks of the eyes, mouth and face are extracted with MediaPipe Face Mesh. If MediaPipe cannot run, the system falls back to the OpenCV LBF 68-point model. All video is processed locally.</p>
<h3>4.2 Features</h3>
<ul><li><b>Eye Aspect Ratio (EAR)</b> = (|p2-p6| + |p3-p5|) / (2 |p1-p4|), computed from six eye landmarks. It drops when the eye closes.</li>
<li><b>PERCLOS</b> is the percentage of frames with closed eyes in the last 60 seconds, a standard drowsiness measure.</li>
<li><b>Mouth Aspect Ratio (MAR)</b> = mean vertical lip distance / mouth width. A wide open mouth for 1.5 seconds is counted as a yawn.</li>
<li><b>Head deviation</b> is the change of head pitch from the driver's normal position. More than 18 degrees for one second is counted as a head nod.</li></ul>
<h3>4.3 Personalised calibration</h3>
<p>Every face is different, so one fixed EAR threshold does not suit everyone. The system measures the driver's open-eye EAR, mouth and head position (step 1) and the closed-eye EAR (step 2), then places the personal eye threshold between them. The sensitivity setting (Relaxed, Balanced, Strict) moves this threshold.</p>
<h3>4.4 Fatigue score and alerts</h3>
<p>The fatigue score (0 to 100) combines PERCLOS (up to 40 points), current eye-closure time (25), recent yawns (20) and recent head nods (15). Levels: Low below 30, Medium 30 to 59, High 60 and above. A soft beep sounds from score 50. A loud alarm, flashing banner and snapshot are triggered when the eyes stay closed for 2 seconds or the score reaches 75. A session safety score (0 to 100) graded A to D is derived from the average fatigue, time at High level and number of alarms.</p>
<h3>4.5 Machine learning</h3>
<p>A Random Forest and an SVM (RBF kernel) are trained on five features: EAR, MAR, PERCLOS, head deviation and EAR ratio, using an 80/20 train/test split. The model with the better F1-score is saved and its prediction is shown live in the dashboard.</p>
<h2 class="s">5. Tools and technologies</h2>
<p>Python, OpenCV, MediaPipe Face Mesh, NumPy, Pandas, scikit-learn, Matplotlib, Seaborn, Plotly, Streamlit, SQLite and Joblib.</p>
<h2 class="s">6. Dataset</h2>
<p>The dataset was recorded with the project's own data collection mode. It contains <b>@@ROWS@@</b> rows (<b>@@ALERT@@</b> Alert and <b>@@DROWSY@@</b> Drowsy) from <b>@@PERSONS@@</b> person(s). Each row holds EAR, MAR, PERCLOS, head deviation and EAR ratio with the label Alert (0) or Drowsy (1). Drowsy samples were acted (slow long eye closing, yawning, head nodding), not recorded from truly sleepy drivers.</p>
<h2 class="s">7. Results</h2>
@@RESULTS@@
<h2 class="s">8. Live testing sessions</h2>
@@SESSIONS@@
<h2 class="s">9. Limitations and future work</h2>
<ul><li>Drowsy data is acted, so real-world accuracy can differ from the test results.</li>
<li>Very low light, strong glare, sunglasses and extreme head angles reduce landmark quality.</li>
<li>The system does not control the vehicle and is not a certified safety device.</li>
<li>Future work: infrared camera for night driving, a larger multi-driver dataset, deep learning models, a mobile application and fleet-level dashboards.</li></ul>
<h2 class="s">10. Conclusion</h2>
<p>The project delivers a working real-time drowsiness detection system with personalised calibration, a multi-signal fatigue score, a machine learning classifier, escalating alerts and a complete dashboard with reports. @@CONCLUSION@@</p>
"""

_CSS = ("body{font-family:Arial,Helvetica,sans-serif;color:#241c2b;margin:0;line-height:1.6}"
        ".page{max-width:900px;margin:0 auto;padding:40px 48px}"
        ".cover{text-align:center;padding:120px 0 80px 0;border-bottom:4px solid %(rose)s;page-break-after:always}"
        ".cover h1{font-size:34px;color:%(plum)s;margin-bottom:8px}.cover h2{font-weight:400;color:#5d5066}"
        "h2.s{color:%(plum)s;border-bottom:2px solid #e3d3ea;padding-bottom:4px;margin-top:34px}h3{color:#8d3a78}"
        "table.t{border-collapse:collapse;width:100%%;margin:10px 0;font-size:14px}"
        "table.t th{background:#efe6f3;text-align:left;padding:8px;border:1px solid #d9cfe0}"
        "table.t td{padding:8px;border:1px solid #e6dcec}"
        "@media print{.page{padding:0}h2.s{page-break-after:avoid}img{page-break-inside:avoid}}") % {"rose": t.ROSE, "plum": t.PLUM}


def project_report(info):
    esc = htmllib.escape
    n_alert, n_drowsy = dataset.counts()
    metrics_path = config.RESULTS_DIR / "metrics.csv"
    compare_path = config.RESULTS_DIR / "threshold_comparison.csv"

    if metrics_path.exists():
        metrics = pd.read_csv(metrics_path)
        best = metrics.sort_values("F1-score", ascending=False).iloc[0]
        results = metrics.to_html(index=False, border=0, classes="t")
        results += "".join(_image(config.RESULTS_DIR / n) for n in
                           ["confusion_Random_Forest.png", "confusion_SVM.png", "feature_importance.png", "model_comparison.png"])
        if compare_path.exists():
            results += "<h3>Fixed threshold vs personalised threshold</h3>" + pd.read_csv(compare_path).to_html(index=False, border=0, classes="t")
            results += _image(config.RESULTS_DIR / "threshold_comparison.png", "70%")
        conclusion = ("On the held-out test set (20%% of %d rows) the best model was <b>%s</b> with accuracy %.1f%%, "
                      "precision %.1f%%, recall %.1f%% and F1-score %.1f%%."
                      % (n_alert + n_drowsy, best["Model"], best["Accuracy"] * 100, best["Precision"] * 100,
                         best["Recall"] * 100, best["F1-score"] * 100))
    else:
        results = "<p><i>The models have not been trained yet. Train them in the dashboard (Model Results tab) and generate this report again.</i></p>"
        conclusion = "Model results are not available yet."

    sessions = database.get_sessions(10)
    if sessions:
        sessions_html = pd.DataFrame(sessions, columns=SESSION_COLUMNS).to_html(index=False, border=0, classes="t")
    else:
        sessions_html = "<p><i>No monitoring sessions have been saved yet.</i></p>"

    cover = ('<div class="cover"><h1>Driver Drowsiness Detection System Using Computer Vision</h1>'
             '<h2>Artificial Intelligence Lab Project Report</h2><br><br>'
             '<p><b>Student:</b> %s<br><b>Roll number:</b> %s<br><b>Course:</b> %s<br><b>Instructor:</b> %s<br><b>Date:</b> %s</p></div>'
             % (esc(info["name"]), esc(info["roll"]), esc(info["course"]), esc(info["teacher"]),
                datetime.now().strftime("%d %B %Y")))
    body = (_BODY.replace("@@ROWS@@", str(n_alert + n_drowsy)).replace("@@ALERT@@", str(n_alert))
            .replace("@@DROWSY@@", str(n_drowsy)).replace("@@PERSONS@@", str(dataset.person_count()))
            .replace("@@RESULTS@@", results).replace("@@SESSIONS@@", sessions_html).replace("@@CONCLUSION@@", conclusion))
    return ("<html><head><meta charset='utf-8'><title>Project Report</title><style>%s</style></head><body>%s<div class='page'>%s</div></body></html>"
            % (_CSS, cover, body))
