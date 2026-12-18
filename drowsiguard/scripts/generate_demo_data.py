"""Generate synthetic data for pipeline testing only. Never report it as real results."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import numpy as np
import pandas as pd

from drowsiguard import config

COLUMNS = ["person", "label", "ear", "mar", "perclos", "head_dev", "ear_ratio", "ear_baseline"]


def main():
    rng = np.random.default_rng(42)
    rows = []
    for person in range(6):
        base = rng.uniform(0.26, 0.36)
        for label in (0, 1):
            for _ in range(400):
                if label == 0:
                    ear = rng.normal(base, 0.025)
                    mar = abs(rng.normal(0.06, 0.04))
                    perclos = abs(rng.normal(0.05, 0.04))
                    head = abs(rng.normal(4, 3))
                else:
                    ear = rng.normal(base * 0.6, 0.06)
                    mar = abs(rng.normal(0.30, 0.30))
                    perclos = abs(rng.normal(0.30, 0.15))
                    head = abs(rng.normal(14, 8))
                rows.append([f"p{person}", label, ear, mar, min(perclos, 1), head, ear / base, base])
    out = config.DATA_FILE.with_name("features_demo.csv")
    pd.DataFrame(rows, columns=COLUMNS).round(4).to_csv(out, index=False)
    print("Wrote %s (synthetic, for testing only)" % out)


if __name__ == "__main__":
    main()
