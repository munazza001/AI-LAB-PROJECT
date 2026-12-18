
import glob
import os
import time
from datetime import datetime

import cv2
import joblib
import pandas as pd
import streamlit as st

from drowsiguard import alarm, config, database, dataset
from drowsiguard.detector import FaceTracker, compute_features, draw_overlay, enhance_low_light, open_camera
from drowsiguard.engine import DrowsinessEngine
from drowsiguard.ui import charts, components as ui, hud, reports, theme

st.set_page_config(page_title="DrowsiGuard | Driver Drowsiness Detection", layout="wide")
st.markdown(theme.CSS, unsafe_allow_html=True)

PRESETS = {"Relaxed": (0.70, 3.0), "Balanced": (0.75, 2.0), "Strict": (0.80, 1.5)}
HISTORY_COLUMNS = ["Session", "Driver", "Duration (s)", "Blinks", "Yawns", "Head nods",
                   "Alarms", "Max score", "Avg score", "Safety", "Grade"]

database.init_db()
alarm.make_sounds()

if "engine" not in st.session_state:
    st.session_state.engine = DrowsinessEngine()
    st.session_state.session_id = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    st.session_state.engine_name = "-"
    st.session_state.break_n = 0
    st.session_state.preset = "Balanced"
engine = st.session_state.engine
session_id = st.session_state.session_id


@st.cache_resource
def load_model():
    return joblib.load(config.MODEL_FILE) if config.MODEL_FILE.exists() else None


def snapshot_prefix(sid):
    return str(config.SNAPSHOT_DIR / sid.replace(":", "-").replace(" ", "_"))


def save_snapshot(frame, sid):
    config.SNAPSHOT_DIR.mkdir(exist_ok=True)
    cv2.imwrite("%s_%s.jpg" % (snapshot_prefix(sid), datetime.now().strftime("%H-%M-%S")), frame)


def ml_predict(model_info, snap):
    if model_info is None:
        return None, "Not trained yet"
    if snap["calibrating"] or snap["status"] in ("NO FACE", "READY"):
        return None, "-"
    row = pd.DataFrame([[snap[f] for f in model_info["features"]]], columns=model_info["features"])
    prob = float(model_info["model"].predict_proba(row)[0][1])
    return prob, ("Drowsy" if prob >= 0.5 else "Alert") + " (%d%%)" % (prob * 100)


sb = st.sidebar
sb.markdown("## DrowsiGuard")
sb.caption("Driver drowsiness detection system")
st.session_state.driver = sb.text_input("Driver name", value=st.session_state.get("driver", "Driver"))
run = sb.checkbox("Start monitoring", value=False)
camera_index = sb.number_input("Camera index", 0, 5, 0)
sound_on = sb.checkbox("Alarm sound", value=True)
if sb.button("Test alarm sound", use_container_width=True):
    alarm.play("loud")
snap_on = sb.checkbox("Save alarm snapshots", value=True)
low_light = sb.checkbox("Low-light mode (CLAHE)", value=False)
preset = sb.select_slider("Sensitivity", options=list(PRESETS), value="Balanced")
config.EAR_RATIO_THRESHOLD, config.EYES_CLOSED_ALARM_SECONDS = PRESETS[preset]
if preset != st.session_state.preset:
    st.session_state.preset = preset
    engine.reset_calibration()
config.TWO_STEP_CALIBRATION = sb.checkbox("Two-step calibration (recommended)", value=True)
break_min = sb.number_input("Break reminder (minutes, 0 = off)", 0, 600, 120)
record_mode = sb.selectbox("Record training data", ["Off", "Record as ALERT", "Record as DROWSY"])
st.session_state.record_mode = record_mode
sb.caption("For DROWSY, act naturally: slow long eye closing, yawning, head nodding. Rows are saved to data/features.csv.")
if sb.button("Recalibrate", use_container_width=True):
    engine.reset_calibration()
if sb.button("New session (reset stats)", use_container_width=True):
    engine.reset_session()
    st.session_state.break_n = 0
    st.session_state.session_id = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    session_id = st.session_state.session_id
sb.markdown("---")
sb.markdown("**Personal thresholds**")
threshold_ph = sb.empty()


def show_thresholds():
    threshold_ph.caption("EAR baseline: %.3f  \nEAR threshold: %.3f  \nMAR threshold: %.3f"
                         % (engine.ear_baseline, engine.ear_threshold, engine.mar_threshold))


