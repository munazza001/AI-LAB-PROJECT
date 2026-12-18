
import time

import cv2

from . import theme as t

_FONT = cv2.FONT_HERSHEY_SIMPLEX


def draw(frame, snap):
    h, w = frame.shape[:2]
    status = snap["status"]
    color = t.BGR.get(status, (255, 255, 255))

    overlay = frame.copy()
    cv2.rectangle(overlay, (10, 10), (265, 108), (22, 15, 19), -1)
    frame = cv2.addWeighted(overlay, 0.6, frame, 0.4, 0)
    cv2.circle(frame, (28, 32), 7, color, -1, cv2.LINE_AA)
    cv2.putText(frame, status, (44, 38), _FONT, 0.65, color, 2, cv2.LINE_AA)
    cv2.putText(frame, "EAR %.2f   MAR %.2f" % (snap["ear"], snap["mar"]), (20, 66), _FONT, 0.52, (255, 255, 255), 1, cv2.LINE_AA)
    cv2.putText(frame, "PERCLOS %d%%   Score %d" % (snap["perclos"] * 100, snap["score"]), (20, 92),
                _FONT, 0.52, (255, 255, 255), 1, cv2.LINE_AA)

    cv2.rectangle(frame, (0, h - 12), (w, h), (40, 30, 36), -1)
    level_color = {"Low": t.BGR["ALERT"], "Medium": t.BGR["WARNING"], "High": t.BGR["DROWSY"]}[snap["level"]]
    cv2.rectangle(frame, (0, h - 12), (int(w * snap["score"] / 100), h), level_color, -1)

    if snap["calibrating"]:
        bar_w = int(w * 0.6)
        x0, y0 = (w - bar_w) // 2, h - 55
        cv2.rectangle(frame, (x0, y0), (x0 + bar_w, y0 + 14), (70, 55, 60), -1)
        cv2.rectangle(frame, (x0, y0), (x0 + int(bar_w * snap["cal_progress"]), y0 + 14), t.BGR["CALIBRATING"], -1)
        message = "Step 2/2: CLOSE your eyes gently" if snap.get("cal_phase") == "closed" else "Step 1/2: look at the camera normally"
        cv2.putText(frame, message, (x0, y0 - 10), _FONT, 0.65, (255, 255, 255), 2, cv2.LINE_AA)

    if snap["alert_level"] == 2 and int(time.time() * 3) % 2 == 0:
        cv2.rectangle(frame, (0, 0), (w - 1, h - 1), t.BGR["DROWSY"], 10)
        cv2.putText(frame, "DROWSY", (w // 2 - 80, 60), _FONT, 1.4, t.BGR["DROWSY"], 4, cv2.LINE_AA)
    return frame
