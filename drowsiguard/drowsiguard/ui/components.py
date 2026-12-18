
import base64
import math
import time

from .. import config
from . import theme as t
from .theme import one_line


def hero(chips):
    return one_line(
        '<div class="hero"><div><h1>DrowsiGuard</h1>'
        "<p>Personalised driver drowsiness detection from eyes, yawning, head pose and machine learning</p></div>%s</div>" % chips)


def chips(driver, backend, preset, running, record_mode, rec_count):
    items = [driver or "Driver",
             '<span class="livedot"></span>LIVE' if running else "Camera off",
             backend, "Sensitivity: " + preset]
    html = "".join('<span class="chip">%s</span>' % c for c in items)
    if running and record_mode != "Off":
        html += '<span class="chip rec">REC %s: %d rows</span>' % (record_mode.replace("Record as ", ""), rec_count)
    return '<div class="chips">%s</div>' % html


def idle_video():
    return one_line(
        '<div class="idle"><div class="t">Camera preview</div>'
        '<div class="s">Tick "Start monitoring" in the sidebar to begin</div></div>')


def _gauge(score, level):
    color = t.LEVEL_COLOR[level]
    length = 282.74
    filled = max(score / 100 * length, 0.1)
    ticks = ""
    for i in range(11):
        a = math.pi * (1 - i / 10)
        ticks += '<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="#6f6479" stroke-width="1"/>' % (
            100 + 74 * math.cos(a), 105 - 74 * math.sin(a), 100 + 68 * math.cos(a), 105 - 68 * math.sin(a))
    svg = (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 200 135">'
        '<defs><linearGradient id="g" x1="0" x2="1" y1="0" y2="0">'
        '<stop offset="0" stop-color="%s"/><stop offset="0.5" stop-color="%s"/><stop offset="1" stop-color="%s"/>'
        "</linearGradient></defs>"
        '<path d="M 10 105 A 90 90 0 0 1 190 105" fill="none" stroke="%s" stroke-width="14" stroke-linecap="round"/>'
        '<path d="M 10 105 A 90 90 0 0 1 190 105" fill="none" stroke="url(#g)" stroke-width="14" stroke-linecap="round" stroke-dasharray="%.1f %.1f"/>'
        "%s"
        '<text x="100" y="86" text-anchor="middle" font-size="40" font-weight="800" fill="%s" font-family="Arial">%d</text>'
        '<text x="100" y="104" text-anchor="middle" font-size="10" fill="%s" font-family="Arial">out of 100</text>'
        '<text x="100" y="126" text-anchor="middle" font-size="13" font-weight="700" fill="%s" font-family="Arial">FATIGUE LEVEL: %s</text>'
        '<text x="10" y="122" font-size="9" fill="%s" font-family="Arial">0</text>'
        '<text x="182" y="122" font-size="9" fill="%s" font-family="Arial">100</text></svg>'
    ) % (t.GREEN, t.AMBER, t.RED, t.SURFACE_ALT, filled, length, ticks, t.TEXT, int(score), t.MUTED,
         color, level.upper(), t.MUTED, t.MUTED)
    b64 = base64.b64encode(svg.encode()).decode()
    return '<img src="data:image/svg+xml;base64,%s" style="width:100%%;max-width:380px;display:block;margin:0 auto;">' % b64


def _bar(label, text, fraction, color):
    pct = max(0.0, min(fraction, 1.0)) * 100
    return ('<div class="bar-row"><div class="bar-top"><span>%s</span><span>%s</span></div>'
            '<div class="bar-bg"><div class="bar-fill" style="width:%.0f%%;background:%s;"></div></div></div>'
            % (label, text, pct, color))


def recommendation(snap):
    if snap["status"] == "READY":
        return ("Press <b>Start monitoring</b> in the sidebar. Sit upright, keep your face in view of the camera "
                "and look ahead normally during the calibration.")
    if snap["calibrating"]:
        if snap.get("cal_phase") == "closed":
            return ("<b>Step 2 of 2.</b> Close your eyes gently and keep them closed until the bar finishes. "
                    "This teaches the system how your closed eyes look.")
        return ("<b>Step 1 of 2.</b> Look straight at the camera with relaxed, open eyes. "
                "The system learns your normal eyes, mouth and head position.")
    if snap["status"] == "NO FACE":
        return "Your face is not visible. Move so that your whole face is in front of the camera with good lighting."
    if snap["level"] == "High" or snap["alert_level"] == 2:
        return "<b>High fatigue detected.</b> Stop driving as soon as it is safe and rest for at least 15 to 20 minutes."
    if snap["level"] == "Medium":
        return "<b>Early signs of fatigue.</b> Plan a short break soon. Fresh air, water or a short walk can help."
    return "You look alert. Keep your posture, stay hydrated and take a break at least every two hours."


def status_panel(snap):
    color = t.STATUS_COLOR.get(snap["status"], t.ROSE)
    badge = ('<span class="badge" style="background:%s22;color:%s;border:1px solid %s;">%s</span>'
             % (color, color, color, snap["status"]))
    return one_line('<div class="card fill"><h4>Driver status</h4><div style="text-align:center;margin-bottom:8px;">%s</div>%s'
                    '<div class="tip" style="margin-top:10px;">%s</div></div>'
                    % (badge, _gauge(snap["score"], snap["level"]), recommendation(snap)))