def hero_markup(running):
    chips = ui.chips(st.session_state.get("driver"), st.session_state.get("engine_name", "-"),
                     st.session_state.get("preset", "Balanced"), running,
                     st.session_state.get("record_mode", "Off"), st.session_state.get("rec_count", 0))
    return ui.hero(chips)


show_thresholds()
hero_ph = st.empty()
tab_live, tab_report, tab_history, tab_model, tab_project = st.tabs(
    ["Live Monitor", "Session Report", "History", "Model Results", "Project Report"])

with tab_report:
    summary = engine.summary()
    events_all = database.get_events(session_id)
    c = st.columns(6)
    c[0].metric("Duration (sec)", summary["duration_sec"])
    c[1].metric("Blinks", summary["blinks"])
    c[2].metric("Yawns", summary["yawns"])
    c[3].metric("Head nods", summary["head_nods"])
    c[4].metric("Alarms", summary["alarms"])
    c[5].metric("Safety score", "%s (%s)" % (summary["safety"], summary["grade"]) if engine.timeline else "--")
    if engine.timeline:
        tdf = pd.DataFrame(engine.timeline, columns=["second", "fatigue_score", "ear", "mar", "perclos_percent"])
        left, right = st.columns([3, 2])
        left.plotly_chart(charts.fatigue_session(engine.timeline), use_container_width=True, key="report_timeline")
        right.plotly_chart(charts.level_share(summary), use_container_width=True, key="report_pie")
        d1, d2, d3 = st.columns(3)
        d1.download_button("Timeline (CSV)", tdf.to_csv(index=False), "session_timeline.csv", "text/csv", use_container_width=True)
        d2.download_button("Event log (CSV)", pd.DataFrame(events_all, columns=["time", "event"]).to_csv(index=False),
                           "event_log.csv", "text/csv", use_container_width=True)
        d3.download_button("Full report (HTML)", reports.session_report(st.session_state.driver, summary, events_all),
                           "session_report.html", "text/html", use_container_width=True)
    else:
        st.info("Start monitoring to see the session report here.")
    shots = sorted(glob.glob(snapshot_prefix(session_id) + "_*.jpg"))[-6:]
    if shots:
        st.subheader("Alarm snapshots")
        cols = st.columns(3)
        for i, path in enumerate(shots):
            cols[i % 3].image(path, caption=os.path.basename(path).split("_")[-1][:-4].replace("-", ":"), use_container_width=True)
    if events_all:
        st.subheader("Event log")
        st.dataframe(pd.DataFrame(events_all, columns=["Time", "Event"]), use_container_width=True, hide_index=True)

with tab_history:
    rows = database.get_sessions()
    if rows:
        hdf = pd.DataFrame(rows, columns=HISTORY_COLUMNS)
        c = st.columns(4)
        c[0].metric("Sessions", len(hdf))
        c[1].metric("Total driving time (min)", round(hdf["Duration (s)"].sum() / 60, 1))
        c[2].metric("Total alarms", int(hdf["Alarms"].sum()))
        c[3].metric("Average safety score", round(hdf["Safety"].mean()))
        ordered = hdf.iloc[::-1]
        left, right = st.columns(2)
        left.plotly_chart(charts.safety_by_session(ordered), use_container_width=True, key="hist_safety")
        right.plotly_chart(charts.fatigue_trend(ordered), use_container_width=True, key="hist_fatigue")
        st.dataframe(hdf, use_container_width=True, hide_index=True)
        st.download_button("Download history (CSV)", hdf.to_csv(index=False), "session_history.csv", "text/csv")
    else:
        st.info("No saved sessions yet. Sessions are saved automatically while monitoring.")

