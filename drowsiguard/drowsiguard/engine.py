import time
from collections import deque
from datetime import datetime
import numpy as np
from . import config
class DrowsinessEngine:
    def __init__(self):
        self.reset_calibration()
        self.reset_session()
    def reset_calibration(self):
        self.calibrating = True
        self.cal_phase = "open"
        self.cal_start = None
        self.closed_start = None
        self.cal_ear, self.cal_mar, self.cal_pitch = [], [], []
        self.closed_ear = []
        self.cal_progress = 0.0
        self.ear_baseline = config.DEFAULT_EAR_BASELINE
        self.ear_threshold = config.DEFAULT_EAR_BASELINE * config.EAR_RATIO_THRESHOLD
        self.mar_threshold = config.DEFAULT_MAR_THRESHOLD
        self.pitch_baseline = 0.0

    def reset_session(self):
        self.session_start = time.time()
        self.window = deque()
        self.closed_since = None
        self.mouth_since = None
        self.yawn_counted = False
        self.head_since = None
        self.nod_counted = False
        self.eye_event_sent = False
        self.blinks = 0
        self.yawns = 0
        self.nods = 0
        self.alarms = 0
        self.yawn_times = deque()
        self.nod_times = deque()
        self.score = 0.0
        self.level = "Low"
        self.prev_alert = 0
        self.last_tick = None
        self.active_seconds = 0.0
        self.last_timeline = 0.0
        self.max_score = 0.0
        self.seconds_in_level = {"Low": 0.0, "Medium": 0.0, "High": 0.0}
        self.graph = deque(maxlen=config.GRAPH_POINTS)
        self.timeline = []
        self.new_events = []
        self.event_log = []

    def _event(self, text):
        stamp = datetime.now().strftime("%H:%M:%S")
        self.new_events.append(text)
        self.event_log.insert(0, (stamp, text))
        del self.event_log[100:]

    def pop_events(self):
        events, self.new_events = self.new_events, []
        return events

    def _snapshot(self, status, ear=0.0, mar=0.0, head_dev=0.0, perclos=0.0,
                  closed_secs=0.0, alert_level=0):
        ratio = ear / self.ear_baseline if self.ear_baseline > 0 else 0.0
        return {
            "status": status,
            "ear": ear,
            "mar": mar,
            "head_dev": head_dev,
            "perclos": perclos,
            "ear_ratio": ratio,
            "closed_secs": closed_secs,
            "score": self.score,
            "level": self.level,
            "blinks": self.blinks,
            "yawns": self.yawns,
            "nods": self.nods,
            "alarms": self.alarms,
            "alert_level": alert_level,
            "ear_threshold": self.ear_threshold,
            "mar_threshold": self.mar_threshold,
            "calibrating": self.calibrating,
            "cal_progress": self.cal_progress,
            "cal_phase": self.cal_phase,
        }

    def _calibrate(self, ear, mar, pitch, now):
        if self.cal_phase == "open":
            if self.cal_start is None:
                self.cal_start = now
            self.cal_ear.append(ear)
            self.cal_mar.append(mar)
            self.cal_pitch.append(pitch)
            elapsed = now - self.cal_start
            self.cal_progress = min(elapsed / config.CALIBRATION_SECONDS, 1.0)
            if elapsed >= config.CALIBRATION_SECONDS:
                self._finish_open_step()
        else:
            if self.closed_start is None:
                self.closed_start = now
            elapsed = now - self.closed_start
            if elapsed >= config.CLOSED_CAL_GRACE:
                self.closed_ear.append(ear)
            self.cal_progress = min(elapsed / config.CLOSED_CAL_SECONDS, 1.0)
            if elapsed >= config.CLOSED_CAL_SECONDS:
                self._finish_closed_step()
        return self._snapshot("CALIBRATING", ear, mar)

    def _finish_open_step(self):
        if len(self.cal_ear) >= 30:
            self.ear_baseline = float(np.median(self.cal_ear))
            mar_thr = float(np.median(self.cal_mar)) + config.MAR_MARGIN
            self.mar_threshold = float(np.clip(mar_thr, 0.5, 0.9))
            self.pitch_baseline = float(np.median(self.cal_pitch))
            ratio_thr = self.ear_baseline * config.EAR_RATIO_THRESHOLD
            self.ear_threshold = float(np.clip(ratio_thr, 0.15, 0.30))
            if config.TWO_STEP_CALIBRATION:
                self.cal_phase = "closed"
                self.cal_progress = 0.0
                return
            self._event("Calibration done: EAR threshold %.2f" % self.ear_threshold)
        else:
            self._event("Calibration failed (face not visible), default values used")
        self.calibrating = False
        self.cal_progress = 1.0
        self.last_tick = None

    def _finish_closed_step(self):
        if len(self.closed_ear) >= 10:
            closed = float(np.median(self.closed_ear))
            gap = self.ear_baseline - closed
            if gap >= 0.03:
                fraction = 0.5 + (config.EAR_RATIO_THRESHOLD - 0.75) * 2.0
                self.ear_threshold = float(np.clip(closed + fraction * gap, 0.12, 0.40))
                self._event("Calibration done: open EAR %.2f, closed EAR %.2f, threshold %.2f"
                            % (self.ear_baseline, closed, self.ear_threshold))
            else:
                self._event("Closed eyes were not clearly detected, using ratio threshold %.2f" % self.ear_threshold)
        else:
            self._event("Closed-eye step skipped (face lost), using ratio threshold %.2f" % self.ear_threshold)
        self.calibrating = False
        self.cal_phase = "open"
        self.cal_progress = 1.0
        self.last_tick = None

    def update_no_face(self, now=None):
        status = "CALIBRATING" if self.calibrating else "NO FACE"
        self.closed_since = None
        self.mouth_since = None
        self.head_since = None
        return self._snapshot(status)

    def update(self, ear, mar, pitch, now=None):
        now = time.time() if now is None else now
        if self.calibrating:
            return self._calibrate(ear, mar, pitch, now)

        dt = 0.0 if self.last_tick is None else min(now - self.last_tick, 0.5)
        self.last_tick = now
        self.active_seconds += dt

        closed = ear < self.ear_threshold
        self.window.append((now, closed))
        while self.window and now - self.window[0][0] > config.PERCLOS_WINDOW_SECONDS:
            self.window.popleft()
        perclos = sum(1 for _, c in self.window if c) / len(self.window)

        closed_secs = 0.0
        if closed:
            if self.closed_since is None:
                self.closed_since = now
            closed_secs = now - self.closed_since
            if closed_secs >= config.EYES_CLOSED_ALARM_SECONDS and not self.eye_event_sent:
                self.eye_event_sent = True
                self._event("Eyes closed for more than %d sec" % config.EYES_CLOSED_ALARM_SECONDS)
        else:
            if self.closed_since is not None:
                length = now - self.closed_since
                if config.BLINK_MIN_SECONDS <= length <= config.BLINK_MAX_SECONDS:
                    self.blinks += 1
            self.closed_since = None
            self.eye_event_sent = False

        if mar > self.mar_threshold:
            if self.mouth_since is None:
                self.mouth_since = now
            if now - self.mouth_since >= config.YAWN_MIN_SECONDS and not self.yawn_counted:
                self.yawn_counted = True
                self.yawns += 1
                self.yawn_times.append(now)
                self._event("Yawn detected")
        else:
            self.mouth_since = None
            self.yawn_counted = False

        head_dev = abs(pitch - self.pitch_baseline)
        if head_dev > config.HEAD_DEV_DEGREES:
            if self.head_since is None:
                self.head_since = now
            if now - self.head_since >= config.NOD_MIN_SECONDS and not self.nod_counted:
                self.nod_counted = True
                self.nods += 1
                self.nod_times.append(now)
                self._event("Head nodding detected")
        else:
            self.head_since = None
            self.nod_counted = False

        while self.yawn_times and now - self.yawn_times[0] > config.YAWN_WINDOW_SECONDS:
            self.yawn_times.popleft()
        while self.nod_times and now - self.nod_times[0] > config.NOD_WINDOW_SECONDS:
            self.nod_times.popleft()

        s_perclos = min(perclos / 0.30, 1.0) * 40
        s_eyes = min(closed_secs / config.EYES_CLOSED_ALARM_SECONDS, 1.0) * 25
        s_yawn = min(len(self.yawn_times) / 3.0, 1.0) * 20
        s_head = min(len(self.nod_times) / 3.0, 1.0) * 15
        raw = s_perclos + s_eyes + s_yawn + s_head
        self.score = 0.7 * self.score + 0.3 * raw
        self.max_score = max(self.max_score, self.score)

        old_level = self.level
        if self.score < config.LOW_LIMIT:
            self.level = "Low"
        elif self.score < config.HIGH_LIMIT:
            self.level = "Medium"
        else:
            self.level = "High"
        if self.level != old_level:
            self._event("Fatigue level changed to %s" % self.level.upper())
        self.seconds_in_level[self.level] += dt

        alert = 0
        if closed_secs >= config.EYES_CLOSED_ALARM_SECONDS or self.score >= config.LOUD_ALERT_SCORE:
            alert = 2
        elif self.score >= config.SOFT_ALERT_SCORE:
            alert = 1
        if alert == 2 and self.prev_alert < 2:
            self.alarms += 1
            self._event("ALARM: drowsiness detected")
        self.prev_alert = alert
        status = {2: "DROWSY", 1: "WARNING", 0: "ALERT"}[alert]

        elapsed = self.active_seconds
        self.graph.append((elapsed, ear, mar))
        if elapsed - self.last_timeline >= 1.0:
            self.last_timeline = elapsed
            self.timeline.append((round(elapsed, 1), round(self.score, 1),
                                  round(ear, 3), round(mar, 3), round(perclos * 100, 1)))
            del self.timeline[:-20000]

        return self._snapshot(status, ear, mar, head_dev, perclos, closed_secs, alert)

    def summary(self):
        duration = time.time() - self.session_start
        scores = [row[1] for row in self.timeline]
        avg = float(np.mean(scores)) if scores else 0.0
        total_level = sum(self.seconds_in_level.values())
        share_high = 100.0 * self.seconds_in_level["High"] / total_level if total_level > 0 else 0.0

        safety = max(0.0, min(100.0, 100.0 - 0.6 * avg - 6.0 * self.alarms - 0.4 * share_high))
        if safety >= 85:
            grade = "A"
        elif safety >= 70:
            grade = "B"
        elif safety >= 50:
            grade = "C"
        else:
            grade = "D"
        return {
            "duration_sec": round(duration, 1),
            "blinks": self.blinks,
            "yawns": self.yawns,
            "head_nods": self.nods,
            "alarms": self.alarms,
            "max_score": round(self.max_score, 1),
            "avg_score": round(avg, 1),
            "sec_low": round(self.seconds_in_level["Low"]),
            "sec_medium": round(self.seconds_in_level["Medium"]),
            "sec_high": round(self.seconds_in_level["High"]),
            "safety": int(round(safety)),
            "grade": grade,
        }
