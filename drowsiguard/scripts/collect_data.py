"""Record labelled feature rows from the webcam into data/features.csv."""

import argparse
import csv
import os
import time

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import cv2

from drowsiguard import config
from drowsiguard.detector import FaceTracker, compute_features, draw_overlay, open_camera, put_text
from drowsiguard.engine import DrowsinessEngine

COLUMNS = ["person", "label", "ear", "mar", "perclos", "head_dev", "ear_ratio", "ear_baseline"]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--name", default="person1", help="participant name")
    parser.add_argument("--camera", type=int, default=0)
    args = parser.parse_args()

    config.DATA_FILE.parent.mkdir(parents=True, exist_ok=True)
    new_file = not config.DATA_FILE.exists()
    out = open(config.DATA_FILE, "a", newline="")
    writer = csv.writer(out)
    if new_file:
        writer.writerow(COLUMNS)

    cap = open_camera(args.camera)
    tracker = FaceTracker()
    engine = DrowsinessEngine()
    label = None
    rows = 0
    last_save = 0

    print("A %d second calibration runs first. Look at the camera normally." % config.CALIBRATION_SECONDS)
    print("Then: A = alert data, D = drowsy data (acted), P = pause, Q = quit")

    while True:
        ok, frame = cap.read()
        if not ok:
            print("Camera could not be opened")
            break
        frame = cv2.flip(frame, 1)
        pts = tracker.process(frame)
        now = time.time()

        if pts is None:
            snap = engine.update_no_face(now)
        else:
            ear, mar, pitch = compute_features(pts)
            snap = engine.update(ear, mar, pitch, now)
            draw_overlay(frame, pts, snap["status"])

            # One row every 0.1 seconds
            if label is not None and not snap["calibrating"] and now - last_save >= 0.1:
                last_save = now
                writer.writerow([args.name, label, round(snap["ear"], 4), round(snap["mar"], 4),
                                 round(snap["perclos"], 4), round(snap["head_dev"], 2),
                                 round(snap["ear_ratio"], 4), round(engine.ear_baseline, 4)])
                rows += 1

        if snap["calibrating"]:
            put_text(frame, "Calibrating %d%% - look at camera normally" % (snap["cal_progress"] * 100), 30, (0, 255, 255))
        else:
            mode = {None: "PAUSED", 0: "RECORDING: ALERT", 1: "RECORDING: DROWSY"}[label]
            put_text(frame, mode + "   rows: %d" % rows, 30, (0, 255, 255))
            put_text(frame, "EAR %.2f  MAR %.2f" % (snap["ear"], snap["mar"]), 60)
            put_text(frame, "A=alert  D=drowsy  P=pause  Q=quit", frame.shape[0] - 15, scale=0.5)

        cv2.imshow("Data Collection", frame)
        key = cv2.waitKey(1) & 0xFF
        if key == ord("a"):
            label = 0
        elif key == ord("d"):
            label = 1
        elif key == ord("p"):
            label = None
        elif key == ord("q"):
            break

    out.close()
    cap.release()
    tracker.close()
    cv2.destroyAllWindows()
    print("Total rows saved:", rows, "->", config.DATA_FILE)


if __name__ == "__main__":
    main()
