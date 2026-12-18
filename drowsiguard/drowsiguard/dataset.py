
import csv

import pandas as pd

from . import config

COLUMNS = ["person", "label", "ear", "mar", "perclos", "head_dev", "ear_ratio", "ear_baseline"]


def record_row(person, label, snap, ear_baseline):
    config.DATA_FILE.parent.mkdir(parents=True, exist_ok=True)
    new_file = not config.DATA_FILE.exists()
    with open(config.DATA_FILE, "a", newline="") as f:
        writer = csv.writer(f)
        if new_file:
            writer.writerow(COLUMNS)
        writer.writerow([person, label, round(snap["ear"], 4), round(snap["mar"], 4), round(snap["perclos"], 4),
                         round(snap["head_dev"], 2), round(snap["ear_ratio"], 4), round(ear_baseline, 4)])


def counts():
    """Return (alert_rows, drowsy_rows)."""
    if not config.DATA_FILE.exists():
        return 0, 0
    df = pd.read_csv(config.DATA_FILE)
    return int((df["label"] == 0).sum()), int((df["label"] == 1).sum())


def person_count():
    if not config.DATA_FILE.exists():
        return 0
    return int(pd.read_csv(config.DATA_FILE)["person"].nunique())
