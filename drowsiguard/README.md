# DrowsiGuard

Real-time driver drowsiness detection from a webcam. DrowsiGuard combines eye closure, yawning and
head pose into a fatigue score, calibrates itself to each driver, and cross-checks the result with a
trained machine learning classifier. Alerts escalate from a soft beep to a loud alarm with a snapshot.

> DrowsiGuard is a student project and not a certified safety device.

## Features

- Face landmarks with MediaPipe Face Mesh, with an automatic OpenCV LBF fallback
- Eye Aspect Ratio (EAR), PERCLOS, Mouth Aspect Ratio (MAR) and head-nod detection
- Two-step personal calibration (open eyes, then closed eyes) and three sensitivity presets
- Fatigue score (0 to 100), three levels, and a session safety grade (A to D)
- Random Forest and SVM classifiers with accuracy, precision, recall, F1 and confusion matrices
- Fixed versus personalised threshold comparison
- Escalating audio alerts, alarm snapshots, break reminders and a low-light mode
- Session history in SQLite, CSV and HTML exports, and an auto-generated project report

## Quick start

python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
streamlit run app.py
```

Python 3.10 or 3.11 is recommended. On Windows you can also double-click `run_app.bat`.

## Workflow

1. Tick **Start monitoring** and follow the on-screen calibration (look normally, then close your eyes).
2. Record training data from the sidebar: several minutes as **ALERT**, then several as **DROWSY** (acted).
3. Open **Model Results** and press **Train models now**.
4. Return to **Live Monitor**; the ML classifier card now shows live predictions.
5. Review **Session Report** and **History**, and export the **Project Report**.

## Project layout

```
app.py                      Streamlit entrypoint
drowsiguard/
  config.py                 Paths, thresholds and scoring parameters
  detector.py               Landmarks, EAR, MAR, head pitch, camera helpers
  engine.py                 Calibration, PERCLOS, fatigue score, alert levels
  training.py               Model training and evaluation
  dataset.py                Training-data recording helpers
  database.py               SQLite persistence
  alarm.py                  Alarm sounds
  ui/                       Theme, HTML components, charts, HUD, reports
scripts/
  collect_data.py           Record a dataset in an OpenCV window
  extract_from_videos.py    Build a dataset from labelled videos or images
  generate_demo_data.py     Synthetic data for pipeline testing only
tests/                      Unit tests for the detection engine
data/  models/  results/  snapshots/  sounds/
```

## How it works

| Signal | Definition | Trigger |
| --- | --- | --- |
| EAR | Eye opening from six landmarks | Below the calibrated personal threshold |
| PERCLOS | Share of closed-eye frames in 60 s | Up to 40 score points |
| MAR | Mouth opening ratio | Open for 1.5 s counts as a yawn |
| Head deviation | Pitch change from baseline | Over 18 degrees for 1 s counts as a nod |

Score = PERCLOS (40) + current closure time (25) + recent yawns (20) + recent nods (15).
Low is below 30, Medium is 30 to 59, High is 60 and above. A soft beep starts at 50; the alarm
fires after 2 s of closed eyes or a score of 75.

## Configuration

All thresholds live in `drowsiguard/config.py`.

## Tests

```bash
pip install -r requirements-dev.txt
pytest
```

## Privacy

Video is processed locally and never uploaded. Only event logs, session summaries and (optionally)
alarm snapshots are stored on disk.

## Notes on data

The drowsy samples in the bundled dataset were acted, so real-world accuracy can differ from the
reported test scores. `scripts/generate_demo_data.py` creates synthetic data for testing only.