with tab_model:
    n_alert, n_drowsy = dataset.counts()
    st.markdown(ui.note_card(
        "Training data",
        "Record data from the sidebar (<b>Record training data</b>) while monitoring. Record a few minutes as ALERT, then a few minutes "
        "of acted drowsiness as DROWSY, then train the models here. More data in different lighting and with or without glasses gives better results."),
        unsafe_allow_html=True)
    c = st.columns(3)
    c[0].metric("Alert rows", n_alert)
    c[1].metric("Drowsy rows", n_drowsy)
    c[2].metric("Total rows", n_alert + n_drowsy)
    target = 1500
    st.progress(min(min(n_alert, n_drowsy) / target, 1.0),
                text="Data readiness: %d of %d recommended rows per label" % (min(n_alert, n_drowsy), target))
    can_train = n_alert >= 30 and n_drowsy >= 30
    if st.button("Train models now", disabled=not can_train, use_container_width=True):
        from drowsiguard import training
        with st.spinner("Training Random Forest and SVM..."):
            try:
                training.train(str(config.DATA_FILE))
                load_model.clear()
                st.success("Training finished. The best model is saved and is now used by the live monitor.")
                st.rerun()
            except ValueError as err:
                st.error(str(err))
    if not can_train:
        st.caption("At least 30 rows of both Alert and Drowsy data are needed to train.")
    metrics_path = config.RESULTS_DIR / "metrics.csv"
    if metrics_path.exists():
        metrics = pd.read_csv(metrics_path)
        best = metrics.sort_values("F1-score", ascending=False).iloc[0]
        st.subheader("Best model: %s" % best["Model"])
        c = st.columns(4)
        for col, key in zip(c, ["Accuracy", "Precision", "Recall", "F1-score"]):
            col.metric(key, "%.1f%%" % (best[key] * 100))
        st.dataframe(metrics, use_container_width=True, hide_index=True)
        for names in (["confusion_Random_Forest.png", "confusion_SVM.png"],
                      ["feature_importance.png", "model_comparison.png"], ["threshold_comparison.png"]):
            cols = st.columns(len(names))
            for col, name in zip(cols, names):
                path = config.RESULTS_DIR / name
                if path.exists():
                    col.image(str(path), use_container_width=True)
    else:
        st.info("No model results yet. Record data and press Train models now.")

with tab_project:
    st.markdown(ui.note_card(
        "Automatic project report",
        "One click creates a complete report with introduction, objectives, method, dataset, your real model results and saved sessions. "
        "Fill in your details, download the file, open it in a browser and print to PDF (<b>Ctrl+P</b>).", "fade"),
        unsafe_allow_html=True)
    c = st.columns(2)
    rep_name = c[0].text_input("Student name", value="")
    rep_roll = c[1].text_input("Roll number", value="")
    c = st.columns(2)
    rep_course = c[0].text_input("Course", value="Artificial Intelligence Lab")
    rep_teacher = c[1].text_input("Instructor", value="")
    na, nd = dataset.counts()
    ok = lambda flag: "Yes" if flag else "No"
    st.markdown("**Checklist:** data recorded: %s (%d rows)  |  model trained: %s  |  sessions saved: %s"
                % (ok(na + nd > 0), na + nd, ok(metrics_path.exists()), ok(database.get_sessions(1))))
    report_bytes = reports.project_report({"name": rep_name or "Student name", "roll": rep_roll or "-",
                                           "course": rep_course, "teacher": rep_teacher or "-"})
    st.download_button("Download project report (HTML, print to PDF)", report_bytes, "project_report.html",
                       "text/html", use_container_width=True)

