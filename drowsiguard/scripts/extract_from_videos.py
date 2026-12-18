"""Build the feature dataset from labelled videos and images (dataset/alert, dataset/drowsy)."""

import argparse
import csv
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import cv2
import numpy as np

from drowsiguard import config
from drowsiguard.detector import FaceTracker, compute_features

COLUMNS = ["person", "label", "ear", "mar", "perclos", "head_dev", "ear_ratio", "ear_baseline"]

VIDEO_TYPES = (".mp4", ".avi", ".mov", ".mkv")
IMAGE_TYPES = (".jpg", ".jpeg", ".png")


def video_rows(path, label, person, tracker, step):
    cap = cv2.VideoCapture(path)
    fps = cap.get(cv2.CAP_PROP_FPS) or 25
    data = []
    index = 0
    while True:
        ok, frame = cap.read()
        if not ok:
            break
        if index % step == 0:
            pts = tracker.process(frame)
            if pts is not None:
                ear, mar, pitch = compute_features(pts)
                data.append((index / fps, ear, mar, pitch))
        index += 1
    cap.release()
    if len(data) < 10:
        return []

    times = np.array([d[0] for d in data])
    ears = np.array([d[1] for d in data])
    mars = np.array([d[2] for d in data])
    pitches = np.array([d[3] for d in data])
    baseline = float(np.percentile(ears, 90))
    threshold = baseline * config.EAR_RATIO_THRESHOLD
    pitch_base = float(np.median(pitches))
    closed = ears < threshold

    rows = []
    for i in range(len(data)):
        start = np.searchsorted(times, times[i] - config.PERCLOS_WINDOW_SECONDS)
        perclos = float(closed[start:i + 1].mean())
        rows.append([person, label, round(ears[i], 4), round(mars[i], 4), round(perclos, 4),
                     round(abs(pitches[i] - pitch_base), 2), round(ears[i] / baseline, 4),
                     round(baseline, 4)])
    return rows


def image_row(path, label, person, tracker):
    frame = cv2.imread(path)
    if frame is None:
        return None
    pts = tracker.process(frame)
    if pts is None:
        return None
    ear, mar, pitch = compute_features(pts)
    baseline = config.DEFAULT_EAR_BASELINE
    perclos = 1.0 if ear < baseline * config.EAR_RATIO_THRESHOLD else 0.0
    return [person, label, round(ear, 4), round(mar, 4), perclos, 0.0,
            round(ear / baseline, 4), baseline]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", default="dataset", help="folder containing alert/ and drowsy/ subfolders")
    parser.add_argument("--step", type=int, default=2, help="sample every Nth video frame")
    args = parser.parse_args()

    tracker = FaceTracker()
    config.DATA_FILE.parent.mkdir(parents=True, exist_ok=True)
    new_file = not config.DATA_FILE.exists()
    out = open(config.DATA_FILE, "a", newline="")
    writer = csv.writer(out)
    if new_file:
        writer.writerow(COLUMNS)

    total = 0
    for folder, label in (("alert", 0), ("drowsy", 1)):
        base = os.path.join(args.root, folder)
        if not os.path.isdir(base):
            print("Folder not found:", base)
            continue
        for root, _, files in os.walk(base):
            for name in sorted(files):
                path = os.path.join(root, name)
                person = os.path.basename(root)
                lower = name.lower()
                if lower.endswith(VIDEO_TYPES):
                    rows = video_rows(path, label, person, tracker, args.step)
                elif lower.endswith(IMAGE_TYPES):
                    row = image_row(path, label, person, tracker)
                    rows = [row] if row else []
                else:
                    continue
                writer.writerows(rows)
                total += len(rows)
                print(name, "->", len(rows), "rows")

    out.close()
    tracker.close()
    print("Total rows:", total, "->", config.DATA_FILE)


if __name__ == "__main__":
    main()