def signals_panel(snap, engine):
    limit = config.EYES_CLOSED_ALARM_SECONDS
    yawns, nods = len(engine.yawn_times), len(engine.nod_times)
    html = _bar("Eye closure (PERCLOS, last 60 s)", "%d%%" % (snap["perclos"] * 100), snap["perclos"] / 0.30, t.GOLD)
    html += _bar("Eyes closed right now", "%.1f s / %.1f s" % (snap["closed_secs"], limit), snap["closed_secs"] / limit, t.RED)
    html += _bar("Yawns (last 5 min)", str(yawns), yawns / 3.0, t.AMBER)
    html += _bar("Head nods (last 2 min)", str(nods), nods / 3.0, t.ROSE)
    return one_line('<div class="card fill"><h4>Fatigue signals</h4>%s</div>' % html)


def trip_panel(engine, break_min):
    summary = engine.summary()
    elapsed = time.time() - engine.session_start
    clock = "%02d:%02d:%02d" % (elapsed // 3600, (elapsed % 3600) // 60, elapsed % 60)
    if engine.timeline:
        grade = summary["grade"]
        color, score, label = t.GRADE_COLOR[grade], summary["safety"], t.GRADE_TEXT[grade]
    else:
        grade, color, score, label = "-", t.NEUTRAL, "--", "No data yet"
    if break_min > 0:
        brk = "%d min" % math.ceil(break_min - (elapsed / 60.0) % break_min)
    else:
        brk = "Off"
    circle = ('<div class="grade" style="border:3px solid %s;background:%s1f;"><div class="g" style="color:%s;">%s</div>'
              '<div class="s">%s/100</div></div>' % (color, color, color, grade, score))
    items = [("Safety rating", label, color), ("Trip time", clock, t.TEXT), ("Next break reminder", brk, t.TEXT),
             ("Alarms this session", str(engine.alarms), t.RED if engine.alarms else t.TEXT)]
    cells = "".join('<div class="tcell"><div class="tl">%s</div><div class="tv" style="color:%s;">%s</div></div>' % i for i in items)
    return one_line('<div class="card trip-wide">%s%s</div>' % (circle, cells))


def kpi_panel(snap, engine, model_name, ml_text):
    minutes = max((time.time() - engine.session_start) / 60.0, 0.1)
    items = [("EAR", "%.2f" % snap["ear"], t.GOLD), ("MAR", "%.2f" % snap["mar"], t.ROSE),
             ("Blinks", snap["blinks"], t.GOLD), ("Blinks / min", "%.1f" % (snap["blinks"] / minutes), t.GOLD),
             ("Yawns", snap["yawns"], t.AMBER), ("Head nods", snap["nods"], t.ROSE),
             ("Alarms", snap["alarms"], t.RED), ("Head deviation", "%d\u00b0" % snap["head_dev"], t.NEUTRAL)]
    cells = "".join('<div class="kpi" style="border-top:3px solid %s;"><div class="v">%s</div><div class="l">%s</div></div>'
                    % (c, v, l) for l, v, c in items)
    ml = ('<div class="kpi" style="grid-column: span 4;border-top:3px solid %s;"><div class="l">ML classifier (%s)</div>'
          '<div class="v" style="font-size:20px;">%s</div></div>' % (t.PLUM, model_name, ml_text))
    return one_line('<div class="kpis fill">%s%s</div>' % (cells, ml))


def banner(snap, break_msg=None, muted=False):
    if snap["alert_level"] == 2:
        note = " (sound is muted)" if muted else ""
        return '<div class="alertbox alert-red">DROWSINESS DETECTED: PLEASE TAKE A REST%s</div>' % note
    if snap["alert_level"] == 1:
        return '<div class="alertbox alert-orange">Signs of fatigue detected: stay focused</div>'
    if break_msg:
        return '<div class="alertbox alert-break">%s</div>' % break_msg
    if snap["status"] == "CALIBRATING":
        if snap.get("cal_phase") == "closed":
            return '<div class="alertbox alert-orange">STEP 2 OF 2: CLOSE YOUR EYES GENTLY NOW</div>'
        return '<div class="alertbox alert-info">Step 1 of 2: look at the camera with normal, open eyes</div>'
    if snap["status"] == "READY":
        return '<div class="alertbox alert-info">Ready. Start monitoring from the sidebar</div>'
    return '<div class="alertbox alert-ok">Driver looks alert</div>'


_EVENT_COLORS = [("ALARM", t.RED), ("Eyes", t.AMBER), ("Yawn", t.GOLD), ("Head", t.ROSE),
                 ("level", t.PLUM), ("Calibration", t.GOLD), ("Break", t.GREEN)]


def events_panel(rows):
    if not rows:
        return '<div class="card"><h4>Event timeline</h4><div class="tip">No events yet.</div></div>'
    items = ""
    for stamp, text in rows[:8]:
        color = next((c for key, c in _EVENT_COLORS if key in text), t.NEUTRAL)
        items += ('<div class="event"><div class="dot" style="background:%s;"></div>'
                  '<div class="time">%s</div><div>%s</div></div>' % (color, stamp, text))
    return one_line('<div class="card"><h4>Event timeline</h4>%s</div>' % items)


def note_card(title, body, extra_class=""):
    return one_line('<div class="card %s"><h4>%s</h4><div class="tip">%s</div></div>' % (extra_class, title, body))