idle = engine._snapshot("READY")
with tab_live:
    banner_ph = st.empty()
    top_left, top_right = st.columns([2, 1], gap="large")
    video_ph = top_left.empty()
    status_ph = top_right.empty()
    mid_left, mid_right = st.columns([2, 1], gap="large")
    kpi_ph = mid_left.empty()
    signals_ph = mid_right.empty()
    trip_ph = st.empty()
    g1, g2 = st.columns(2, gap="large")
    graph1_ph = g1.empty()
    graph2_ph = g2.empty()
    log_ph = st.empty()

    def show_idle():
        hero_ph.markdown(hero_markup(False), unsafe_allow_html=True)
        banner_ph.markdown(ui.banner(idle), unsafe_allow_html=True)
        status_ph.markdown(ui.status_panel(idle), unsafe_allow_html=True)
        signals_ph.markdown(ui.signals_panel(idle, engine), unsafe_allow_html=True)
        trip_ph.markdown(ui.trip_panel(engine, break_min), unsafe_allow_html=True)
        kpi_ph.markdown(ui.kpi_panel(idle, engine, st.session_state.get("model_name", "-"), "-"), unsafe_allow_html=True)
        graph1_ph.plotly_chart(charts.eye_mouth(engine), use_container_width=True, key="idle_g1")
        graph2_ph.plotly_chart(charts.fatigue_recent(engine), use_container_width=True, key="idle_g2")
        log_ph.markdown(ui.events_panel(engine.event_log), unsafe_allow_html=True)
        video_ph.markdown(ui.idle_video(), unsafe_allow_html=True)

    if not run:
        show_idle()
    else:
        model_info = load_model()
        model_name = model_info["name"] if model_info else "-"
        st.session_state.model_name = model_name
        cap = open_camera(int(camera_index))
        if not cap.isOpened():
            show_idle()
            st.error("Camera could not be opened. Close other apps using the camera or try another camera index.")
        else:
            try:
                tracker = FaceTracker()
            except Exception as err:
                cap.release()
                show_idle()
                st.error("Face tracker could not start: %s" % err)
                st.code("pip uninstall -y opencv-python\npip install --no-deps opencv-contrib-python==4.10.0.84")
                st.stop()
            st.session_state.engine_name = tracker.backend
            last_ui = last_chart = last_sound = last_save = last_rec = 0.0
            break_until, break_msg, counter = 0.0, "", 0
            announced_closed = False
            seen_alarms = engine.alarms
            st.session_state.rec_count = 0
            ml_text = "-"
            try:
                while True:
                    ok_read, frame = cap.read()
                    if not ok_read:
                        st.error("Could not read from the camera.")
                        break
                    frame = cv2.flip(frame, 1)
                    if low_light:
                        frame = enhance_low_light(frame)
                    face = tracker.process(frame)
                    now = time.time()

                    if face is None:
                        snap = engine.update_no_face(now)
                    else:
                        ear, mar, pitch = compute_features(face)
                        snap = engine.update(ear, mar, pitch, now)
                        draw_overlay(frame, face, snap["status"])

                    if break_min > 0 and not snap["calibrating"]:
                        n = int((now - engine.session_start) / (break_min * 60))
                        if n > st.session_state.break_n:
                            st.session_state.break_n = n
                            break_msg = "You have been driving for %d min. Time for a short break." % (n * break_min)
                            break_until = now + 15
                            engine._event("Break reminder: %d min of driving" % (n * break_min))
                            st.toast(break_msg)

                    if record_mode != "Off" and snap["status"] not in ("NO FACE", "CALIBRATING") and now - last_rec >= 0.1:
                        last_rec = now
                        dataset.record_row(st.session_state.driver, 0 if record_mode.endswith("ALERT") else 1, snap, engine.ear_baseline)
                        st.session_state.rec_count = st.session_state.get("rec_count", 0) + 1

                    for text in engine.pop_events():
                        database.log_event(session_id, text)

                    if sound_on and not snap["calibrating"]:
                        if snap["alert_level"] == 2 and now - last_sound > config.LOUD_ALERT_GAP:
                            alarm.play("loud")
                            last_sound = now
                        elif snap["alert_level"] == 1 and now - last_sound > config.SOFT_ALERT_GAP:
                            alarm.play("soft")
                            last_sound = now

                    if snap["calibrating"] and snap.get("cal_phase") == "closed" and not announced_closed:
                        announced_closed = True
                        if sound_on:
                            alarm.play("soft")
                    if not snap["calibrating"]:
                        announced_closed = False

                    frame = hud.draw(frame, snap)
                    if snap["alarms"] > seen_alarms:
                        seen_alarms = snap["alarms"]
                        if snap_on:
                            save_snapshot(frame, session_id)
                    video_ph.image(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB), channels="RGB", use_container_width=True)

                    if now - last_save >= 5 and not snap["calibrating"]:
                        last_save = now
                        database.save_session(session_id, st.session_state.driver, engine.summary())

                    if now - last_ui >= 0.5:
                        last_ui = now
                        counter += 1
                        prob, ml_text = ml_predict(model_info, snap)
                        if prob is not None and prob >= 0.7 and snap["score"] >= 40 and snap["alert_level"] == 0:
                            snap["status"] = "WARNING"
                        hero_ph.markdown(hero_markup(True), unsafe_allow_html=True)
                        show_thresholds()
                        banner_ph.markdown(ui.banner(snap, break_msg if now < break_until else None, not sound_on), unsafe_allow_html=True)
                        status_ph.markdown(ui.status_panel(snap), unsafe_allow_html=True)
                        signals_ph.markdown(ui.signals_panel(snap, engine), unsafe_allow_html=True)
                        trip_ph.markdown(ui.trip_panel(engine, break_min), unsafe_allow_html=True)
                        kpi_ph.markdown(ui.kpi_panel(snap, engine, model_name, ml_text), unsafe_allow_html=True)
                        log_ph.markdown(ui.events_panel(engine.event_log), unsafe_allow_html=True)
                        if now - last_chart >= 1.0:
                            last_chart = now
                            graph1_ph.plotly_chart(charts.eye_mouth(engine), use_container_width=True, key="g1_%d" % counter)
                            graph2_ph.plotly_chart(charts.fatigue_recent(engine), use_container_width=True, key="g2_%d" % counter)
            finally:
                cap.release()
                tracker.close()
                if engine.timeline:
                    database.save_session(session_id, st.session_state.driver, engine.summary())
